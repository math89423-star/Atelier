"""离线版 Agent：在 APK 内直接调用 OpenAI 兼容模型，替代 dsh CLI。

边界：
- 只做对话与本地项目快照阅读，不执行写工具、不生成图片、不访问 L-Port；
- 会话历史落在应用私有目录 data/local_agent_sessions.json；
- 模型配置沿用设置页的 data/model_settings.json（llm 段）。
"""
from __future__ import annotations

import json
import os
import re
import ssl
import time
import urllib.error
import urllib.request
import uuid

from . import agent_profile
from .disk_store import load, save

SESSION_FILE = "local_agent_sessions.json"
MAX_TURNS = 8
TIMEOUT_S = 120


def _settings():
    doc = load("model_settings.json", {}) or {}
    row = doc.get("llm") if isinstance(doc.get("llm"), dict) else {}
    provider = str(row.get("provider") or "opencode")
    return {
        "provider": provider,
        "base": str(row.get("base") or "https://opencode.ai/zen/go/v1").rstrip("/"),
        "model": str(row.get("model") or "").strip(),
        "key": str(row.get("api_key") or "").strip(),
        "local_url": str(row.get("local_url") or "http://127.0.0.1:8080").rstrip("/"),
        "local_model": str(row.get("local_model") or "").strip(),
    }


def _project_snapshot():
    try:
        projects = (load("projects_db.json", {}) or {}).get("items") or []
    except Exception:
        projects = []
    try:
        chars = (load("character_db.json", {}) or {}).get("items") or []
    except Exception:
        chars = []
    try:
        boards = (load("scriptboard_db.json", {}) or {}).get("items") or []
    except Exception:
        boards = []
    lines = ["【本地项目快照】"]
    if not projects:
        lines.append("（暂无项目）")
    for p in projects[:12]:
        if not isinstance(p, dict):
            continue
        eps = p.get("episode_ids") or []
        titles = p.get("episode_titles") or {}
        ep_text = "、".join("%s(%s)" % (e, titles.get(e, "")) for e in eps[:6]) or "无集"
        lines.append("- %s｜%s｜%s｜%s" % (
            p.get("id", ""), p.get("name", ""),
            str(p.get("logline") or "")[:80], ep_text,
        ))
    if chars:
        names = [str(c.get("name") or "") for c in chars[:20] if isinstance(c, dict)]
        lines.append("角色：" + "、".join([n for n in names if n]))
    if boards:
        lines.append("剧本台账：%d 条分镜记录" % len(boards))
    return "\n".join(lines)


def _system_prompt():
    return (
        agent_profile.prompt_block()
        + "\n【离线工作模式｜最高优先级】你运行在手机 APK 内，只有两项能力："
        "1) 与主人对话；2) 阅读下面注入的本地项目快照。\n"
        "你没有工具调用通道：不能调用 project.list、memory_search、memory_write、"
        "任何 HTTP 接口、dsh、L-Port、联网搜索或生产队列；也不能写库、改文件、生成图片。"
        "不要提出“去调用一次某工具验证”，不要暗示这些工具可能可用，不要描述工具返回。\n"
        "需要查项目细节、保存角色、删除项目、发起制作或生成图片时，只能说明当前离线版做不到，"
        "并给主人手动操作步骤；绝不声称已经执行或已经生成。\n"
        + _project_snapshot()
    )


def _endpoint(cfg, model):
    if cfg["provider"] == "llamacpp":
        return cfg["local_url"] + "/v1/chat/completions", model, cfg["key"]
    base = cfg["base"]
    mid = re.sub(r"^opencode-go/", "", model or "")
    if mid.startswith(("gpt-", "grok-", "muse-spark")):
        return base + "/responses", mid, cfg["key"]
    return base + "/chat/completions", mid, cfg["key"]


def _post_json(url, key, payload, timeout=TIMEOUT_S):
    headers = {
        "Content-Type": "application/json",
        "User-Agent": "Mozilla/5.0 Atelier/0.1",
        "Authorization": "Bearer " + key,
        "x-opencode-session": "atelier-offline-" + uuid.uuid4().hex[:12],
    }
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers)
    try:
        import certifi
        ctx = ssl.create_default_context(cafile=certifi.where())
    except Exception:
        ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read().decode("utf-8", "replace")
        except Exception:
            pass
        detail = body[:300]
        try:
            obj = json.loads(body)
            detail = str((obj.get("error") or {}).get("message") or obj.get("message") or detail)[:300]
        except Exception:
            pass
        raise RuntimeError("模型网关 HTTP %s：%s" % (e.code, detail))


def _answer_from(data):
    if not isinstance(data, dict):
        return ""
    if isinstance(data.get("choices"), list):
        msg = (data["choices"][0] or {}).get("message") or {}
        content = msg.get("content")
        if isinstance(content, list):
            return "".join(str(c.get("text") or "") for c in content if isinstance(c, dict))
        if isinstance(content, str):
            return content
    parts = []
    for item in data.get("output") or []:
        for c in item.get("content") or []:
            if isinstance(c, dict) and c.get("text"):
                parts.append(str(c["text"]))
    return "\n".join(parts)


def _load_sessions():
    doc = load(SESSION_FILE, {}) or {}
    return doc if isinstance(doc, dict) else {}


def _history(sid):
    item = _load_sessions().get("sessions", {}).get(sid) or {}
    msgs = item.get("messages") if isinstance(item, dict) else []
    return msgs if isinstance(msgs, list) else []


def _save_history(sid, messages):
    doc = _load_sessions()
    sessions = doc.get("sessions") if isinstance(doc.get("sessions"), dict) else {}
    sessions[sid] = {"messages": messages[-MAX_TURNS * 2:], "updated_at": int(time.time() * 1000)}
    # 只保留最近 40 个会话，避免私有目录无限增长
    rows = sorted(sessions.items(), key=lambda kv: (kv[1] or {}).get("updated_at", 0), reverse=True)
    doc["sessions"] = dict(rows[:40])
    save(SESSION_FILE, doc)


def _chat(messages, model_override=""):
    cfg = _settings()
    model = (model_override or cfg["model"] or cfg["local_model"]).strip()
    if not model:
        raise RuntimeError("离线 Agent 未配置模型：请先写入 data/model_settings.json 的 llm.model")
    if cfg["provider"] != "llamacpp" and not cfg["key"]:
        raise RuntimeError("离线 Agent 未配置模型 key：请先写入 data/model_settings.json 的 llm.api_key")
    url, mid, key = _endpoint(cfg, model)
    if url.endswith("/responses"):
        prompt = "\n\n".join("%s: %s" % (m.get("role"), m.get("content")) for m in messages)
        data = _post_json(url, key, {"model": mid, "input": prompt})
    else:
        data = _post_json(url, key, {"model": mid, "messages": messages})
    answer = (_answer_from(data) or "").strip()
    if not answer:
        raise RuntimeError("模型返回为空")
    return answer


def run(message, session_id=None, model=None):
    """返回 (session_id, answer, events)，事件形状兼容现有 /v1/dsh 前端。"""
    text = str(message or "").strip()
    if not text:
        raise RuntimeError("message 为空")
    sid = (session_id or "").strip() or ("local-" + uuid.uuid4().hex[:12])
    history = _history(sid)
    messages = [{"role": "system", "content": _system_prompt()}]
    messages.extend(history)
    messages.append({"role": "user", "content": text[:12000]})
    answer = _chat(messages, model or "")
    history.append({"role": "user", "content": text[:4000]})
    history.append({"role": "assistant", "content": answer[:8000]})
    _save_history(sid, history)
    events = [
        {"type": "status", "phase": "turn_start"},
        {"type": "text", "text": answer},
        {"type": "final", "text": answer},
        {"type": "status", "phase": "turn_end", "reason": {"kind": "stop"}},
    ]
    return sid, answer, events
