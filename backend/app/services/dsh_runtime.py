"""Persistent dsh SDK runtime client.

The old path launched one `dsh headless` process per turn. This module keeps a
single `dsh --profile sdk-lilune` process alive and speaks its newline-delimited
JSON-RPC protocol, so a UI session resumes an already-loaded agent instead of
paying process + profile startup on every message.

The profile adds two small plugins:
  * dsh-sdk-server-lilune: upstream SDK server + `agents.resume` fallback,
    so sessions created by the old headless path can be reopened.
  * dsh-sdk-stream: forwards live `agent/assistant-stream` text deltas as
    `session.stream` notifications, giving the frontend real streaming output.
"""
from __future__ import annotations

import hashlib
import itertools
import json
import os
import subprocess
import threading
import time
from pathlib import Path

SDK_PROFILE = os.getenv("DSH_SDK_PROFILE", "sdk-lilune")


def dsh_command(dsh_bin):
    """dsh 启动命令前缀。

    桌面/容器直接用 dsh 可执行文件；Android 独立包里 DSH_BIN 指向
    dsh 的 JS 入口，由 DSH_NODE_BIN（libdshnode.so）执行，并带上
    --expose-internals（Android 版 Node 没有 require-builtin 原生插件）。
    """
    node = os.getenv("DSH_NODE_BIN")
    if not node:
        return [str(dsh_bin)]
    argv = [node, "--expose-internals", "--max-old-space-size=768", "--use-env-proxy"]
    preload = os.getenv("DSH_PRELOAD")
    if preload:
        argv += ["--require", preload]
    argv.append(str(dsh_bin))
    return argv


class DshRuntimeError(RuntimeError):
    pass


def _text_of(message):
    if not isinstance(message, dict):
        return ""
    parts = []
    for block in message.get("content") or []:
        if isinstance(block, dict) and block.get("type") == "text" and block.get("text"):
            parts.append(str(block["text"]))
    return "".join(parts)


def _bounded(value, limit=4000):
    """Keep run event payloads small; the full answer is carried separately."""
    try:
        text = json.dumps(value, ensure_ascii=False)
    except Exception:
        text = str(value)
    if len(text) <= limit:
        return value
    return {"type": (value or {}).get("type", "?") if isinstance(value, dict) else "?"}


def _tool_result_text(message):
    if not isinstance(message, dict):
        return ""
    parts = []
    for block in message.get("content") or []:
        if isinstance(block, dict):
            if block.get("type") == "text" and block.get("text"):
                parts.append(str(block["text"]))
            elif block.get("type") == "tool-result" and block.get("text"):
                parts.append(str(block["text"]))
    return "".join(parts)


class _Pending:
    __slots__ = ("event", "result", "error")

    def __init__(self):
        self.event = threading.Event()
        self.result = None
        self.error = None


class DshSdkRuntime:
    """One persistent SDK JSON-RPC process for a fixed provider/model route."""

    def __init__(self, *, dsh_bin, cwd, env, provider, model, reasoning_effort=None):
        self.dsh_bin = str(dsh_bin)
        self.cwd = str(cwd)
        self.env = dict(env)
        self.provider = provider
        self.model = model
        self.reasoning_effort = reasoning_effort
        self.proc = None
        self._reader = None
        self._stderr_reader = None
        self._write_lock = threading.RLock()
        self._pending_lock = threading.Lock()
        self._pending = {}
        self._listeners_lock = threading.Lock()
        self._listeners = {}
        self._ids = itertools.count(1)
        self._closed = threading.Event()
        self._closed_reason = ""
        self._stderr_tail = ""
        self.last_used = time.time()

    @property
    def alive(self):
        return bool(self.proc and self.proc.poll() is None and not self._closed.is_set())

    def start(self):
        if self.alive:
            return
        self._closed.clear()
        cmd = dsh_command(self.dsh_bin) + ["--profile", SDK_PROFILE]
        # UI-managed skill roots are supplied as an extra patch.  The profile
        # itself stays untouched so disabling one skill does not rewrite the
        # shared sdk-lilune bundle.
        home = Path(self.env.get("DSH_HOME") or "/root/.dsh")
        skill_patch = home / "dsh-skills.patch.yml"
        if skill_patch.is_file():
            cmd += ["--patch", str(skill_patch)]
        self.proc = subprocess.Popen(
            cmd, cwd=self.cwd, env=self.env,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, bufsize=1,
        )
        self._reader = threading.Thread(target=self._read_stdout, daemon=True,
                                        name="dsh-sdk-stdout")
        self._stderr_reader = threading.Thread(target=self._read_stderr, daemon=True,
                                               name="dsh-sdk-stderr")
        self._reader.start()
        self._stderr_reader.start()
        params = {
            "cwd": self.cwd,
            "provider": self.provider,
            "model": self.model,
        }
        if self.reasoning_effort:
            params["reasoningEffort"] = self.reasoning_effort
        try:
            self.request("initialize", params, timeout=90)
        except Exception:
            self.close("initialize failed")
            raise

    def _read_stderr(self):
        try:
            for line in self.proc.stderr:
                if line:
                    self._stderr_tail = (self._stderr_tail + line)[-4000:]
        except Exception:
            pass

    def _read_stdout(self):
        try:
            for line in self.proc.stdout:
                line = line.strip()
                if not line:
                    continue
                try:
                    frame = json.loads(line)
                except Exception:
                    continue
                if not isinstance(frame, dict):
                    continue
                if "id" in frame and "method" not in frame:
                    with self._pending_lock:
                        pending = self._pending.pop(frame.get("id"), None)
                    if pending is None:
                        continue
                    if frame.get("error"):
                        err = frame["error"]
                        pending.error = DshRuntimeError(
                            str(err.get("message") or err)[:1000] if isinstance(err, dict) else str(err)[:1000]
                        )
                    else:
                        pending.result = frame.get("result") or {}
                    pending.event.set()
                    continue
                method = frame.get("method")
                if method:
                    self._notify(method, frame.get("params") or {})
        finally:
            self._closed_reason = self._stderr_tail[-1200:] or "runtime exited"
            self._closed.set()
            with self._pending_lock:
                pending = list(self._pending.values())
                self._pending.clear()
            for p in pending:
                p.error = DshRuntimeError("dsh runtime exited")
                p.event.set()
            self._notify("__closed__", {"reason": self._closed_reason})

    def _notify(self, method, params):
        sid = params.get("sessionId") if isinstance(params, dict) else None
        with self._listeners_lock:
            listeners = list(self._listeners.get(str(sid or ""), ()))
        for callback in listeners:
            try:
                callback(method, params)
            except Exception:
                pass

    def subscribe(self, session_id, callback):
        sid = str(session_id or "")
        with self._listeners_lock:
            self._listeners.setdefault(sid, []).append(callback)

    def unsubscribe(self, session_id, callback):
        sid = str(session_id or "")
        with self._listeners_lock:
            rows = self._listeners.get(sid) or []
            self._listeners[sid] = [x for x in rows if x != callback]
            if not self._listeners[sid]:
                self._listeners.pop(sid, None)

    def request(self, method, params=None, timeout=120):
        if not self.alive:
            raise DshRuntimeError("dsh SDK runtime is not running")
        rid = next(self._ids)
        pending = _Pending()
        with self._pending_lock:
            self._pending[rid] = pending
        frame = {"jsonrpc": "2.0", "id": rid, "method": method}
        if params is not None:
            frame["params"] = params
        try:
            with self._write_lock:
                if not self.alive:
                    raise DshRuntimeError("dsh SDK runtime is not running")
                self.proc.stdin.write(json.dumps(frame, ensure_ascii=False) + "\n")
                self.proc.stdin.flush()
        except Exception as e:
            with self._pending_lock:
                self._pending.pop(rid, None)
            raise DshRuntimeError("dsh SDK write failed: %s" % str(e)[:300])
        if not pending.event.wait(timeout):
            with self._pending_lock:
                self._pending.pop(rid, None)
            raise DshRuntimeError("dsh SDK request timed out: %s" % method)
        if pending.error:
            raise pending.error
        return pending.result or {}

    def prompt(self, session_id, text, timeout=120):
        return self.request("session/prompt", {
            "sessionId": session_id,
            "contentBlocks": [{"type": "text", "text": text}],
        }, timeout=timeout)

    def cancel(self, session_id, timeout=10):
        try:
            self.request("session/cancel", {"sessionId": session_id}, timeout=timeout)
        except Exception:
            pass

    def run(self, *, session_id, text, on_event, cancel_event=None, timeout=600):
        """Queue one prompt and block until the agent is idle again.

        `on_event(event)` receives headless-compatible progress dicts, including
        `text_delta` from the live stream bridge and committed `text` events.
        """
        state = {
            "answer": "",
            "stream_answer": "",
            "saw_running": False,
            "turn_end": None,
            "error": "",
            "aborted": False,
            "done": threading.Event(),
            "closed": False,
        }

        def emit(ev):
            try:
                on_event(ev)
            except Exception:
                pass

        def listener(method, params):
            if method == "__closed__":
                state["closed"] = True
                state["error"] = state["error"] or "dsh runtime exited"
                state["done"].set()
                return
            if method == "session.status":
                status = params.get("status")
                if status == "running":
                    state["saw_running"] = True
                elif status == "idle" and state["saw_running"]:
                    state["done"].set()
                return
            if method == "session.stream":
                kind = params.get("kind")
                if kind == "text" and params.get("text"):
                    state["stream_answer"] = (state["stream_answer"] + str(params["text"]))[-200000:]
                    emit({"type": "text_delta", "text": str(params["text"])})
                elif kind == "reasoning" and params.get("text"):
                    # Reasoning deltas are high-volume; only committed reasoning
                    # is surfaced from assistant/message below.
                    return
                return
            if method != "session.event":
                return
            ev = params.get("event")
            if not isinstance(ev, dict):
                return
            typ = ev.get("type")
            data = ev.get("data") or {}
            if typ == "turn/start":
                emit({"type": "status", "phase": "turn_start", "turn": data.get("turn")})
            elif typ == "step/start":
                emit({"type": "status", "phase": "step_start", "turn": data.get("turn"), "step": data.get("step")})
            elif typ == "step/end":
                emit({"type": "status", "phase": "step_end", "turn": data.get("turn"), "step": data.get("step")})
            elif typ == "assistant/message":
                for block in ((data.get("message") or {}).get("content") or []):
                    if isinstance(block, dict) and block.get("type") == "reasoning" and block.get("text"):
                        emit({"type": "thinking", "text": str(block["text"])})
                txt = _text_of(data.get("message") or {})
                if txt:
                    state["answer"] = txt
                    emit({"type": "text", "text": txt})
            elif typ == "tool/call":
                raw = data.get("arguments")
                try:
                    parsed = json.loads(raw) if isinstance(raw, str) and raw else raw
                except Exception:
                    parsed = raw
                emit({"type": "tool_call", "tool": data.get("name") or "工具", "input": _bounded(parsed)})
            elif typ == "tool/result":
                msg = data.get("message") or {}
                result = _tool_result_text(msg) or ""
                status = "error" if msg.get("isError") else "ok"
                emit({"type": "tool_result", "status": status, "result": _bounded(result, 2000)})
            elif typ == "turn/end":
                reason = data.get("reason") or {}
                state["turn_end"] = reason
                if reason.get("kind") == "aborted":
                    state["aborted"] = True
                elif reason.get("kind") in ("error", "blocked"):
                    err = reason.get("error") or {}
                    state["error"] = str(err.get("message") or reason.get("kind"))[:600]
                    state["done"].set()

        self.subscribe(session_id, listener)
        try:
            self.prompt(session_id, text, timeout=120)
            started = time.time()
            while not state["done"].wait(0.5):
                if cancel_event is not None and cancel_event.is_set():
                    self.cancel(session_id)
                    state["aborted"] = True
                    state["done"].set()
                    break
                if state["closed"]:
                    break
                if time.time() - started > timeout:
                    self.cancel(session_id)
                    state["error"] = "dsh 运行超时（%ss）" % timeout
                    state["done"].set()
                    break
        finally:
            self.unsubscribe(session_id, listener)
        answer = state["answer"] or state["stream_answer"]
        return {
            "session_id": session_id,
            "answer": answer,
            "err": state["error"],
            "aborted": state["aborted"],
            "turn_end": state["turn_end"],
        }

    def close(self, reason=""):
        if self._closed.is_set() and self.proc is None:
            return
        self._closed_reason = reason or self._closed_reason
        self._closed.set()
        proc = self.proc
        self.proc = None
        if proc is not None:
            try:
                if proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=3)
                    except Exception:
                        proc.kill()
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
        self._notify("__closed__", {"reason": self._closed_reason})


_RUNTIMES = {}
_RUNTIMES_LOCK = threading.Lock()


def ensure_plugin_links(dsh_bin, backend_dir):
    """Make the custom SDK server able to import @deepseek-ai/*.

    ESM resolves imports from the plugin's own node_modules, so the repo cannot
    rely on a checked-in symlink (it would dangle in test containers that do not
    mount /opt/dsh). Create it inside the running backend instead.
    """
    node_modules = os.getenv("DSH_NODE_MODULES")
    if node_modules:
        # Android 独立包：引擎是扁平 node_modules，插件本身就在其中，
        # ESM 从插件目录向上即可解析 @deepseek-ai/*，无需再建软链。
        return Path(node_modules).is_dir()
    plugin = Path(backend_dir) / "app" / "dsh_plugins" / "sdk-server-lilune"
    # Do not resolve dsh_bin: the installed `bin/dsh` is itself a symlink into
    # lib/node_modules, and resolving it hides the version root we need.
    global_nm = Path(dsh_bin).parent.parent / "lib" / "node_modules" / (
        "@deepseek-ai/dsh/node_modules"
    )
    if not plugin.is_dir() or not global_nm.is_dir():
        return False
    link = plugin / "node_modules"
    try:
        if link.is_symlink():
            if link.exists():
                return True
            link.unlink()
        if not link.exists():
            link.symlink_to(global_nm, target_is_directory=True)
        return True
    except OSError:
        return False


def get_runtime(*, dsh_bin, cwd, env, provider, model, reasoning_effort=None):
    ensure_plugin_links(dsh_bin, cwd)
    # 代理进 key：runtime 是长驻进程，env 在启动时固定。代理切换（或预检
    # 判定不可用而改直连）后必须换 key 才会起一个带新 env 的进程，否则旧
    # HTTP(S)_PROXY 会一直挂在模型请求上。旧 key 的进程留着但不会被新请求
    # 复用，等代理状态变回时才会重新命中；空闲 runtime 不持有 session 写句柄。
    # API key 不进 key 本身，但进它的哈希：设置页换 API key 后必须重建进程，
    # 否则缓存复用的还是启动时 env 里的旧 key（403 订阅失效就是这么来的）。
    proxy = str(env.get("HTTPS_PROXY") or env.get("HTTP_PROXY")
                or env.get("https_proxy") or env.get("http_proxy") or "direct")
    key = (
        str(dsh_bin), str(provider), str(model), str(reasoning_effort or ""),
        hashlib.sha1((env.get("OPENCODE_GO_API_KEY") or "").encode()).hexdigest()[:12],
        proxy,
    )
    rt = None
    with _RUNTIMES_LOCK:
        rt = _RUNTIMES.get(key)
        if rt is not None and rt.alive:
            rt.last_used = time.time()
            return rt
        if rt is not None:
            rt.close("replaced")
        rt = DshSdkRuntime(
            dsh_bin=dsh_bin, cwd=cwd, env=env, provider=provider, model=model,
            reasoning_effort=reasoning_effort,
        )
        _RUNTIMES[key] = rt
    try:
        rt.start()
    except Exception:
        with _RUNTIMES_LOCK:
            if _RUNTIMES.get(key) is rt:
                _RUNTIMES.pop(key, None)
        rt.close("start failed")
        raise
    rt.last_used = time.time()
    return rt


def cancel_session(session_id, timeout=5):
    """Ask every live runtime to cancel this session; no runtime is started."""
    with _RUNTIMES_LOCK:
        rows = [rt for rt in _RUNTIMES.values() if rt.alive]
    for rt in rows:
        try:
            rt.cancel(session_id, timeout=timeout)
        except Exception:
            pass


def shutdown_runtimes():
    with _RUNTIMES_LOCK:
        rows = list(_RUNTIMES.values())
        _RUNTIMES.clear()
    for rt in rows:
        rt.close("backend shutdown")


def runtime_available(dsh_bin, dsh_home):
    """True when the custom SDK profile can be booted."""
    p = Path(dsh_home) / "profiles" / SDK_PROFILE / "package.json"
    try:
        return p.is_file() and Path(dsh_bin).is_file()
    except Exception:
        return False
