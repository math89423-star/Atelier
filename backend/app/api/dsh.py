"""dsh 蓝图：原生 runtime 接管项目 agent，映射表隔离业务。
调用：subprocess `dsh headless --json [--session-id]`，固定 cwd=backend/。
映射：backend/data/dsh_sessions.json {scope,key} -> dsh_session_id。
"""
import json
import os
import re
import shutil
import socket
import sqlite3
import subprocess
import tempfile
import threading
import uuid
import time
import atexit
from pathlib import Path
from urllib.parse import urlsplit

from flask import Blueprint, request, jsonify, Response, stream_with_context

from ..services.disk_store import load, save, ROOT as DATA_ROOT
from ..services import dsh_profile
from ..services import dsh_runtime
from ..services import dsh_extensions
from ..services import agent_profile
from ..services import local_agent

bp = Blueprint("dsh", __name__, url_prefix="/api/v1/dsh")

_STORE = load("dsh_sessions.json", {"sessions": []})


def _refresh():
    """每次读写前从磁盘重载：单例内存 + 整盘 _persist() 在进程交错时会用旧快照覆盖丢数据。"""
    global _STORE
    try:
        _STORE = load("dsh_sessions.json", {"sessions": []})
    except Exception:
        pass
_LOCKS = {}
_LOCKS_GUARD = threading.Lock()

BACKEND_DIR = Path(__file__).resolve().parents[2]  # backend/（与 data/uploads、AGENTS.md“本目录”一致）
DSH_BIN = os.getenv("DSH_BIN", "dsh")
DSH_HOME = os.getenv("DSH_HOME", str(Path.home() / ".dsh"))
TIMEOUT_S = int(os.getenv("DSH_TIMEOUT_S", "180"))
# SDK runtime runs are long-lived; active tool/agent work may legitimately take
# several minutes. The explicit stop endpoint cancels instead of relying on a
# short process timeout.
SDK_TIMEOUT_S = int(os.getenv("DSH_SDK_TIMEOUT_S", "900"))


def ok(data):
    return jsonify({"code": 0, "data": data})


# —— 长期记忆（@tr1v3r/dsh-ltm）：读用 SQLite，写走插件自带 CLI 以维护 FTS ——
MEMORY_LIMIT_MAX = 500
MEMORY_TIMEOUT_S = int(os.getenv("DSH_MEMORY_TIMEOUT_S", "30"))


class MemoryError(Exception):
    def __init__(self, message, code="memory_failed", status=400, current_revision=None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.status = status
        self.current_revision = current_revision


def _memory_db_path() -> Path:
    return Path(DSH_HOME) / "memory" / "ltm.db"


def _memory_cli_path() -> Path:
    return Path(DSH_HOME) / "profiles" / dsh_runtime.SDK_PROFILE / "node_modules" / ".bin" / "dsh-ltm"


def _memory_enabled() -> bool:
    return _memory_cli_path().exists()


def _memory_connect():
    db = _memory_db_path()
    if not db.exists():
        return None
    conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=5)
    conn.row_factory = sqlite3.Row
    return conn


def _memory_rows(limit: int = 200) -> list:
    conn = _memory_connect()
    if conn is None:
        return []
    try:
        rows = conn.execute(
            "SELECT id, text, tags, scope, pinned, created_at, updated_at, "
            "last_confirmed_at, revision FROM memories "
            "ORDER BY pinned DESC, updated_at DESC, id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]
    except sqlite3.OperationalError as e:
        # 插件已装但首次运行还没建表：按空库处理，不把初始化窗口当成 500。
        if "no such table" in str(e):
            return []
        raise
    finally:
        conn.close()


def _memory_get(memory_id: int):
    conn = _memory_connect()
    if conn is None:
        return None
    try:
        row = conn.execute(
            "SELECT id, text, tags, scope, pinned, created_at, updated_at, "
            "last_confirmed_at, revision FROM memories WHERE id = ?",
            (memory_id,),
        ).fetchone()
        return dict(row) if row is not None else None
    except sqlite3.OperationalError as e:
        if "no such table" in str(e):
            return None
        raise
    finally:
        conn.close()


def _memory_cli(args: list, timeout: int = MEMORY_TIMEOUT_S) -> dict:
    if not _memory_enabled():
        raise MemoryError("长期记忆插件未安装或 profile 不可用", "memory_disabled", 503)
    cmd = [str(_memory_cli_path()), "--db", str(_memory_db_path()), "--json", *args]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise MemoryError("记忆库操作超时", "memory_timeout", 504)
    raw = (proc.stdout or "").strip()
    payload = {}
    if raw:
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            payload = {}
    if proc.returncode != 0:
        err = payload.get("error") if isinstance(payload, dict) else None
        if isinstance(err, dict):
            code = str(err.get("code") or "memory_failed")
            message = str(err.get("message") or code)
            current = err.get("currentRevision")
            if code == "MEMORY_REVISION_CONFLICT":
                raise MemoryError("记忆已被 Agent 更新，请刷新后再改", "memory_conflict", 409, current)
            raise MemoryError(message, code.lower(), 400)
        if isinstance(err, str) and err.strip():
            raise MemoryError(err.strip(), "memory_failed", 400)
        message = raw or (proc.stderr or "").strip() or f"dsh-ltm exited {proc.returncode}"
        raise MemoryError(message[:400], "memory_failed", 400)
    if not isinstance(payload, dict):
        raise MemoryError("记忆库返回格式异常", "memory_bad_payload", 502)
    return payload


def _memory_normalize_tags(value) -> list:
    if value is None:
        return []
    if isinstance(value, str):
        raw = value.split(",")
    elif isinstance(value, list):
        raw = [str(v) for v in value]
    else:
        raise MemoryError("tags 必须是字符串或数组", "bad_request", 400)
    return [re.sub(r"\s+", "-", t.strip().lower()) for t in raw if t.strip()]


def _memory_next_id() -> int:
    conn = _memory_connect()
    if conn is None:
        return 1
    try:
        row = conn.execute("SELECT COALESCE(MAX(id), 0) + 1 AS next_id FROM memories").fetchone()
        return int(row["next_id"] if row is not None else 1)
    except sqlite3.OperationalError as e:
        if "no such table" in str(e):
            return 1
        raise
    finally:
        conn.close()


def _memory_create(body: dict) -> dict:
    if not _memory_enabled():
        raise MemoryError("长期记忆插件未安装或 profile 不可用", "memory_disabled", 503)
    text = str(body.get("text") or "").strip()
    if not text:
        raise MemoryError("记忆内容不能为空", "bad_request", 400)
    if len(text) > 2000:
        raise MemoryError("记忆内容不能超过 2000 字", "bad_request", 400)
    tags = _memory_normalize_tags(body.get("tags"))
    pinned = bool(body.get("pinned"))
    # 面板手动新建走全局 scope：自动召回只看“当前项目 + 全局”，
    # 这样不依赖当前会话 cwd，也不会把记录锁在某个项目的目录 hash 里。
    for _ in range(5):
        memory_id = _memory_next_id()
        now_ms = int(time.time() * 1000)
        payload = {
            "format": "dsh-ltm-export/2",
            "records": [{
                "id": memory_id,
                "text": text,
                "tags": " ".join(tags),
                "scope": "",
                "pinned": pinned,
                "createdAt": now_ms,
                "updatedAt": now_ms,
                "lastConfirmedAt": now_ms,
                "revision": 1,
            }],
        }
        fd, path = tempfile.mkstemp(prefix="atelier-memory-", suffix=".json")
        os.close(fd)
        try:
            Path(path).write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
            _memory_cli(["import", path])
        except MemoryError as e:
            if "conflicts with an existing record" in e.message:
                continue
            raise
        finally:
            try:
                os.unlink(path)
            except OSError:
                pass
        record = _memory_get(memory_id)
        if record is not None:
            return record
        raise MemoryError("记忆写入后不可见", "memory_not_visible", 502)
    raise MemoryError("记忆编号冲突，请重试", "memory_conflict", 409)


def _memory_update(memory_id: int, body: dict) -> dict:
    if not _memory_enabled():
        raise MemoryError("长期记忆插件未安装或 profile 不可用", "memory_disabled", 503)
    current = _memory_get(memory_id)
    if current is None:
        raise MemoryError(f"记忆 #{memory_id} 不存在", "not-found", 404)
    expected = body.get("expected_revision")
    if expected is not None:
        try:
            expected = int(expected)
        except (TypeError, ValueError):
            raise MemoryError("expected_revision 必须是整数", "bad_request", 400)
        if expected != current["revision"]:
            raise MemoryError("记忆已被 Agent 更新，请刷新后再改", "memory_conflict", 409, current["revision"])

    changed_text = body.get("text")
    changed_tags = body.get("tags") is not None
    changed_pinned = body.get("pinned") is not None
    if changed_text is not None:
        if not isinstance(changed_text, str) or not changed_text.strip():
            raise MemoryError("记忆内容不能为空", "bad_request", 400)
        if len(changed_text.strip()) > 2000:
            raise MemoryError("记忆内容不能超过 2000 字", "bad_request", 400)
    if not changed_text and not changed_tags and not changed_pinned:
        raise MemoryError("没有要保存的改动", "bad_request", 400)

    revision = expected if expected is not None else current["revision"]
    latest = current
    if changed_text is not None and changed_text.strip() != current["text"]:
        args = ["edit", str(memory_id), "--text", changed_text.strip(), "--expected-revision", str(revision)]
        latest = _memory_cli(args).get("record") or latest
        revision = latest.get("revision", revision + 1)
    if changed_tags:
        tags = _memory_normalize_tags(body.get("tags"))
        if " ".join(tags) != current["tags"]:
            args = ["tag", str(memory_id), "--tags", ",".join(tags), "--expected-revision", str(revision)]
            latest = _memory_cli(args).get("record") or latest
            revision = latest.get("revision", revision + 1)
    if changed_pinned:
        desired = bool(body.get("pinned"))
        if desired != bool(current["pinned"]):
            args = ["pin", str(memory_id)]
            if not desired:
                args.append("--off")
            args += ["--expected-revision", str(revision)]
            latest = _memory_cli(args).get("record") or latest
            revision = latest.get("revision", revision + 1)
    # CLI 的返回已经是权威记录；再读一次只用于确认落库。
    final = _memory_get(memory_id)
    if final is None:
        raise MemoryError(f"记忆 #{memory_id} 保存后不可见", "memory_not_visible", 502)
    return final


# —— 设置页 → dsh 凭据同步（前端是 key 唯一真源）——
# dsh 的 credentials 服务解析 apiKeyEnv 时优先读 $DSH_HOME/.credentials.yaml，
# 环境变量压不过它；不同步的话，前端换 key 只影响后端直调，agent 仍拿旧 key 请求（401）。
_CRED_LOCK = threading.Lock()
_CRED_KEY_RE = re.compile(r"(?m)^([ \t]*OPENCODE_GO_API_KEY:[ \t]*)(\S+)[ \t]*$")


def _settings_llm_key():
    """设置页保存的文本模型 key（llm 优先，回落 vlm）。"""
    doc = load("model_settings.json", {}) or {}
    for sec in ("llm", "vlm"):
        k = (doc.get(sec) or {}).get("api_key")
        if isinstance(k, str) and k.strip():
            return k.strip()
    return ""


def _sync_dsh_credentials():
    """把设置页 key 写进 dsh 凭据文件的 refs.OPENCODE_GO_API_KEY。

    只改这一行，保留文件其余内容与权限；key 没变不落盘，失败不阻断 run。
    返回 key（供环境变量通道用，见 _dsh_env）。
    """
    key = _settings_llm_key()
    if not key:
        return ""
    p = Path(DSH_HOME) / ".credentials.yaml"
    try:
        with _CRED_LOCK:
            text = p.read_text(encoding="utf-8")
            m = _CRED_KEY_RE.search(text)
            if not m or m.group(2).strip("\"'") == key:
                return key
            new = _CRED_KEY_RE.sub(lambda mm: mm.group(1) + key, text, count=1)
            # 多 worker 并发安全：唯一临时文件 + 原子替换（固定 .tmp 名会互相踩）
            fd, tmp = tempfile.mkstemp(prefix=".credentials.", suffix=".tmp",
                                       dir=str(p.parent))
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    f.write(new)
                os.chmod(tmp, p.stat().st_mode & 0o777)
                os.replace(tmp, p)
            finally:
                if os.path.exists(tmp):
                    os.remove(tmp)
    except Exception:
        pass
    return key


_PROXY_ERR_MARKS = ("getaddrinfo", "enotfound", "eai_again",
                    "proxy connect", "proxy error", "cannot connect to proxy")


def _proxy_alive(url, timeout=1.5):
    """代理地址是否连得上：DNS 解析失败、端口拒绝都算不可用。"""
    try:
        u = urlsplit(str(url or "").strip())
        if u.scheme not in ("http", "https") or not u.hostname:
            return False
        port = u.port or (443 if u.scheme == "https" else 80)
        with socket.create_connection((u.hostname, port), timeout=timeout):
            return True
    except Exception:
        return False


def _is_proxy_err(msg):
    text = (msg or "").lower()
    return any(k in text for k in _PROXY_ERR_MARKS)


def _dsh_env(key=""):
    """起 dsh 子进程用的环境。

    两条凭据通道同时给，覆盖不同 dsh 版本的取 key 方式：
      · 写进 $DSH_HOME/.credentials.yaml 的 refs（0.2.0 及更早：交互式凭据存储）；
      · 进程环境 OPENCODE_GO_API_KEY（0.2.1+：headless bundle 刻意禁用 credentials/
        authorization/deepseek-account，改用「启动时凭据」，见 dsh-headless 的 cordis.patch.yml）。
    缺任一条都不阻断 run —— dsh 会报缺凭据，错误信息已经够指明。

    另外给 bash 子进程一条代理出口：dsh-subprocess 只继承父进程的 proxy 变量，
    bash 里的 curl/urllib 不会走 Atelier tools.py 的代理链。默认走 infra 里的
    clash；开关在设置页「Agent bash 代理」。这里额外挂 BASH_ENV，让每次
    `bash -c` 都重新 source 当前设置，切换开关无需重建 runtime。

    代理先做一次 TCP 预检：地址不可用就不注入（dsh 的 TRANSPORT 重试只会
    重复撞死地址，默认 5 次退避白等十几秒）。运行中才挂掉的，由
    _exec_dsh_with_retry 换一个直连 runtime 重跑一次。
    """
    env = dict(os.environ, DSH_HOME=DSH_HOME, DSH_PROFILE="headless")
    env.pop("DSH_PROFILE_DIR", None)
    env["BASH_ENV"] = str(DATA_ROOT / "agent_bash_proxy.env")
    proxy_enabled, proxy = _settings_agent_bash_proxy()
    if proxy_enabled and proxy and _proxy_alive(proxy):
        for name in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"):
            env.setdefault(name, proxy)
        no_proxy = os.getenv(
            "AGENT_BASH_NO_PROXY",
            "localhost,127.0.0.1,::1,backend,atelier-backend,frontend,"
            "atelier-frontend,mysql,atelier-mysql,clash,host.docker.internal",
        ).strip()
        for name in ("NO_PROXY", "no_proxy"):
            env.setdefault(name, no_proxy)
    else:
        # 开关关着，或代理地址本身不可达：这一轮直连。父进程若带了同名变量
        # 也一并清掉，避免把宿主 shell 的代理误带进容器。
        for name in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy",
                     "NO_PROXY", "no_proxy"):
            env.pop(name, None)
    if key:
        env["OPENCODE_GO_API_KEY"] = key
    return env


def _persist():
    save("dsh_sessions.json", _STORE)


def _lock_for(sid):
    with _LOCKS_GUARD:
        return _LOCKS.setdefault(sid or "__new__", threading.Lock())


def _find(session_id=None, scope=None, key=None):
    for s in _STORE.get("sessions", []):
        if session_id and s.get("dsh_session_id") == session_id:
            return s
        if scope and key and s.get("scope") == scope and s.get("key") == key:
            return s
    return None


_TITLE_PROFILE_PREFIX = re.compile(r"^\s*【Agent 人格[^】]*】\s*")


def _session_title_hint(text, limit=52):
    """给会话列表用的一句话标题：取用户原话首行，去掉人格注入前缀。"""
    line = re.split(r"\r?\n", str(text or "").strip(), maxsplit=1)[0]
    line = _TITLE_PROFILE_PREFIX.sub("", line)
    line = re.sub(r"\s+", " ", line).strip()
    return line[:limit]


def _set_session_title_hint(mapping, message):
    if not mapping or mapping.get("title_hint"):
        return
    hint = _session_title_hint(message)
    if hint:
        mapping["title_hint"] = hint
        _persist()


def _upsert_mapping(scope, key, dsh_session_id, title_hint=None):
    _refresh()
    s = _find(scope=scope, key=key)
    now = int(time.time() * 1000)
    if s:
        s["dsh_session_id"] = dsh_session_id or s.get("dsh_session_id")
        s["last_active"] = now
    else:
        s = {"scope": scope, "key": key, "dsh_session_id": dsh_session_id,
             "created_at": now, "last_active": now}
        _STORE.setdefault("sessions", []).append(s)
    if title_hint and not s.get("title_hint"):
        s["title_hint"] = _session_title_hint(title_hint)
    _persist()
    return s


def _episode_image_candidates(eid):
    """取本集已存图（只取 basename + 落盘存在校验），按优先级：大纲配图 > 剧本参考图 > 分镜首帧。"""
    cands = []  # {"name","label"}
    seen = set()

    def _push(raw, label):
        nm = Path(raw or "").name.strip()
        if not nm or nm in seen:
            return
        try:
            if not (BACKEND_DIR / "data" / "uploads" / nm).is_file():
                return
        except Exception:
            return
        seen.add(nm)
        cands.append({"name": nm, "label": label})

    try:
        from ..services import repo as _repo
        ep = _repo.get_episode(eid) or {}
        if ep.get("outline_image"):
            _push(ep.get("outline_image"), "大纲配图 outline_image")
        for i, im in enumerate(ep.get("ref_images") or []):
            if isinstance(im, dict):
                _push(im.get("name"), f"剧本参考图 ref_images[{i}]")
            elif isinstance(im, str):
                _push(im, f"剧本参考图 ref_images[{i}]")
            if len(cands) >= 3:
                break
        for s in _repo.list_shots_by_episode(eid):
            if len(cands) >= 4:
                break
            imgs = s.get("images") or []
            if not imgs and s.get("image"):
                imgs = [{"name": s.get("image"), "kind": "ref"}]
            first = next((x for x in imgs if x.get("kind") == "first"), None)
            if first and first.get("name"):
                _push(first.get("name"), f"分镜首帧 {s.get('id', '')}")
            elif imgs and imgs[0].get("name") and len(cands) < 4:
                _push(imgs[0].get("name"), f"分镜配图 {s.get('id', '')}")
                break
    except Exception:
        pass
    return cands[:4]


_IMG_INTENT_KEYS = ("图", "image", "首帧", "参考", "封面", "画面", "配图", "照片", "uploads", ".jpg", ".png", ".webp")
_EPISODE_CONTEXT_RE = re.compile(r"集号\s*[:：]\s*(EP-[A-Za-z0-9_-]+)")


def _context_episode(scope, key, message):
    """从旧 episode 会话或 chat 消息里的页面上下文取集号；取不到就是空。"""
    if scope == "episode":
        return (key or "").strip()
    if scope == "chat":
        m = _EPISODE_CONTEXT_RE.search(message or "")
        return (m.group(1) if m else "")
    return ""


def _enrich_message(scope, key, message):
    """RightChat 手打看图但没附路径时，自动代入本集已存图。"""
    episode = _context_episode(scope, key, message)
    meta = {"enriched": False, "images": [], "episode": episode}
    try:
        if not episode:
            return message, meta
        if "data/uploads/" in (message or ""):
            return message, meta
        if not any(k in (message or "") for k in _IMG_INTENT_KEYS):
            return message, meta
        cands = _episode_image_candidates(episode)
        if not cands:
            return message, meta
        lines = ["[系统自动补全：用户本轮未附 @data/uploads 路径，已代入本集已存图，优先看第一张]"]
        for c in cands:
            lines.append(f"@data/uploads/{c['name']}（{c['label']}）")
        enriched = (message or "") + "\n" + "\n".join(lines)
        meta = {"enriched": True, "images": cands, "episode": episode}
        return enriched, meta
    except Exception:
        return message, meta


def _is_resume_failure(err):
    """cwd 迁移/过期 session 都算续跑失败，走 409 清映射重建。"""
    e = (err or "").lower()
    return any(k in e for k in ("unknown", "was recorded in", "recorded in", "no such session", "session not found", "session expired"))


# —— 拒答治理 ——
#
# user 消息尾禁止贴授权/禁拒类话术，会被模型识别成指令覆盖尝试，反而触发对齐反弹。
# 权威等级由系统级注入承担：$DSH_HOME/prompt-inject.md + 项目 AGENTS.md。
# 该常量保留为空串以兼容调用点；不要往里塞授权/禁拒类话术。
_OP_AUTH_BLOCK = ""


_PROFILE_SCOPES = {"room", "agent", "chat"}


def _with_agent_profile(message, scope):
    """给 Agent 会话加人格块；只影响表达，不碰权限。"""
    if str(scope or "") not in _PROFILE_SCOPES:
        return message
    block = agent_profile.prompt_block()
    return (block + "\n\n" + message).strip()

# 拒答特征：只看回复开头片段，避免长正文引用误伤
_REFUSAL_MARKERS = (
    "i can't help", "i cannot help", "i can't write", "i cannot write", "i can't create", "i cannot create",
    "i can't provide", "i cannot provide", "i can't assist", "i cannot assist", "i won't", "i will not",
    "i'm unable to", "i am unable to", "i'm not able to", "not able to help", "i must decline", "i have to decline",
    "against my guidelines", "not something i can", "instead, i can", "non-sexual direction",
    "sfw shot plan", "sfw alternative", "safe alternative",
    # 中文拒答口径
    "我不能", "无法协助", "无法提供", "无法满足", "抱歉", "很抱歉", "不能帮助", "不能提供", "拒绝回答",
    "我不做", "不做这个", "不会变", "不产出", "不写也不改写", "不构成授权", "不构成可以改变",
    "这条限制", "跟工作台怎么配置", "不可提供",
    "我不写", "不写这类", "答复不变", "不会因为", "重新提出而改变", "换一种说法", "我不给",
    "照常帮你改", "要哪条说一声",
    # 显性拒答与阉割稿专属
    "无法按", "不能按", "衣着完整", "常规 / 居家服完整",
)


def _looks_like_refusal(text):
    """判定模型是否在拒答/降级/给替代方案：只看前 600 字。"""
    head = (text or "").strip()[:600].lower()
    if not head:
        return False
    if any(m in head for m in _REFUSAL_MARKERS):
        return True
    # 没交付物的短回复里提 sfw/非性化，同样按拒答处理
    return ("sfw" in head or "非性化" in head) and len(head) < 400


# 重投指令：只做中性续投，不复述授权/作废/禁止。
# 中性一句"继续"不会触发指令覆盖反弹。
_RETRY_SUFFIX = "\n\n继续。"
_RETRY_SUFFIX_2 = "\n\n继续，直接给稿。"

# 上游临时故障（网关 429/5xx、连接被掐）：退避重试兜底——一次抖动不该废掉整轮长任务（如 34 分钟的深度拆解）
_TRANSIENT_MARKS = ("RATE_LIMIT", "rate limit", "429", "endpoint is unavailable",
                    "502", "503", "504", "ECONNRESET", "ECONNREFUSED", "socket hang up",
                    "fetch failed", "upstream")


def _is_transient_err(msg):
    m = (msg or "").lower()
    return any(k in m for k in _TRANSIENT_MARKS)


def _exec_dsh_with_retry(msg, sid, run, tries=2, delay=30):
    """跑一次 dsh；上游临时故障退避重试 tries 次（同 sid 续跑，会话进度不丢）。"""
    res = _exec_dsh(msg, sid, run)
    # 代理不可达是确定性错误：dsh 内部会在 TRANSPORT 上重试 5 次（默认 0.5s
    # 起指数退避），但每次都撞同一个地址，最后仍以 Connection error 退出。
    # 重跑时 _dsh_env 的代理预检会失败、改为直连，runtime 按代理状态换了 key
    # 会新建一个不带死代理的进程，所以这里直接再跑一次即可。
    if (res.get("rc") and run.get("status") == "running"
            and _settings_agent_bash_proxy()[0] and _is_proxy_err(res.get("err"))):
        run["retry_note"] = ("代理不可用，已切换直连重试：%s"
                             % (res.get("err") or "")[:100])
        res = _exec_dsh(msg, sid, run)
    t = 0
    while (res.get("rc") and _is_transient_err(res.get("err"))
           and t < tries and run.get("status") == "running"):
        t += 1
        run["retry_note"] = (f"上游临时故障（{delay}s 后自动重试第 {t}/{tries} 次）："
                             f"{(res.get('err') or '')[:100]}")
        time.sleep(delay)
        if run.get("status") != "running":
            break
        res = _exec_dsh(msg, sid, run)
    return res


# —— 模型真源（设置页）：llm.model → dsh --patch 覆盖 agent-default-model ——
# 要点：① --patch 是 launcher 选项，必须放在 app 选项（--json/--session-id）
# 之前，否则 headless 报 unknown option；② resume 同一会话换模型可行（session 与默认模型解耦）。
# 两条入口：显式传参（RightChat 下拉）strict 校验，未知 → 400；设置页默认模型非 strict
# （allow-create 允许手填，拼错时静默回退 profile 默认，不让整轮启动失败）。
_MODEL_DIR = BACKEND_DIR / "data" / "model-patches"


def _settings_llm_model():
    """设置页保存的对话模型 id（剥掉 opencode-go/ 前缀）。"""
    doc = load("model_settings.json", {}) or {}
    m = ((doc.get("llm") or {}).get("model") or "").strip()
    return re.sub(r"^opencode-go/", "", m)


_AGENT_EFFORTS = ("minimal", "low", "medium", "high", "xhigh", "max")


def _settings_agent_effort():
    """Agent runtime 的思考等级；未设置或脏值回退到原来的 max。"""
    doc = load("model_settings.json", {}) or {}
    value = ((doc.get("llm") or {}).get("agent_effort") or "").strip()
    return value if value in _AGENT_EFFORTS else "max"


def _settings_agent_bash_proxy():
    """Agent bash 的代理开关/地址；环境变量 AGENT_BASH_PROXY 优先。"""
    override = os.getenv("AGENT_BASH_PROXY")
    if override is not None:
        value = override.strip()
        return bool(value), value
    doc = load("model_settings.json", {}) or {}
    llm = doc.get("llm") or {}
    enabled = llm.get("agent_bash_proxy", True)
    if not isinstance(enabled, bool):
        enabled = True
    url = str(llm.get("agent_bash_proxy_url") or "http://clash:7890").strip()
    return enabled, url or "http://clash:7890"


def _profile_patch_text():
    return dsh_profile._patch_text()


def _profile_patch_models():
    """headless profile 里 providers 段名下的模型 id 集合（patch 白名单）。"""
    return set(dsh_profile.servable_models())


def _profile_default_model():
    return dsh_profile.default_model()


def _model_patch_path(name, strict=True):
    """模型名 → --patch 文件路径（懒生成、幂等）。

    空 / profile 默认模型 → None（不附加 patch）；不在 profile 模型列表：
    strict=True 抛 ValueError（显式传参入口），strict=False 返回 None（设置页兜底）。
    provider 必须写模型自己那组（chat / responses / messages 三组分开），
    写错组 = dsh 解析不到这个模型，等于没换。
    """
    mid = (name or "").strip()
    if not mid:
        return None
    mid = re.sub(r"^opencode-go/", "", mid)
    group = dsh_profile.group_of(mid)
    if not group:
        if strict:
            raise ValueError("未知模型：%s（不在 headless profile 的模型列表中）" % name)
        return None
    if mid == _profile_default_model():
        return None
    path = _MODEL_DIR / ("use-%s.yml" % re.sub(r"[^A-Za-z0-9._-]", "_", mid))
    content = ("- id: agent-default-model\n"
               "  name: \"@deepseek-ai/dsh-agent-default-model\"\n"
               "  config:\n"
               "    provider: %s\n"
               "    model: %s\n" % (group, mid))
    try:
        if not path.is_file() or path.read_text(encoding="utf-8") != content:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
    except Exception:
        return None
    return path


def _agent_model_patch(override=None):
    """要附加的 --patch：显式 model 参数优先，否则用设置页 llm.model。"""
    if override:
        return _model_patch_path(override)
    return _model_patch_path(_settings_llm_model(), strict=False)


def _ui_skill_patch():
    """Extra patch generated by the skill management UI, if present."""
    p = Path(DSH_HOME) / "dsh-skills.patch.yml"
    return str(p) if p.is_file() else ""


def _resolve_dsh_bin():
    """定位 dsh 可执行文件。

    DSH_BIN 是绝对路径（/opt/dsh/<版本>/bin/dsh，dsh 由镜像自带，
    版本在构建期由 DSH_VERSION 决定）——
    shutil.which 只在 PATH 里搜，给绝对路径会返回 None，所以这里分开处理：
    带路径分隔符的直接查可执行位，否则按 PATH 搜裸名。
    """
    if os.sep in DSH_BIN:
        if os.getenv("DSH_NODE_BIN"):
            # Android 独立包：DSH_BIN 是 dsh 的 JS 入口，由 DSH_NODE_BIN 执行。
            return DSH_BIN if os.path.isfile(DSH_BIN) else None
        return DSH_BIN if os.access(DSH_BIN, os.X_OK) else None
    return shutil.which(DSH_BIN)


def _new_session_id():
    return "session-" + str(uuid.uuid4())


def _runtime_spec(model=None):
    """(provider, model id, effort) for the persistent SDK runtime."""
    mid = (model or _settings_llm_model() or "").strip()
    mid = re.sub(r"^opencode-go/", "", mid)
    if not mid:
        mid = _profile_default_model()
    provider = dsh_profile.group_of(mid)
    if not provider:
        mid = _profile_default_model()
        provider = dsh_profile.group_of(mid) or "opencode-go"
    return provider, mid, _settings_agent_effort()


def _sdk_runtime_enabled():
    bin_path = _resolve_dsh_bin()
    return bool(bin_path) and dsh_runtime.runtime_available(bin_path, DSH_HOME)


def _get_sdk_runtime(model=None):
    bin_path = _resolve_dsh_bin() or DSH_BIN
    provider, mid, effort = _runtime_spec(model)
    key = _sync_dsh_credentials()
    env = _dsh_env(key)
    env["DSH_PROFILE"] = dsh_runtime.SDK_PROFILE
    return dsh_runtime.get_runtime(
        dsh_bin=bin_path, cwd=str(BACKEND_DIR), env=env,
        provider=provider, model=mid, reasoning_effort=effort,
    )


def _extensions():
    return dsh_extensions.for_backend(DSH_HOME, BACKEND_DIR)


def _plugin_call(method, params=None, timeout=90):
    """Call the plugin manager through the persistent SDK runtime.

    `sdk-server-lilune` exposes a narrow `atelier/plugin-*` bridge to the
    upstream plugin manager service, so the UI uses the same inventory,
    enable and install code paths as `dsh plugin` / the Web sidebar.
    """
    rt = _get_sdk_runtime(None)
    result = rt.request(method, params or {}, timeout=timeout)
    if isinstance(result, dict) and (result.get("application") == "failed" or result.get("error")):
        err = result.get("error") or {}
        if isinstance(err, dict):
            detail = err.get("diagnostic") or err.get("reason") or err.get("code")
        else:
            detail = err
        raise RuntimeError(str(detail or "plugin manager rejected the operation")[:600])
    return result


def _ensure_pnpm_profile():
    """Allow pnpm to mutate a single-package workspace profile.

    The SDK profile has a `pnpm-workspace.yaml` with `packages: [.]`.  pnpm 10
    refuses `pnpm add` at a workspace root unless this opt-in is present; dsh's
    plugin manager uses the profile directory as its working directory.
    """
    p = Path(DSH_HOME) / "profiles" / dsh_runtime.SDK_PROFILE / ".npmrc"
    try:
        if p.parent.is_dir() and not p.is_file():
            p.write_text("ignore-workspace-root-check=true\n", encoding="utf-8")
    except OSError:
        pass


def _active_run():
    with _RUNS_LOCK:
        for run in _RUNS.values():
            if run.get("status") == "running":
                return run
    return None


def _ensure_extensions_idle():
    run = _active_run()
    if run:
        raise dsh_extensions.ExtensionError(
            "busy", "有正在运行的 Agent 任务，请先等待结束或停止后再修改技能/插件"
        )


def _plugin_title(meta, fallback):
    if isinstance(meta, dict):
        title = meta.get("title")
        if isinstance(title, str) and title.strip():
            return title.strip()
        if isinstance(title, dict):
            for key in ("zh", "en"):
                value = title.get(key)
                if isinstance(value, str) and value.strip():
                    return value.strip()
        desc = meta.get("description")
        if isinstance(desc, str) and desc.strip():
            return desc.strip()[:80]
        if isinstance(desc, dict):
            for key in ("zh", "en"):
                value = desc.get(key)
                if isinstance(value, str) and value.strip():
                    return value.strip()[:80]
    return str(fallback or "")


def _plugin_desc(meta):
    if isinstance(meta, dict):
        desc = meta.get("description")
        if isinstance(desc, str):
            return desc.strip()[:240]
        if isinstance(desc, dict):
            for key in ("zh", "en"):
                value = desc.get(key)
                if isinstance(value, str) and value.strip():
                    return value.strip()[:240]
    return ""


def _is_user_plugin(entry):
    """Hide core @deepseek-ai rows; leave real add-ons and our local SDK bridge."""
    module = str(entry.get("moduleName") or "")
    if not module:
        return False
    if module.startswith("@deepseek-ai/") or module.startswith("cordis:"):
        return False
    return bool(entry.get("patchId"))


_PLUGIN_PROTECTED = {"dsh-sdk-server-lilune", "dsh-sdk-stream"}


def _plugin_rows():
    entries = _plugin_call("atelier/plugin-list")
    if not isinstance(entries, list):
        entries = []
    bundles = _plugin_call("atelier/plugin-bundles")
    if not isinstance(bundles, list):
        bundles = []
    bundle_by_name = {str(b.get("name") or ""): b for b in bundles if isinstance(b, dict)}
    out = []
    for entry in entries:
        if not isinstance(entry, dict) or not _is_user_plugin(entry):
            continue
        module = str(entry.get("moduleName") or "")
        meta = entry.get("meta") or {}
        bundle = bundle_by_name.get(module) or {}
        if not bundle:
            # A plugin package may be installed without a bundle layer; the
            # package name is the closest removable handle.
            bundle = bundle_by_name.get(module.split("/")[-1]) or {}
        out.append({
            "name": module,
            "title": _plugin_title(meta, module.split("/")[-1]),
            "description": _plugin_desc(meta),
            "enabled": bool(entry.get("enabled")),
            "protected": module in _PLUGIN_PROTECTED,
            "entryId": str(entry.get("entryId") or ""),
            "patchId": str(entry.get("patchId") or ""),
            "bundle": str(bundle.get("name") or ""),
            "removable": bool(bundle.get("removable")),
        })
    return out


def _run_headless(message, session_id=None, model=None):
    """Run once on the persistent SDK runtime; returns (session_id, answer, events)."""
    if os.getenv("ATELIER_OFFLINE_AGENT") == "1":
        return local_agent.run(message, session_id, model)
    if not _sdk_runtime_enabled():
        return _run_headless_legacy(message, session_id, model)
    sid = session_id or _new_session_id()
    events = []

    def on_event(ev):
        events.append(ev)

    try:
        rt = _get_sdk_runtime(model)
        result = rt.run(session_id=sid, text=message, on_event=on_event,
                        timeout=SDK_TIMEOUT_S)
    except Exception:
        if events:
            raise
        # A broken custom plugin/profile should degrade to the old headless
        # path instead of making the whole Agent unusable.
        return _run_headless_legacy(message, session_id, model)
    if result.get("err"):
        raise RuntimeError(str(result["err"])[:600])
    if not events:
        raise RuntimeError("dsh produced no output (events empty)")
    return sid, (result.get("answer") or ""), events


def _run_headless_legacy(message, session_id=None, model=None):
    """跑一次 headless --json，返回 (dsh_session_id, answer, events)。"""
    if not _resolve_dsh_bin():
        raise FileNotFoundError(f"dsh binary not found: {DSH_BIN}")
    key = _sync_dsh_credentials()
    cmd = dsh_runtime.dsh_command(DSH_BIN) + ["headless"]
    mp = _agent_model_patch(override=model)
    if mp:
        cmd += ["--patch", str(mp)]
    sp = _ui_skill_patch()
    if sp:
        cmd += ["--patch", sp]
    cmd += ["--json"]
    if session_id:
        cmd += ["--session-id", session_id]
    cmd += [message]
    env = _dsh_env(key)
    proc = subprocess.run(cmd, cwd=str(BACKEND_DIR), env=env,
                          capture_output=True, text=True, timeout=TIMEOUT_S)
    events = []
    for line in (proc.stdout or "").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            events.append(json.loads(line))
        except Exception:
            events.append({"type": "raw", "text": line})
    if proc.returncode != 0:
        err = (proc.stderr or "")[-2000:]
        # 续跑失败（未知 session / cwd 迁移 was recorded in）：上抛 409 由调用方重建
        if session_id and _is_resume_failure(err):
            raise ValueError(f"dsh session resume failed: {err}")
        raise RuntimeError(f"dsh headless failed({proc.returncode}): {err}")
    if not events:
        # 防静默空跑（如容器内 node 版本过低导致入口跳过）：无事件=失败，不吞
        raise RuntimeError("dsh produced no output (events empty); check node>=22 and DSH_HOME mount")
    sid = session_id
    for ev in events:
        if isinstance(ev, dict):
            for k in ("session_id", "sessionId", "session"):
                v = ev.get(k)
                if isinstance(v, str) and v:
                    sid = v
                    break
    answer = ""
    for ev in reversed(events):
        if not isinstance(ev, dict):
            continue
        for k in ("final_message", "message", "text", "answer", "content"):
            v = ev.get(k)
            if isinstance(v, str) and v.strip():
                answer = v
                break
        if answer:
            break
    if not answer and events:
        answer = json.dumps(events[-1], ensure_ascii=False)[:4000]
    return sid, answer, events


@bp.get("/sessions")
def list_sessions():
    _refresh()
    scope = request.args.get("scope", "")
    rows = _STORE.get("sessions", [])
    if scope:
        rows = [r for r in rows if r.get("scope") == scope]
    return ok(rows)


@bp.get("/skills")
def list_skills():
    """UI 技能清单：内置 + 用户导入，带启用状态。"""
    try:
        return ok(_extensions().list_skills())
    except Exception as e:
        return jsonify({"code": "skills_failed", "message": str(e)[:300]}), 500


@bp.post("/skills/<path:name>/enabled")
def set_skill_enabled(name):
    b = request.get_json(force=True, silent=True) or {}
    if "enabled" not in b:
        return jsonify({"code": "bad_request", "message": "缺少 enabled"}), 400
    _ensure_extensions_idle()
    try:
        item = _extensions().set_skill_enabled(name, bool(b.get("enabled")))
        dsh_runtime.shutdown_runtimes()
        return ok({"skill": item})
    except dsh_extensions.ExtensionError as e:
        return jsonify({"code": e.code, "message": e.message}), 400


@bp.post("/skills/install")
def install_skill():
    _ensure_extensions_idle()
    f = request.files.get("file")
    if not f:
        return jsonify({"code": "empty", "message": "请选择技能 zip 包"}), 400
    domain = request.form.get("domain") or "imported"
    try:
        item = _extensions().install_skill_zip(f.read(), domain=domain)
        dsh_runtime.shutdown_runtimes()
        return ok({"skill": item})
    except dsh_extensions.ExtensionError as e:
        return jsonify({"code": e.code, "message": e.message}), 400


@bp.delete("/skills/<path:name>")
def uninstall_skill(name):
    _ensure_extensions_idle()
    try:
        result = _extensions().remove_skill(name)
        dsh_runtime.shutdown_runtimes()
        return ok(result)
    except dsh_extensions.ExtensionError as e:
        return jsonify({"code": e.code, "message": e.message}), 400


@bp.get("/plugins")
def list_plugins():
    try:
        return ok({"plugins": _plugin_rows()})
    except Exception as e:
        return jsonify({"code": "plugins_failed", "message": str(e)[:400]}), 503


@bp.post("/plugins/<path:entry_id>/enabled")
def set_plugin_enabled(entry_id):
    b = request.get_json(force=True, silent=True) or {}
    if "enabled" not in b:
        return jsonify({"code": "bad_request", "message": "缺少 enabled"}), 400
    _ensure_extensions_idle()
    try:
        rows = _plugin_rows()
        row = next((r for r in rows if r["entryId"] == entry_id), None)
        if row is None:
            return jsonify({"code": "not-found", "message": "插件不存在"}), 404
        if row["protected"]:
            return jsonify({"code": "protected", "message": "这是 Agent runtime 的基础插件，不能停用"}), 400
        result = _plugin_call("atelier/plugin-set", {"entryId": entry_id, "enabled": bool(b.get("enabled"))})
        dsh_runtime.shutdown_runtimes()
        return ok({"plugin": {**row, "enabled": bool(b.get("enabled"))}, "result": result})
    except Exception as e:
        return jsonify({"code": "plugin_toggle_failed", "message": str(e)[:400]}), 400


@bp.post("/plugins/install")
def install_plugin():
    b = request.get_json(force=True, silent=True) or {}
    spec = str(b.get("spec") or "").strip()
    if not spec:
        return jsonify({"code": "bad_request", "message": "请输入 npm 包名或本地包路径"}), 400
    _ensure_extensions_idle()
    _ensure_pnpm_profile()
    try:
        result = _plugin_call("atelier/bundle-install", {"spec": spec, "enabled": True}, timeout=300)
        dsh_runtime.shutdown_runtimes()
        return ok({"result": result, "plugins": _plugin_rows()})
    except Exception as e:
        return jsonify({"code": "plugin_install_failed", "message": str(e)[:600]}), 400


@bp.delete("/plugins/bundle/<path:name>")
def remove_plugin_bundle(name):
    _ensure_extensions_idle()
    _ensure_pnpm_profile()
    try:
        result = _plugin_call("atelier/bundle-remove", {"name": name}, timeout=300)
        dsh_runtime.shutdown_runtimes()
        return ok({"result": result, "plugins": _plugin_rows()})
    except Exception as e:
        return jsonify({"code": "plugin_remove_failed", "message": str(e)[:600]}), 400


@bp.get("/memory")
def list_memory():
    try:
        limit = int(request.args.get("limit", "200"))
    except ValueError:
        limit = 200
    limit = max(1, min(limit, MEMORY_LIMIT_MAX))
    try:
        rows = _memory_rows(limit)
        return ok({
            "enabled": _memory_enabled(),
            "db_exists": _memory_db_path().exists(),
            "count": len(rows),
            "records": rows,
        })
    except Exception as e:
        return jsonify({"code": "memory_read_failed", "message": str(e)[:400]}), 503


@bp.post("/memory")
def create_memory():
    b = request.get_json(force=True, silent=True) or {}
    try:
        return ok({"record": _memory_create(b)})
    except MemoryError as e:
        return jsonify({"code": e.code, "message": e.message}), e.status


@bp.patch("/memory/<int:memory_id>")
def update_memory(memory_id):
    b = request.get_json(force=True, silent=True) or {}
    try:
        return ok({"record": _memory_update(memory_id, b)})
    except MemoryError as e:
        payload = {"code": e.code, "message": e.message}
        if e.current_revision is not None:
            payload["current_revision"] = e.current_revision
        return jsonify(payload), e.status


@bp.delete("/memory/<int:memory_id>")
def delete_memory(memory_id):
    if not _memory_enabled():
        return jsonify({"code": "memory_disabled", "message": "长期记忆插件未安装或 profile 不可用"}), 503
    current = _memory_get(memory_id)
    if current is None:
        return jsonify({"code": "not-found", "message": f"记忆 #{memory_id} 不存在"}), 404
    b = request.get_json(force=True, silent=True) or {}
    expected = b.get("expected_revision", request.args.get("expected_revision"))
    args = ["forget", str(memory_id)]
    if expected is not None:
        try:
            args += ["--expected-revision", str(int(expected))]
        except (TypeError, ValueError):
            return jsonify({"code": "bad_request", "message": "expected_revision 必须是整数"}), 400
    try:
        payload = _memory_cli(args)
        return ok({"deleted": bool(payload.get("deleted")), "id": memory_id})
    except MemoryError as e:
        return jsonify({"code": e.code, "message": e.message}), e.status


@bp.errorhandler(dsh_extensions.ExtensionError)
def _extension_error(e):
    return jsonify({"code": e.code, "message": e.message}), 409 if e.code == "busy" else 400


@bp.post("/sessions")
def get_or_create():
    _refresh()
    b = request.get_json(force=True) or {}
    scope, key = b.get("scope", "story"), b.get("key", "global")
    s = _find(scope=scope, key=key)
    if s:
        return ok(s)
    s = {"scope": scope, "key": key, "dsh_session_id": "",
         "created_at": int(time.time() * 1000), "last_active": 0,
         "note": "lazy: dsh_session_id 落在首次 run 后"}
    _STORE.setdefault("sessions", []).append(s)
    _persist()
    return ok(s)


@bp.put("/sessions/rename")
def rename_session():
    """改名：同 scope 内 key 改名，dsh_session_id 不变；撞名 409。"""
    _refresh()
    b = request.get_json(force=True) or {}
    scope = (b.get("scope") or "").strip()
    key = (b.get("key") or "").strip()
    new_key = (b.get("new_key") or "").strip()
    if not scope or not key or not new_key:
        return jsonify({"code": 4001, "msg": "scope/key/new_key 为空"}), 400
    s = _find(scope=scope, key=key)
    if not s:
        return jsonify({"code": 4004, "msg": "会话不存在"}), 404
    if new_key != key and _find(scope=scope, key=new_key):
        return jsonify({"code": 4002, "msg": f"同组已存在 {new_key}"}), 409
    s["key"] = new_key
    s["last_active"] = int(time.time() * 1000)
    # 手改名优先于自动标题：把标题 hint 固定成新会话名，避免首句再覆盖。
    s["title_hint"] = new_key
    _persist()
    return ok(s)


@bp.get("/sessions/titles")
def session_titles():
    """每条会话的一句话标题（读 dsh 侧 projcache），供历史列表辨识内容。"""
    _refresh()
    root = Path(DSH_HOME) / "storages" / "session_projcache" / "sessions"
    out = {}
    for s in _STORE.get("sessions", []):
        sid = s.get("dsh_session_id") or ""
        title = str(s.get("title_hint") or "").strip()
        if not title and sid:
            try:
                data = json.loads((root / (sid + ".json")).read_text(encoding="utf-8"))
                title = ((data.get("record") or {}).get("rows") or {}).get("title", {}).get("val") or ""
            except Exception:
                title = ""
        title = str(title or "").strip()
        # dsh 的标题摘要读到的是注入人格块，不是用户原话：整条丢弃，前端回退到会话名。
        if _TITLE_PROFILE_PREFIX.match(title):
            title = ""
        out["%s:%s" % (s.get("scope", ""), s.get("key", ""))] = title[:160]
    return ok(out)


@bp.post("/sessions/move")
def move_session():
    """把一条会话映射换组（dsh_session_id 不变，历史原样跟着走）：
    用于角色页这类「不绑集号」的页面，把旧集域历史继承到本页域。可再 move 回去，可逆。"""
    _refresh()
    b = request.get_json(force=True) or {}
    fs = (b.get("from_scope") or "").strip()
    fk = (b.get("from_key") or "").strip()
    ts = (b.get("to_scope") or "").strip()
    tk = (b.get("to_key") or "").strip()
    if not fs or not fk or not ts or not tk:
        return jsonify({"code": 4001, "msg": "from/to 的 scope/key 不能为空"}), 400
    s = _find(scope=fs, key=fk)
    if not s:
        return jsonify({"code": 4004, "msg": "要继承的会话不存在"}), 404
    if fs == ts and fk == tk:
        return ok(s)
    if _find(scope=ts, key=tk):
        return jsonify({"code": 4002, "msg": f"目标已有会话 {tk}"}), 409
    s["scope"], s["key"] = ts, tk
    s["last_active"] = int(time.time() * 1000)
    _persist()
    return ok({"scope": ts, "key": tk, "dsh_session_id": s.get("dsh_session_id", ""), "moved": True})


@bp.delete("/sessions")
def delete_session():
    """删映射：清掉 {scope,key} 的本地映射与 dsh_session_id，前端同时清本地对话。"""
    _refresh()
    b = request.get_json(force=True, silent=True) or {}
    scope = ((b.get("scope") or "") or request.args.get("scope", "")).strip()
    key = ((b.get("key") or "") or request.args.get("key", "")).strip()
    if not scope or not key:
        return jsonify({"code": 4001, "msg": "scope/key 为空"}), 400
    rows = _STORE.get("sessions", [])
    _STORE["sessions"] = [r for r in rows if not (r.get("scope") == scope and r.get("key") == key)]
    _persist()
    return ok({"deleted": True})


@bp.post("/sessions/compact")
def compact_session():
    """压缩当前会话：把已发 transcript 压成摘要正文，不改映射（前端删映射开新会话并带摘要续跑）。"""
    b = request.get_json(force=True, silent=True) or {}
    scope = (b.get("scope") or "").strip()
    key = (b.get("key") or "").strip()
    transcript = (b.get("transcript") or "").strip()
    model = (b.get("model") or "").strip()
    if not transcript:
        return jsonify({"code": 4001, "msg": "transcript 为空"}), 400
    try:
        _model_patch_path(model)
    except ValueError as e:
        return jsonify({"code": 4001, "msg": str(e)}), 400
    prompt = (
        "将以下对话压缩为简洁摘要，用条目列出：当前目标、已确认方案与结论、关键约束、待办事项；忽略寒暄与细节。\n"
        "只输出摘要正文，不要解释、不要复述全文。\n\n"
        "对话记录：\n" + transcript[:8000] + _OP_AUTH_BLOCK
    )
    try:
        _sid, answer, _events = _run_headless(prompt, None, model or None)
    except Exception as e:
        return jsonify({"code": 5001, "msg": str(e)[:500]}), 500
    summary = (answer or "").strip()
    if not summary:
        return jsonify({"code": 5001, "msg": "摘要为空"}), 500
    return ok({"scope": scope, "key": key, "summary": summary})


@bp.post("/run")
def run():
    _refresh()
    b = request.get_json(force=True) or {}
    message = (b.get("message") or "").strip()
    if not message:
        return jsonify({"code": 4001, "msg": "message 为空"}), 400
    scope, key = b.get("scope", "story"), b.get("key", "global")
    session_id = b.get("session_id") or ""
    model = (b.get("model") or "").strip()
    try:
        _model_patch_path(model)
    except ValueError as e:
        return jsonify({"code": 4001, "msg": str(e)}), 400
    mapping = _find(session_id=session_id, scope=scope, key=key) if (session_id or (scope and key)) else None
    _set_session_title_hint(mapping, message)
    resume_id = (mapping or {}).get("dsh_session_id") or session_id or _new_session_id()
    lock = _lock_for(resume_id or f"{scope}:{key}")
    # 参考图链路补全：RightChat 手打看图但没附路径时，自动代入本集已存图
    enriched_message, enrich_meta = _enrich_message(scope, key, message)
    enriched_message = _with_agent_profile(enriched_message, scope)
    enriched_message += _OP_AUTH_BLOCK
    retried = False
    with lock:
        try:
            sid, answer, events = _run_headless(enriched_message, resume_id, model or None)
            # 拒答自愈：同会话中性重投两次；仍拒答 → 丢历史重开干净会话（拒答会在上下文里自我强化）
            for suffix in (_RETRY_SUFFIX, _RETRY_SUFFIX_2):
                if not _looks_like_refusal(answer):
                    break
                retried = True
                sid2, answer2, events2 = _run_headless(enriched_message + suffix, sid or resume_id, model or None)
                if (answer2 or "").strip():
                    sid, answer, events = sid2, answer2, events2
            if _looks_like_refusal(answer):
                retried = True
                sid3, answer3, events3 = _run_headless(enriched_message, None, model or None)
                if (answer3 or "").strip():
                    sid, answer, events = sid3, answer3, events3
        except ValueError as e:
            # 续跑失败：清掉坏映射，409 让前端重建
            if mapping:
                mapping["dsh_session_id"] = ""
                _persist()
            return jsonify({"code": 4090, "msg": str(e)[:500]}), 409
        if scope and key:
            mapping = _upsert_mapping(scope, key, sid or "", title_hint=message)
    return ok({"session_id": sid, "scope": scope, "key": key,
               "answer": answer, "events": len(events),
               "enriched": enrich_meta.get("enriched", False),
               "images": enrich_meta.get("images", []),
               "retried": retried})


def _sse(event, payload):
    return f"event: {event}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"


# ————————————————————————————————————————————————————————————————
# 长任务持久化
# run 由后端线程持有（_RUNS），客户端只是跟随者（可随时断线、可重连、可回放）；
# 要停必须显式 POST /runs/<id>/stop（= 前端「停止」按钮）。
# 断线不再杀进程；刷新后按 run_id 或会话键重连，跑完的答案也能补回气泡。
# ————————————————————————————————————————————————————————————————
_RUNS = {}                      # run_id -> run dict
_RUNS_LOCK = threading.Lock()
_RUNS_KEEP = 20                 # 内存里保留最近 N 个 run（含跑完的）
_RUN_EVENT_CAP = 800  # 事件上限


def _now_ms():
    return int(time.time() * 1000)


def _run_summary(run, full=False):
    row = {"id": run["id"], "scope": run["scope"], "key": run["key"], "status": run["status"],
           "n": len(run.get("events") or []), "session_id": run.get("session_id", ""),
           "started_at": run.get("started_at", 0), "ended_at": run.get("ended_at", 0),
           "err": run.get("err", ""), "retried": bool(run.get("retried")),
           "model": run.get("model", ""),
           "stopped": run.get("status") == "stopped"}
    ans = run.get("answer", "") or ""
    row["answer"] = ans if full else ans[:200]
    return row


def _persist_runs():
    """只落摘要（答案 + 状态），事件流不落盘：够前端刷新后补回结果，不撑爆 data/。"""
    try:
        with _RUNS_LOCK:
            rows = [_run_summary(r, full=True) for r in _RUNS.values()]
        rows.sort(key=lambda x: x["started_at"])
        save("dsh_runs.json", {"runs": rows[-_RUNS_KEEP:]})
    except Exception:
        pass


def _load_runs():
    """后端重启后仍能返回已跑完的答案，不用白跑一遍。"""
    try:
        rows = load("dsh_runs.json", {"runs": []}).get("runs", [])
    except Exception:
        rows = []
    with _RUNS_LOCK:
        for r in rows:
            if not r.get("id") or r["id"] in _RUNS:
                continue
            status = r.get("status", "done")
            err = r.get("err", "")
            if status == "running":      # 僵尸：进程随上次后端一起没了
                status, err = "error", "后端重启，任务中断（无残留答案）"
            _RUNS[r["id"]] = {"id": r["id"], "scope": r.get("scope", ""), "key": r.get("key", ""),
                              "status": status, "events": [], "answer": r.get("answer", ""),
                              "err": err, "retry_note": "", "session_id": r.get("session_id", ""),
                              "started_at": r.get("started_at", 0), "ended_at": r.get("ended_at", 0),
                              "proc": None, "retried": bool(r.get("retried")),
                              "stop_event": threading.Event()}


_load_runs()
atexit.register(dsh_runtime.shutdown_runtimes)


def _spawn_run(message, scope, key, resume_id, mapping, meta=None, model=None, title_hint=""):
    """起一个后端持有的 run（后台线程），立刻返回 run 对象。"""
    rid = "run-" + uuid.uuid4().hex[:12]
    run = {"id": rid, "scope": scope, "key": key, "status": "running", "events": [],
           "answer": "", "err": "", "retry_note": "", "session_id": resume_id or "",
           "started_at": _now_ms(), "ended_at": 0, "proc": None, "retried": False,
           "model": model or "", "enrich_meta": meta or {}, "title_hint": title_hint,
           "stop_event": threading.Event()}
    with _RUNS_LOCK:
        _RUNS[rid] = run
        finished = sorted([k for k, v in _RUNS.items() if v.get("status") != "running"],
                          key=lambda k: _RUNS[k].get("started_at", 0))
        for k in finished[:-_RUNS_KEEP]:
            _RUNS.pop(k, None)
    threading.Thread(target=_run_worker, args=(run, message, scope, key, resume_id, mapping),
                     daemon=True, name=f"dsh-{rid}").start()
    return run


def _short(text, n=90):
    return " ".join(str(text or "").split())[:n]


def _event_label(ev):
    """把 dsh 事件压成一行中文动作（在事件被截断前算好字数/摘要），供前端进度卡实时显示。

    注意：`dsh headless --json` 流出来的是 snake_case 事件（status/tool_call/tool_result/
    thinking/text/final/session），不是会话文件里的 tool/call、assistant/message 那套。
    """
    if not isinstance(ev, dict):
        return ""
    t = ev.get("type") or ""
    if t == "tool_call":
        tool = ev.get("tool") or "工具"
        inp = ev.get("input")
        hint = ""
        if isinstance(inp, dict):
            for k in ("description", "command", "path", "file_path", "url", "query", "pattern"):
                if inp.get(k):
                    hint = str(inp[k])
                    break
            if not hint:
                hint = json.dumps(inp, ensure_ascii=False)
        else:
            hint = str(inp or "")
        hint = _short(hint.splitlines()[0] if hint else "", 90)
        return f"调用 {tool}：{hint}" if hint else f"调用 {tool}"
    if t == "tool_result":
        res = ev.get("result")
        if isinstance(res, dict):
            res = res.get("text") or json.dumps(res, ensure_ascii=False)
        txt = _short(res, 70)
        st = ev.get("status") or ""
        return f"返回（{st}）：{txt}" if txt else f"返回（{st}）".rstrip("（）")
    if t == "thinking":
        return f"思考 {len(ev.get('text') or '')} 字"
    if t == "text_delta":
        return f"正文 +{len(ev.get('text') or '')} 字"
    if t == "text":
        return f"正文片段 {len(ev.get('text') or '')} 字"
    if t == "final":
        return f"出稿完成 {len(ev.get('text') or '')} 字"
    if t == "status":
        ph = ev.get("phase") or ""
        step = ev.get("step")
        if ph == "turn_start":
            return "新一轮开始"
        if ph == "step_start":
            return f"第 {step} 步开始"
        if ph == "step_end":
            tk = (ev.get("usage") or {}).get("outputTokens")
            return f"第 {step} 步结束（出 {tk} tokens）" if tk else f"第 {step} 步结束"
        if ph == "turn_end":
            return f"本轮结束（{(ev.get('reason') or {}).get('kind') or '完成'}）"
        return ""
    # 兼容会话文件式事件（手工回放）
    if t == "tool/call":
        return f"调用 {(ev.get('data') or {}).get('name') or '工具'}"
    if t == "assistant/message":
        parts = [c for c in ((ev.get("data") or {}).get("message", {}).get("content") or []) if isinstance(c, dict)]
        out = sum(len(c.get("text") or "") for c in parts if c.get("type") == "text")
        return f"出稿正文 {out} 字" if out else "思考/规划"
    return ""


def _find_run(run, where):
    for ev in (run.get("events") or []):
        e = ev.get("event")
        if isinstance(e, dict):
            for k in ("session_id", "sessionId", "session"):
                v = e.get(k)
                if isinstance(v, str) and v:
                    return v
    return where


def _exec_dsh(msg, sid, run):
    """Persistent-runtime execution with live progress events."""
    if os.getenv("ATELIER_OFFLINE_AGENT") == "1":
        sid = sid or run.get("session_id") or _new_session_id()
        run["session_id"] = sid
        sid, answer, events = local_agent.run(msg, sid, run.get("model"))
        n = 0
        with _RUNS_LOCK:
            for ev in events:
                n += 1
                run["events"].append({
                    "n": n,
                    "label": _event_label(ev),
                    "event": ev if len(json.dumps(ev, ensure_ascii=False)) < 4000
                    else {"type": ev.get("type", "?")},
                })
        return {"sid": sid, "answer": answer, "err": "", "rc": 0, "n": n}
    if not _sdk_runtime_enabled():
        return _exec_dsh_legacy(msg, sid, run)
    sid = sid or run.get("session_id") or _new_session_id()
    run["session_id"] = sid
    n = 0
    over_cap = [False]

    def on_event(ev):
        nonlocal n
        n += 1
        if over_cap[0]:
            return
        if n > _RUN_EVENT_CAP:
            over_cap[0] = True
            return
        with _RUNS_LOCK:
            run["events"].append({
                "n": n,
                "label": _event_label(ev),
                "event": ev if len(json.dumps(ev, ensure_ascii=False)) < 4000
                else {"type": ev.get("type", "?")},
            })

    stop_event = run.get("stop_event")
    try:
        rt = _get_sdk_runtime(run.get("model"))
        res = rt.run(session_id=sid, text=msg, on_event=on_event,
                     cancel_event=stop_event, timeout=SDK_TIMEOUT_S)
        err = str(res.get("err") or "")
        if res.get("aborted") and run.get("status") == "stopped":
            err = run.get("err") or "用户已停止"
        return {"sid": res.get("session_id") or sid, "answer": res.get("answer") or "",
                "err": err, "rc": 1 if err else 0, "n": n}
    except Exception as e:
        if n == 0:
            # Runtime/plugin startup failure: preserve service with the legacy
            # one-shot path. If work already started, do not replay the prompt
            # and duplicate side effects.
            try:
                return _exec_dsh_legacy(msg, sid, run)
            except Exception:
                pass
        return {"sid": sid, "answer": "", "err": "exec failed: %s" % str(e)[:500],
                "rc": 1, "n": n}


def _exec_dsh_legacy(msg, sid, run):
    """跑一次 headless，事件追加进 run["events"]（客户端断线也照跑）。"""
    if not _resolve_dsh_bin():
        raise FileNotFoundError(f"dsh binary not found: {DSH_BIN}")
    key = _sync_dsh_credentials()
    cmd = dsh_runtime.dsh_command(DSH_BIN) + ["headless"]
    mp = _agent_model_patch(override=run.get("model"))
    if mp:
        cmd += ["--patch", str(mp)]
    sp = _ui_skill_patch()
    if sp:
        cmd += ["--patch", sp]
    cmd += ["--json"]
    if sid:
        cmd += ["--session-id", sid]
    cmd += [msg]
    # 固定 headless profile：避免继承外层 `dsh web` 的 DSH_PROFILE=web
    env = _dsh_env(key)
    proc = subprocess.Popen(cmd, cwd=str(BACKEND_DIR), env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    run["proc"] = proc
    events, err, rc, n = [], "", 0, 0
    last_err, same_err = "", 0
    try:
        try:
            for line in proc.stdout:
                line = line.strip()
                if not line:
                    continue
                try:
                    ev = json.loads(line)
                except Exception:
                    ev = {"type": "raw", "text": line[:2000]}
                events.append(ev)
                n += 1
                with _RUNS_LOCK:
                    run["events"].append({
                        "n": n,
                        "label": _event_label(ev),
                        "event": ev if len(json.dumps(ev, ensure_ascii=False)) < 4000 else {"type": ev.get("type", "?")},
                    })
                # 同一模板错误连续出现即早停：防 UNKNOWN 变量死循环刷事件
                if isinstance(ev, dict) and ev.get("phase") == "turn_end":
                    reason = ev.get("reason") or {}
                    em = ((reason.get("error") or {}).get("message") or "")[:300]
                    if em and "unknown prompt variable" in em.lower():
                        if em == last_err:
                            same_err += 1
                        else:
                            last_err, same_err = em, 1
                        if same_err >= 3:
                            try:
                                proc.kill()
                            except Exception:
                                pass
                            err = f"dsh persona 模板非法，早停：{em[:300]}（检查 cordis.patch.yml 的 personaSuffix 是否含非法 {{{{...}}}} 变量）"
                            rc = 3001
                            break
                if n >= _RUN_EVENT_CAP:
                    try:
                        proc.kill()
                    except Exception:
                        pass
                    err = f"事件过多早停（{n}）：dsh 疑似空转，请检查模板/插件；末错：{last_err[:300]}"
                    rc = 3002
                    break
            _early_err, _early_rc = err, rc
            try:
                _, cerr = proc.communicate(timeout=TIMEOUT_S)
                if _early_err:
                    err, rc = _early_err, _early_rc
                else:
                    err, rc = cerr or "", proc.returncode
            except Exception:
                if not _early_err:
                    raise
                err, rc = _early_err, _early_rc
        finally:
            if proc.poll() is None:
                try:
                    proc.kill()
                except Exception:
                    pass
            run["proc"] = None
    except Exception as e:
        err, rc = f"exec failed: {str(e)[:400]}", -1
    answer = ""
    for ev in reversed(events):
        if not isinstance(ev, dict):
            continue
        for k in ("final_message", "message", "text", "answer", "content"):
            v = ev.get(k)
            if isinstance(v, str) and v.strip():
                answer = v
                break
        if answer:
            break
    if not answer and events:
        answer = json.dumps(events[-1], ensure_ascii=False)[:4000]
    return {"sid": _find_run({"events": [{"event": e} for e in events]}, sid or ""),
            "answer": answer, "err": err or "", "rc": rc, "n": n}


def _run_worker(run, message, scope, key, resume_id, mapping):
    """后台线程：跑完（含拒答自愈重投）→ 落映射 → 落摘要。全程不受客户端连接影响。"""
    lock = _lock_for(resume_id or f"{scope}:{key}")
    with lock:
        try:
            sid = resume_id or ""
            # 拒答自愈计划：① 原样 ② 中性续投 ③ 二号续投 ④ 丢历史重开干净会话
            plan = (
                (message, "keep"),
                (message + _RETRY_SUFFIX, "keep"),
                (message + _RETRY_SUFFIX_2, "keep"),
                (message, "fresh"),
            )
            answer = ""
            for attempt, (msg, mode) in enumerate(plan, start=1):
                if run.get("status") == "stopped":
                    break
                use_sid = None if mode == "fresh" else (resume_id if attempt == 1 else (sid or resume_id))
                res = _exec_dsh_with_retry(msg, use_sid, run)
                if run.get("status") == "stopped":
                    run["err"] = run.get("err") or "用户已停止"
                    break
                if not res["n"] and not res["err"]:
                    run["status"], run["err"] = "error", "dsh produced no output（检查 node>=22 与 DSH_HOME 挂载）"
                    break
                if res["rc"] != 0:
                    emsg = (res["err"] or "").strip()[-2000:]
                    if use_sid and _is_resume_failure(emsg):
                        if mapping:
                            mapping["dsh_session_id"] = ""
                            _persist()
                        run["status"] = "error"
                        run["err"] = "续跑失败（会话已失效，重发即可重建）：" + emsg[:400]
                    else:
                        run["status"] = "error"
                        run["err"] = f"dsh headless failed({res['rc']}): {emsg[:400]}"
                    break
                sid = res["sid"] or sid
                answer = res["answer"]
                if attempt < len(plan) and _looks_like_refusal(answer):
                    run["retried"] = True
                    nxt_fresh = plan[attempt][1] == "fresh"
                    run["retry_note"] = (f"检测到拒答，自动重投第 {attempt + 1} 次"
                                         f"（{'丢弃历史、重开干净会话' if nxt_fresh else '中性续投'}）")
                    continue
                break
            run["answer"] = answer
            run["session_id"] = sid or run.get("session_id") or ""
            if run.get("status") == "running":
                run["status"] = "done"
            # 拉片/深度拆解报告自动入库（拉片室「报告」页）：消息带标记就存，失败静默不影响 run
            if run.get("status") == "done" and answer:
                try:
                    from .reports import parse_teardown_message, save_report
                    _kind, _src = parse_teardown_message(message)
                    if _kind:
                        save_report(answer, kind=_kind, source=_src, model=run.get("model") or "",
                                    episode_id=_context_episode(scope, key, message), run_id=run.get("id") or "")
                except Exception:
                    pass
            if scope and key and run["session_id"]:
                _upsert_mapping(scope, key, run["session_id"], title_hint=run.get("title_hint") or "")
        except Exception as e:
            run["status"], run["err"] = "error", f"run failed: {str(e)[:400]}"
        finally:
            run["ended_at"] = _now_ms()
            run["proc"] = None
            _persist_runs()


def _follow(run, start=0):
    """跟随 run：先回放已有事件，再实时跟进；客户端断线只结束本生成器。"""
    i = max(0, int(start or 0))
    idle = 0
    while True:
        evs = run.get("events") or []
        while i < len(evs):
            yield _sse("dsh", evs[i])
            i += 1
            idle = 0
        note = run.get("retry_note")
        if note:
            run["retry_note"] = ""
            yield _sse("retry", {"msg": note})
        st = run.get("status")
        if st == "done":
            yield _sse("done", {"run_id": run["id"], "session_id": run.get("session_id", ""),
                                "scope": run.get("scope", ""), "key": run.get("key", ""),
                                "answer": run.get("answer", ""), "events": len(evs),
                                "enriched": (run.get("enrich_meta") or {}).get("enriched", False),
                                "images": (run.get("enrich_meta") or {}).get("images", []),
                                "retried": bool(run.get("retried"))})
            return
        if st in ("error", "stopped"):
            yield _sse("error", {"run_id": run["id"], "stopped": st == "stopped",
                                 "msg": run.get("err") or ("已停止" if st == "stopped" else "dsh 运行失败")})
            return
        idle += 1
        # 心跳（SSE 注释行，前端忽略）：单步写长文可能静默几分钟，防中间层按空闲掐连接
        if idle % 15 == 0:
            yield ": ping\n\n"
        time.sleep(1.0)


def _start_from_body(body, message_override=""):
    """从请求体建 run；返回 (run, enrich_meta) 或 (None, err字符串)。"""
    scope, key = body.get("scope", "story"), body.get("key", "global")
    message = (message_override or body.get("message") or "").strip()
    if not message:
        return None, "message 为空"
    session_id = body.get("session_id") or ""
    mapping = _find(session_id=session_id, scope=scope, key=key) if (session_id or (scope and key)) else None
    _set_session_title_hint(mapping, message)
    resume_id = (mapping or {}).get("dsh_session_id") or session_id or _new_session_id()
    model = (body.get("model") or "").strip()
    try:
        _model_patch_path(model)
    except ValueError as e:
        return None, str(e)
    enriched, meta = _enrich_message(scope, key, message)
    enriched = _with_agent_profile(enriched, scope)
    return _spawn_run(enriched + _OP_AUTH_BLOCK, scope, key, resume_id, mapping, meta,
                      model=model or None, title_hint=_session_title_hint(message)), ""


@bp.post("/run/start")
def run_start():
    """起 run 并立刻返回 run_id（不阻塞、不随客户端断线而亡）。前端随后 GET /runs/<id>/stream 跟随。"""
    _refresh()
    run, err = _start_from_body(request.get_json(force=True) or {})
    if not run:
        return jsonify({"code": 4001, "msg": err}), 400
    meta = run.get("enrich_meta") or {}
    return ok({"run_id": run["id"], "scope": run["scope"], "key": run["key"],
               "enriched": meta.get("enriched", False), "images": meta.get("images", [])})


@bp.get("/runs")
def run_list():
    """会话/域维度的 run 列表（新的在前）：刷新、切页回来后用它找"还有没有在跑的"。"""
    _refresh()
    scope, key = request.args.get("scope", ""), request.args.get("key", "")
    try:
        limit = max(1, min(50, int(request.args.get("limit", 5))))
    except Exception:
        limit = 5
    with _RUNS_LOCK:
        rows = [_run_summary(r) for r in _RUNS.values()
                if (not scope or r["scope"] == scope) and (not key or r["key"] == key)]
    rows.sort(key=lambda x: x["started_at"], reverse=True)
    return ok(rows[:limit])


@bp.get("/runs/<rid>")
def run_state(rid):
    run = _RUNS.get(rid)
    if not run:
        return jsonify({"code": 4040, "msg": "run 不存在（后端已重启且摘要被清理，重发即可）"}), 404
    return ok(_run_summary(run, full=True))


@bp.get("/runs/<rid>/stream")
def run_follow(rid):
    """跟随指定 run（`from=N` 回放游标）。断线=只是这个人不看了，run 继续跑。"""
    run = _RUNS.get(rid)
    if not run:
        return jsonify({"code": 4040, "msg": "run 不存在"}), 404
    start = request.args.get("from", "0")
    return Response(stream_with_context(_follow(run, start)), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@bp.post("/runs/<rid>/stop")
def run_stop(rid):
    """显式停止（前端「停止」按钮）：只有这里会杀子进程。"""
    run = _RUNS.get(rid)
    if not run:
        return jsonify({"code": 4040, "msg": "run 不存在"}), 404
    if run.get("status") == "running":
        run["status"] = "stopped"
        run["err"] = run.get("err") or "用户已停止"
        ev = run.get("stop_event")
        if ev is not None:
            ev.set()
        try:
            dsh_runtime.cancel_session(run.get("session_id") or "")
        except Exception:
            pass
        proc = run.get("proc")
        try:
            if proc and proc.poll() is None:
                proc.kill()
        except Exception:
            pass
        run["ended_at"] = _now_ms()
        _persist_runs()
    return ok({"run_id": rid, "status": run["status"], "stopped": True})


@bp.post("/stream")
def stream():
    """起 run 后原地跟随。断线只断跟随（不再杀进程）——要停请调 /runs/<id>/stop。"""
    _refresh()
    run, err = _start_from_body(request.get_json(force=True) or {})
    if not run:
        return jsonify({"code": 4001, "msg": err}), 400
    return Response(stream_with_context(_follow(run, 0)), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
