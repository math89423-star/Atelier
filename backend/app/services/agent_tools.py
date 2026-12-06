"""Agent 工具网关：白名单、参数校验、确认门、幂等账本、审计。

M1 约束：
- 只调现有领域路由（127.0.0.1:5001 回环），不直接写 data/*.json；
- `read` / `draft` 立即执行；`write` 必须带 idempotency_key，先返回一次性审批 token；
- 审批 token 绑定工具 + 参数摘要，过期 / 拒绝 / 已消费后不得再执行；
- 每次调用（含未知工具、拒绝、失败）都追加 agent_audit.json。
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

from .disk_store import load, save

LOOPBACK_BASE = os.getenv("AGENT_LOOPBACK_BASE", "http://127.0.0.1:5001").rstrip("/")
HTTP_TIMEOUT_S = max(3, int(os.getenv("AGENT_TOOL_TIMEOUT_S", "30")))
APPROVAL_TTL_S = max(60, int(os.getenv("AGENT_APPROVAL_TTL_S", "1800")))

AUDIT_FILE = "agent_audit.json"
APPROVAL_FILE = "agent_approvals.json"
MODE_FILE = "agent_modes.json"
_SECRET_KEYS = {"token", "secret", "password", "authorization", "api_key", "apikey",
                "idempotency_key", "approval_token"}
_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")

_AUDIT_LOCK = threading.RLock()
_APPROVAL_LOCK = threading.RLock()
_DECISION_LOCK = threading.RLock()
_MODE_LOCK = threading.RLock()
_MODES = {"ideation", "production"}


class ToolError(Exception):
    """网关拒绝或执行失败；http_status / code / msg 供 API 原样返回。"""

    def __init__(self, msg, http_status=400, code=4001, data=None):
        super().__init__(msg)
        self.msg = msg
        self.http_status = http_status
        self.code = code
        self.data = data or {}


def ok(data):
    return {"code": 0, "data": data}


def _schema(props, required=()):
    return {
        "type": "object",
        "properties": props,
        "required": list(required),
        "additionalProperties": False,
    }


def _s(desc, max_len=None, min_len=0):
    out = {"type": "string", "description": desc}
    if max_len is not None:
        out["maxLength"] = max_len
    if min_len:
        out["minLength"] = min_len
    return out


def _obj(desc):
    return {"type": "object", "description": desc}


def _arr(desc):
    return {"type": "array", "description": desc}


TOOLS = {
    "art.plan.list": {
        "name": "art.plan.list", "method": "GET", "path": "/api/v1/art/plans",
        "query_params": ["status"],
        "permission": "read", "description": "列出美术方案（只读摘要），供 Agent 讨论时定位 plan_id",
        "schema": _schema({"status": _s("方案状态过滤，可选", 32)}),
    },
    "art.plan.get": {
        "name": "art.plan.get", "method": "GET", "path": "/api/v1/art/plans/{plan_id}",
        "path_params": ["plan_id"],
        "permission": "read", "description": "读取一个美术方案全文（意图、引擎、备注、回传状态）",
        "schema": _schema({"plan_id": _s("方案号", 64, 1)}, ("plan_id",)),
    },
    "art.plan.save": {
        "name": "art.plan.save", "method": "POST", "path": "/api/v1/art/plans",
        "permission": "draft",
        "description": "把讨论定稿的美术方案写进方案库（新建或更新）；只落方案，不触发生产。"
                       "新建必须给 project_id（或 shot_id）；改已有方案传 id。",
        "schema": _schema({
            "id": _s("已有方案号；新建留空", 64),
            "project_id": _s("归属项目号；新建必填", 64),
            "shot_id": _s("绑定镜号，可选", 64),
            "title": _s("方案标题", 200),
            "intent_text": _s("画面意图全文（中文一段话）", 4000),
            "engines": _arr("目标引擎键名数组：novelai / tsubaki3 / seedream / flux / sdxl / cloud 等"),
            "ref_images": _arr("参考图数组，元素 {name, path?, url?}，最多 6 张"),
            "note": _s("备注", 2000),
            "page_mode": _s("panel / page，可选", 16),
        }),
    },
    "art.production.submit": {
        "name": "art.production.submit", "method": "POST",
        "path": "/api/v1/art/plans/{plan_id}/production/submit",
        "path_params": ["plan_id"],
        "permission": "draft",
        "description": "把方案做成任务单交给 L-Port；能不能执行由对方判断，本工具只交单",
        "schema": _schema({
            "plan_id": _s("方案号", 64, 1),
            "task_description": _s("一句话任务描述，不传用方案标题", 80),
            "task_doc": _s("markdown 详细说明，自由填写；不传按方案意图与约束生成底稿", 8000),
            "include_last_artifact": {"type": "boolean", "description": "把上一版成图一并作为资源带上，默认是"},
        }, ("plan_id",)),
    },
    "art.production.status": {
        "name": "art.production.status", "method": "GET",
        "path": "/api/v1/art/plans/{plan_id}/production",
        "path_params": ["plan_id"],
        "permission": "read", "description": "读取该方案最新的生产工单、容量、任务与成图状态",
        "schema": _schema({"plan_id": _s("方案号", 64, 1)}, ("plan_id",)),
    },
    "art.production.pause": {
        "name": "art.production.pause", "method": "POST",
        "path": "/api/v1/art/production/tasks/{task_id}/pause",
        "path_params": ["task_id"],
        "permission": "draft",
        "description": "暂停任务单；task_id 就是 Task_ID，提交时返回的那个",
        "schema": _schema({"task_id": _s("Task_ID", 64, 1)}, ("task_id",)),
    },
    "art.production.resume": {
        "name": "art.production.resume", "method": "POST",
        "path": "/api/v1/art/production/tasks/{task_id}/resume",
        "path_params": ["task_id"],
        "permission": "draft", "description": "继续一张暂停中的任务单",
        "schema": _schema({"task_id": _s("Task_ID", 64, 1)}, ("task_id",)),
    },
    "art.production.cancel": {
        "name": "art.production.cancel", "method": "POST",
        "path": "/api/v1/art/production/tasks/{task_id}/cancel",
        "path_params": ["task_id"],
        "permission": "draft", "description": "取消任务单；已结束的单不能再取消",
        "schema": _schema({"task_id": _s("Task_ID", 64, 1)}, ("task_id",)),
    },
    "art.production.retry": {
        "name": "art.production.retry", "method": "POST",
        "path": "/api/v1/art/production/tasks/{task_id}/retry",
        "path_params": ["task_id"],
        "permission": "draft", "description": "让失败或取消的任务单用同一个 Task_ID 重跑",
        "schema": _schema({"task_id": _s("Task_ID", 64, 1)}, ("task_id",)),
    },
    "art.production.reply": {
        "name": "art.production.reply", "method": "POST",
        "path": "/api/v1/art/production/tasks/{task_id}/reply",
        "path_params": ["task_id"],
        "permission": "draft", "description": "回答 L-Port 在任务单里的提问，让单据继续往下走",
        "schema": _schema({
            "task_id": _s("Task_ID", 64, 1),
            "text": _s("回答内容", 4000, 1),
        }, ("task_id", "text")),
    },
    "project.list": {
        "name": "project.list", "method": "GET", "path": "/api/v1/projects",
        "permission": "read", "description": "列出项目与集号归属",
        "schema": _schema({}),
    },
    "project.episodes": {
        "name": "project.episodes", "method": "GET",
        "path": "/api/v1/projects/{project_id}/episodes",
        "path_params": ["project_id"],
        "permission": "read", "description": "读取一个项目的集、阶段与镜数",
        "schema": _schema({"project_id": _s("项目号", 64, 1)}, ("project_id",)),
    },
    "project.delete": {
        "name": "project.delete", "method": "DELETE",
        "path": "/api/v1/projects/{project_id}",
        "path_params": ["project_id"],
        "permission": "write", "destructive": True,
        "description": "删除一个项目；必须显式指定 project_id 和 mode，不可逆，需审批与幂等键",
        "schema": _schema({
            "project_id": _s("目标项目号", 64, 1),
            "mode": {
                "type": "string",
                "description": "detach 只移除项目条目并保留集/镜头/角色数据；cascade 连数据一起清理",
                "enum": ["detach", "cascade"],
            },
        }, ("project_id", "mode")),
    },
    "project.create": {
        "name": "project.create", "method": "POST", "path": "/api/v1/projects",
        "permission": "write",
        "description": "新建项目；可顺带挂入一个已有集号，需审批与幂等键",
        "schema": _schema({
            "name": _s("项目名", 80, 1),
            "logline": _s("一句话简介，可选", 240),
            "cover_url": _s("封面地址，可选", 500),
            "episode_id": _s("顺带挂入的集号，可选", 64),
            "episode_title": _s("该集标题，可选", 120),
        }, ("name",)),
    },
    "project.update": {
        "name": "project.update", "method": "PUT",
        "path": "/api/v1/projects/{project_id}",
        "path_params": ["project_id"],
        "permission": "write",
        "description": "改项目名/简介/封面/当前集，或增删集号；需审批与幂等键",
        "schema": _schema({
            "project_id": _s("项目号", 64, 1),
            "name": _s("新项目名，可选", 80),
            "logline": _s("新简介，可选", 240),
            "cover_url": _s("新封面地址，可选", 500),
            "current_episode_id": _s("切到哪一集，可选", 64),
            "add_episode_ids": _arr("要加入的集号，可选"),
            "remove_episode_ids": _arr("要移出的集号，可选"),
        }, ("project_id",)),
    },
    "story.list": {
        "name": "story.list", "method": "GET", "path": "/api/v1/story/list",
        "permission": "read", "description": "读取故事草稿与已确认方向",
        "schema": _schema({}),
    },
    "story.suggest": {
        "name": "story.suggest", "method": "POST", "path": "/api/v1/story/suggest",
        "permission": "draft", "description": "生成三条故事方向草稿（只写 drafts）",
        "schema": _schema({"idea": _s("故事一句话", 500, 1)}, ("idea",)),
    },
    "story.confirm": {
        "name": "story.confirm", "method": "POST", "path": "/api/v1/story/confirm",
        "permission": "write", "description": "确认一个故事方向为正式记录；需审批与幂等键",
        "schema": _schema({"pick": _obj("选中的故事方向")}, ("pick",)),
    },
    "story.confirm_to_episode": {
        "name": "story.confirm_to_episode", "method": "POST",
        "path": "/api/v1/story/confirm-to-episode",
        "permission": "write", "description": "确认方向并落集底稿；仅空盘写入，不覆盖人工稿",
        "schema": _schema({
            "pick": _obj("选中的故事方向"),
            "episode_id": _s("目标集号", 64, 1),
            "cast": _arr("角色名列表，可选"),
        }, ("pick", "episode_id")),
    },
    "character.list": {
        "name": "character.list", "method": "GET", "path": "/api/v1/characters",
        "query_params": ["project_id"],
        "permission": "read", "description": "列出角色，可按项目过滤",
        "schema": _schema({"project_id": _s("项目号，可选", 64)}),
    },
    "character.gallery": {
        "name": "character.gallery", "method": "GET", "path": "/api/v1/characters/gallery",
        "query_params": ["project_id"],
        "permission": "read", "description": "角色墙摘要：头像、四维、服装与版本数",
        "schema": _schema({"project_id": _s("项目号，可选", 64)}),
    },
    "character.create": {
        "name": "character.create", "method": "POST", "path": "/api/v1/characters/upsert",
        "permission": "write",
        "description": "把 Agent 写好的角色保存进指定项目角色库；同项目同名更新原角色，需审批与幂等键",
        "schema": _schema({
            "project_id": _s("目标项目号", 64, 1),
            "name": _s("角色名", 80, 1),
            "identity": _s("身份 / 阵营 / 职业", 500),
            "hairstyle": _s("发型与发色", 500),
            "face": _s("脸型与五官", 500),
            "physique": _s("体型与姿态", 500),
            "anchor_en": _s("英文锚定提示词", 1000),
        }, ("project_id", "name")),
    },
    "character.slots": {
        "name": "character.slots", "method": "GET",
        "path": "/api/v1/characters/{character_id}/slot-prompts",
        "path_params": ["character_id"],
        "permission": "read", "description": "读取角色槽位提示词",
        "schema": _schema({"character_id": _s("角色号", 64, 1)}, ("character_id",)),
    },
    "board.stage": {
        "name": "board.stage", "method": "GET",
        "path": "/api/v1/scriptboard/episode/{episode_id}/stage",
        "path_params": ["episode_id"],
        "permission": "read", "description": "读取一集阶段、审查、投递与回执摘要",
        "schema": _schema({"episode_id": _s("集号", 64, 1)}, ("episode_id",)),
    },
    "board.shots": {
        "name": "board.shots", "method": "GET", "path": "/api/v1/scriptboard/shots",
        "query_params": ["episode_id"],
        "permission": "read", "description": "读取一集的镜头列表",
        "schema": _schema({"episode_id": _s("集号", 64, 1)}, ("episode_id",)),
    },
    "board.create_shot": {
        "name": "board.create_shot", "method": "POST", "path": "/api/v1/scriptboard/shots",
        "permission": "write", "description": "新建一个分镜镜号；需审批与幂等键",
        "schema": _schema({
            "episode_id": _s("集号", 64, 1),
            "duty": _s("这一镜要做什么", 4000, 1),
            "duty_en": _s("英文 duty，可选", 4000),
            "duration_s": {"type": "number", "description": "1-15 秒", "minimum": 1, "maximum": 15},
            "sound": _s("声音", 4000),
            "key_text_en": _s("画面关键英文", 4000),
            "camera": _obj("crop / height / movement"),
            "tier": _s("sfw / 空", 16),
            "gen_mode": _s("生成方式", 32),
            "note": _s("备注", 500),
        }, ("episode_id", "duty")),
    },
    "board.validate": {
        "name": "board.validate", "method": "POST",
        "path": "/api/v1/scriptboard/screenplay/validate/{episode_id}",
        "path_params": ["episode_id"],
        "permission": "read", "description": "校验一集剧本结构，不写库",
        "schema": _schema({"episode_id": _s("集号", 64, 1)}, ("episode_id",)),
    },
    "director.assemble": {
        "name": "director.assemble", "method": "POST",
        "path": "/api/v1/director/prompts/assemble-episode/{episode_id}",
        "path_params": ["episode_id"],
        "permission": "read", "description": "按集组装导演提示词，不写库",
        "schema": _schema({
            "episode_id": _s("集号", 64, 1),
            "style_bible": _s("风格圣经", 4000),
            "tier": _s("sfw / 空", 16),
            "engine": _s("h3 / pixai", 16),
            "ref_mode": _s("startframe / reference", 32),
            "video_model": _s("视频模型，可选", 80),
        }, ("episode_id",)),
    },
    "artifact.read": {
        "name": "artifact.read", "method": "GET",
        "path": "/api/v1/agent/artifacts/{artifact_id}",
        "path_params": ["artifact_id"],
        "permission": "read",
        "description": "读取产物索引条目（含摘要与去精修入口）",
        "schema": _schema({"artifact_id": _s("产物号", 64, 1)}, ("artifact_id",)),
    },
}


def tool_catalog():
    """给前端 / dsh 白名单；不暴露内部执行细节。"""
    out = []
    for name, t in TOOLS.items():
        out.append({
            "name": name,
            "method": t["method"],
            "endpoint": t["path"],
            "permission": t["permission"],
            "destructive": bool(t.get("destructive", False)),
            "description": t["description"],
            "args_schema": t["schema"],
            "enabled": bool(t.get("enabled", True)),
        })
    return out


def _hash(value):
    return hashlib.sha256(str(value).encode("utf-8")).hexdigest()


def _json_canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _digest(obj):
    return _hash(_json_canonical(obj))


def _now_ms():
    return int(time.time() * 1000)


def _new_id(prefix):
    return prefix + uuid.uuid4().hex[:12].upper()


def _load_audit():
    doc = load(AUDIT_FILE, {"records": []})
    if not isinstance(doc, dict) or not isinstance(doc.get("records"), list):
        return {"records": []}
    return doc


def _load_approvals():
    doc = load(APPROVAL_FILE, {"items": []})
    if not isinstance(doc, dict) or not isinstance(doc.get("items"), list):
        return {"items": []}
    return doc


def _load_modes():
    doc = load(MODE_FILE, {"items": {}})
    if not isinstance(doc, dict) or not isinstance(doc.get("items"), dict):
        return {"items": {}}
    return doc


def _append_audit(record):
    """追加不可变快照；每条记录独立 dict，后续变更不会改写历史。"""
    with _AUDIT_LOCK:
        doc = _load_audit()
        doc["records"].append(dict(record))
        save(AUDIT_FILE, doc)


def _save_approvals(doc):
    with _APPROVAL_LOCK:
        save(APPROVAL_FILE, doc)


def _summarize(value, depth=0):
    """入参摘要：去敏 + 截断；审计不保存可回放 raw payload。"""
    if depth >= 3:
        return "…"
    if isinstance(value, dict):
        out = {}
        for key, val in list(value.items())[:20]:
            if str(key).lower() in _SECRET_KEYS:
                out[str(key)] = "[redacted]"
            else:
                out[str(key)] = _summarize(val, depth + 1)
        return out
    if isinstance(value, list):
        return [_summarize(v, depth + 1) for v in value[:8]]
    if isinstance(value, str):
        return value[:240] + ("…" if len(value) > 240 else "")
    return value


def _result_summary(result):
    if isinstance(result, dict):
        keys = ("id", "name", "title", "episode_id", "project_id", "shot_id", "total",
                "count", "status", "verdict", "mode")
        out = {k: _summarize(result.get(k)) for k in keys if k in result}
        if out:
            return out
        return {"keys": list(result.keys())[:10]}
    if isinstance(result, list):
        return {"count": len(result)}
    return _summarize(result)


def _audit(tool, permission, status, *, actor="agent", run_id="", project_id="",
           episode_id="", args=None, args_digest="", approval_id="", http_status=None,
           duration_ms=None, error="", result=None, idempotency_hash=""):
    record = {
        "id": _new_id("AUD-"),
        "at": _now_ms(),
        "tool": tool,
        "permission": permission,
        "status": status,
        "actor": actor,
        "run_id": str(run_id or "")[:128],
        "project_id": str(project_id or "")[:64],
        "episode_id": str(episode_id or "")[:64],
        "args_digest": args_digest,
        "args_summary": _summarize(args or {}),
        "approval_id": approval_id,
        "idempotency_hash": idempotency_hash,
        "http_status": http_status,
        "duration_ms": duration_ms,
        "error": str(error or "")[:500],
        "result_summary": _result_summary(result) if result is not None else None,
    }
    _append_audit(record)
    return record["id"]


def audit_tail(limit=100):
    limit = max(1, min(int(limit or 100), 500))
    with _AUDIT_LOCK:
        records = list(_load_audit().get("records", []))
    return list(reversed(records[-limit:]))


def normalize_mode(value):
    mode = str(value or "").strip().lower()
    return mode if mode in _MODES else ""


def get_project_mode(project_id):
    project_id = str(project_id or "").strip()[:64]
    if not project_id:
        return "production"
    with _MODE_LOCK:
        items = _load_modes().get("items", {})
        row = items.get(project_id) if isinstance(items, dict) else None
    if isinstance(row, dict):
        return normalize_mode(row.get("mode")) or "production"
    return "production"


def set_project_mode(project_id, mode):
    project_id = str(project_id or "").strip()[:64]
    mode = normalize_mode(mode)
    if not project_id:
        raise ToolError("project_id 不能为空", 400, 4001)
    if not _ID_RE.match(project_id):
        raise ToolError("project_id 非法", 400, 4001)
    if not mode:
        raise ToolError("mode 只能是 ideation / production", 400, 4001)
    with _MODE_LOCK:
        doc = _load_modes()
        items = doc.get("items") if isinstance(doc.get("items"), dict) else {}
        items[project_id] = {"mode": mode, "updated_at": _now_ms()}
        doc["items"] = items
        save(MODE_FILE, doc)
    return {"project_id": project_id, "mode": mode}


def list_approvals(status="", project_id="", limit=100):
    """给房间内联审批卡用；只返回摘要，不返回任何 token / 参数原文。"""
    status = str(status or "").strip()
    project_id = str(project_id or "").strip()
    limit = max(1, min(int(limit or 100), 200))
    with _APPROVAL_LOCK:
        items = [x for x in _load_approvals().get("items", []) if isinstance(x, dict)]
    if status:
        items = [x for x in items if x.get("status") == status]
    if status == "pending":
        now_ms = int(time.time() * 1000)
        items = [x for x in items if int(x.get("expires_at") or 0) > now_ms]
    if project_id:
        items = [x for x in items if str(x.get("project_id") or "") == project_id]
    items.sort(key=lambda x: int(x.get("created_at") or 0), reverse=True)
    return [_approval_summary(x) for x in items[:limit]]


def _validate(tool, args):
    schema = tool["schema"]
    if not isinstance(args, dict):
        raise ToolError("args 必须是对象", 400, 4001)
    props = schema.get("properties", {})
    extra = [k for k in args.keys() if k not in props]
    if extra and not schema.get("additionalProperties"):
        raise ToolError("未知参数：%s" % " / ".join(sorted(extra)[:8]), 400, 4001)
    for key in schema.get("required", []):
        if key not in args or args[key] in (None, ""):
            raise ToolError("缺少参数：%s" % key, 400, 4001)
    for key, value in args.items():
        spec = props.get(key) or {}
        typ = spec.get("type")
        if typ == "string" and not isinstance(value, str):
            raise ToolError("参数 %s 必须是字符串" % key, 400, 4001)
        if typ == "number" and (isinstance(value, bool) or not isinstance(value, (int, float))):
            raise ToolError("参数 %s 必须是数字" % key, 400, 4001)
        if typ == "array" and not isinstance(value, list):
            raise ToolError("参数 %s 必须是数组" % key, 400, 4001)
        if typ == "object" and not isinstance(value, dict):
            raise ToolError("参数 %s 必须是对象" % key, 400, 4001)
        if typ == "string" and spec.get("minLength") and len(value) < int(spec["minLength"]):
            raise ToolError("参数 %s 太短" % key, 400, 4001)
        if typ == "string" and spec.get("maxLength") and len(value) > int(spec["maxLength"]):
            raise ToolError("参数 %s 太长" % key, 400, 4001)
        if spec.get("enum") and value not in spec["enum"]:
            raise ToolError("参数 %s 只能是 %s" % (key, " / ".join(map(str, spec["enum"]))), 400, 4001)
        if typ == "number" and spec.get("minimum") is not None and value < spec["minimum"]:
            raise ToolError("参数 %s 越界" % key, 400, 4001)
        if typ == "number" and spec.get("maximum") is not None and value > spec["maximum"]:
            raise ToolError("参数 %s 越界" % key, 400, 4001)


def _path_for(tool, args):
    path = tool["path"]
    for key in tool.get("path_params", []):
        value = str(args.get(key) or "")
        if not _ID_RE.match(value):
            raise ToolError("路径参数 %s 非法" % key, 400, 4001)
        path = path.replace("{%s}" % key, urllib.parse.quote(value, safe=""))
    return path


def _query_for(tool, args):
    keys = tool.get("query_params", [])
    query = {k: str(args[k]) for k in keys if k in args and args[k] not in (None, "")}
    return urllib.parse.urlencode(query)


def _internal_token():
    """网关回环调用领域路由时证明自己。"""
    from ..auth.service import internal_token
    return internal_token()


def _http_call(tool, args):
    path = _path_for(tool, args)
    query = _query_for(tool, args)
    url = LOOPBACK_BASE + path + (("?" + query) if query else "")
    path_keys = set(tool.get("path_params", []))
    query_keys = set(tool.get("query_params", []))
    payload = {k: v for k, v in args.items() if k not in path_keys and k not in query_keys}
    data = None
    headers = {"Accept": "application/json"}
    token = _internal_token()
    if token:
        headers["X-Atelier-Internal"] = token
    if tool["method"] == "GET":
        if payload:
            raise ToolError("GET 工具不接受请求体参数：%s" % " / ".join(sorted(payload)), 400, 4001)
    else:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=tool["method"])
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT_S) as resp:
            status = resp.status
            raw = resp.read()
    except urllib.error.HTTPError as exc:
        status = exc.code
        raw = exc.read()
    except Exception as exc:
        raise ToolError("领域路由调用失败：%s" % exc, 502, 5020)
    duration_ms = int((time.perf_counter() - started) * 1000)
    try:
        body = json.loads(raw.decode("utf-8"))
    except Exception:
        raise ToolError("领域路由返回非 JSON（HTTP %s）" % status, 502, 5021,
                        {"http_status": status, "duration_ms": duration_ms})
    if status >= 400 or not isinstance(body, dict) or body.get("code") != 0:
        msg = (body or {}).get("msg") if isinstance(body, dict) else ""
        raise ToolError(msg or ("领域路由 HTTP %s" % status), status if status >= 400 else 502,
                        int((body or {}).get("code") or 5020) if isinstance(body, dict) else 5020,
                        {"http_status": status, "duration_ms": duration_ms})
    return body.get("data"), status, duration_ms


def _run_read(tool, args, actor="agent", run_id="", project_id="", episode_id="", idem_hash=""):
    started = time.perf_counter()
    try:
        result, http_status, invoke_ms = _http_call(tool, args)
    except ToolError as exc:
        audit_id = _audit(
            tool["name"], tool["permission"], "failed", actor=actor, run_id=run_id,
            project_id=project_id, episode_id=episode_id, args=args,
            args_digest=_digest(args), http_status=exc.data.get("http_status"),
            duration_ms=int((time.perf_counter() - started) * 1000),
            error=exc.msg, idempotency_hash=idem_hash,
        )
        exc.data.setdefault("audit_id", audit_id)
        raise
    audit_id = _audit(
        tool["name"], tool["permission"], "executed", actor=actor, run_id=run_id,
        project_id=project_id, episode_id=episode_id, args=args,
        args_digest=_digest(args), http_status=http_status,
        duration_ms=int((time.perf_counter() - started) * 1000), result=result,
        idempotency_hash=idem_hash,
    )
    return {
        "status": "executed",
        "tool": tool["name"],
        "permission": tool["permission"],
        "result": result,
        "http_status": http_status,
        "duration_ms": invoke_ms,
        "audit_id": audit_id,
    }


def _find_approval_by_idempotency(idem_hash, tool_name):
    with _APPROVAL_LOCK:
        items = list(_load_approvals().get("items", []))
    matches = [x for x in items
               if isinstance(x, dict) and x.get("idempotency_hash") == idem_hash
               and x.get("tool") == tool_name]
    return matches[-1] if matches else None


def _find_approval_by_id(approval_id):
    with _APPROVAL_LOCK:
        for x in _load_approvals().get("items", []):
            if isinstance(x, dict) and x.get("approval_id") == approval_id:
                return x
    return None


def _find_approval_by_token(token):
    token_hash = _hash(token)
    with _APPROVAL_LOCK:
        for x in _load_approvals().get("items", []):
            if isinstance(x, dict) and secrets.compare_digest(str(x.get("token_hash") or ""), token_hash):
                return x
    return None


def _find_approval_by_ref(ref):
    """UI 用 approval_id 作 handle；dsh / 脚本仍可用一次性 token。"""
    value = str(ref or "")
    if value.startswith("APR-"):
        return _find_approval_by_id(value)
    return _find_approval_by_token(value)


def _update_approval(approval_id, **fields):
    with _APPROVAL_LOCK:
        doc = _load_approvals()
        for x in doc.get("items", []):
            if isinstance(x, dict) and x.get("approval_id") == approval_id:
                x.update(fields)
                save(APPROVAL_FILE, doc)
                return x
    raise ToolError("审批记录丢失", 500, 5000)


def _approval_summary(record):
    return {
        "approval_id": record.get("approval_id"),
        "tool": record.get("tool"),
        "permission": record.get("permission"),
        "destructive": bool((TOOLS.get(record.get("tool")) or {}).get("destructive", False)),
        "status": record.get("status"),
        "created_at": record.get("created_at"),
        "expires_at": record.get("expires_at"),
        "args_digest": record.get("args_digest"),
        "args_summary": record.get("args_summary") or _summarize(record.get("args") or {}),
        "run_id": record.get("run_id"),
        "project_id": record.get("project_id"),
        "episode_id": record.get("episode_id"),
    }


def _create_approval(tool, args, *, idem_hash, actor, run_id, project_id, episode_id):
    now = _now_ms()
    token = secrets.token_urlsafe(32)
    record = {
        "approval_id": _new_id("APR-"),
        "token_hash": _hash(token),
        "tool": tool["name"],
        "permission": tool["permission"],
        "args": args,
        "args_digest": _digest(args),
        "args_summary": _summarize(args),
        "idempotency_hash": idem_hash,
        "run_id": str(run_id or "")[:128],
        "project_id": str(project_id or "")[:64],
        "episode_id": str(episode_id or "")[:64],
        "actor": actor,
        "status": "pending",
        "created_at": now,
        "expires_at": now + APPROVAL_TTL_S * 1000,
    }
    with _APPROVAL_LOCK:
        doc = _load_approvals()
        doc.setdefault("items", []).append(record)
        save(APPROVAL_FILE, doc)
    return token, record


def _infer_context(args, project_id="", episode_id=""):
    """Agent 只传 tool args 时，从 args / 项目归属补全审批卡过滤所需的上下文。"""
    project_id = str(project_id or args.get("project_id") or "")[:64]
    episode_id = str(episode_id or args.get("episode_id") or "")[:64]
    if episode_id and not project_id:
        try:
            projects = (load("projects_db.json", {"items": []}) or {}).get("items", [])
            for p in projects:
                if episode_id in (p.get("episode_ids") or []):
                    project_id = str(p.get("id") or "")[:64]
                    break
        except Exception:
            pass
    return project_id, episode_id


def call_tool(body):
    """处理一次工具调用；返回 (http_status, envelope)。"""
    if not isinstance(body, dict):
        raise ToolError("body 必须是对象", 400, 4001)
    allowed_top = {"tool", "args", "idempotency_key", "run_id", "project_id", "episode_id", "mode"}
    extra_top = [k for k in body.keys() if k not in allowed_top]
    if extra_top:
        raise ToolError("未知字段：%s" % " / ".join(sorted(extra_top)[:8]), 400, 4001)
    name = str(body.get("tool") or "").strip()
    args = body.get("args") if isinstance(body.get("args"), dict) else {}
    run_id = str(body.get("run_id") or "")[:128]
    project_id = str(body.get("project_id") or "")[:64]
    episode_id = str(body.get("episode_id") or "")[:64]
    project_id, episode_id = _infer_context(args, project_id, episode_id)
    mode = normalize_mode(body.get("mode")) or get_project_mode(project_id)
    idem_key = str(body.get("idempotency_key") or "").strip()
    idem_hash = _hash(idem_key) if idem_key else ""

    tool = TOOLS.get(name)
    if not tool:
        _audit(name or "(empty)", "unknown", "denied_unknown", run_id=run_id,
               project_id=project_id, episode_id=episode_id, args=args,
               args_digest=_digest(args), idempotency_hash=idem_hash,
               error="工具未注册")
        raise ToolError("工具未注册", 403, 4030, {"tool": name})
    if not tool.get("enabled", True):
        _audit(name, tool["permission"], "denied_disabled", run_id=run_id,
               project_id=project_id, episode_id=episode_id, args=args,
               args_digest=_digest(args), idempotency_hash=idem_hash,
               error="工具未启用")
        raise ToolError("工具未启用：%s" % name, 501, 5010, {"tool": name})

    _validate(tool, args)
    permission = tool["permission"]

    if mode == "ideation" and permission in ("write", "external"):
        _audit(name, permission, "denied_mode", run_id=run_id,
               project_id=project_id, episode_id=episode_id, args=args,
               args_digest=_digest(args), idempotency_hash=idem_hash,
               error="企划模式只允许只读 / 草稿工具")
        raise ToolError("企划模式只读：写工具请切到制作模式", 403, 4032,
                        {"mode": mode, "tool": name})

    if permission in ("read", "draft"):
        return 200, ok(_run_read(tool, args, run_id=run_id, project_id=project_id,
                                 episode_id=episode_id))

    if permission not in ("write", "external"):
        raise ToolError("工具权限未知", 403, 4030)

    if not idem_key or len(idem_key) < 6 or len(idem_key) > 160:
        _audit(name, permission, "denied_missing_idempotency", run_id=run_id,
               project_id=project_id, episode_id=episode_id, args=args,
               args_digest=_digest(args), error="写工具必须带 idempotency_key")
        raise ToolError("写工具必须带 6-160 字符的 idempotency_key", 400, 4001)

    existing = _find_approval_by_idempotency(idem_hash, name)
    if existing:
        if existing.get("args_digest") != _digest(args):
            raise ToolError("同一幂等键对应了不同参数，拒绝复用", 409, 4090,
                            {"approval_id": existing.get("approval_id")})
        status = existing.get("status")
        if status == "done":
            audit_id = _audit(name, permission, "replayed", run_id=run_id,
                              project_id=project_id, episode_id=episode_id, args=args,
                              args_digest=existing.get("args_digest"),
                              approval_id=existing.get("approval_id"),
                              idempotency_hash=idem_hash, result=existing.get("result"))
            return 200, ok({
                "status": "replayed", "tool": name, "permission": permission,
                "result": existing.get("result"), "approval_id": existing.get("approval_id"),
                "replayed": True, "audit_id": audit_id,
            })
        if status == "pending":
            raise ToolError("相同幂等键已有待确认操作，请使用原审批 token",
                            409, 4091, _approval_summary(existing))
        raise ToolError("相同幂等键的上一次操作已终止（%s），请换新键" % status,
                        409, 4092, _approval_summary(existing))

    token, record = _create_approval(
        tool, args, idem_hash=idem_hash, actor="agent", run_id=run_id,
        project_id=project_id, episode_id=episode_id,
    )
    audit_id = _audit(name, permission, "approval_pending", run_id=run_id,
                      project_id=project_id, episode_id=episode_id, args=args,
                      args_digest=record["args_digest"],
                      approval_id=record["approval_id"],
                      idempotency_hash=idem_hash, error="")
    return 202, ok({
        "status": "approval_required",
        "tool": name,
        "permission": permission,
        "approval_id": record["approval_id"],
        "approval_token": token,
        "expires_at": record["expires_at"],
        "args_digest": record["args_digest"],
        "args_summary": record["args_summary"],
        "audit_id": audit_id,
    })


def get_approval(token):
    record = _find_approval_by_ref(token)
    if not record:
        raise ToolError("审批记录不存在", 404, 4040)
    return _approval_summary(record)


def decide_approval(token, decision):
    """审批 / 拒绝串行化：同一 token 只允许一个执行者，避免双击造成两次写入。"""
    with _DECISION_LOCK:
        return _decide_approval(token, decision)


def _decide_approval(token, decision):
    decision = str(decision or "").strip().lower()
    if decision not in ("approve", "reject"):
        raise ToolError("decision 只能是 approve / reject", 400, 4001)
    record = _find_approval_by_ref(token)
    if not record:
        raise ToolError("审批记录不存在", 404, 4040)
    aid = record.get("approval_id")
    status = record.get("status")
    if status == "done":
        if decision == "approve":
            _audit(record.get("tool"), record.get("permission"), "approval_replay",
                   actor="user", run_id=record.get("run_id"),
                   project_id=record.get("project_id"), episode_id=record.get("episode_id"),
                   args=record.get("args"), args_digest=record.get("args_digest"),
                   approval_id=aid, idempotency_hash=record.get("idempotency_hash"),
                   result=record.get("result"))
            return 200, ok({
                "status": "done", "tool": record.get("tool"),
                "result": record.get("result"), "approval_id": aid, "replayed": True,
            })
        raise ToolError("该审批已执行，不能再拒绝", 409, 4093)
    if status == "rejected":
        if decision == "reject":
            return 200, ok({"status": "rejected", "tool": record.get("tool"),
                            "approval_id": aid, "replayed": True})
        raise ToolError("该审批已拒绝，不能执行", 409, 4093)
    if status == "executing":
        raise ToolError("该审批正在执行或状态未知，不能重复执行", 409, 4094)
    if status == "expired":
        raise ToolError("审批已过期", 409, 4095)
    if status == "failed":
        raise ToolError("该审批上次执行失败，不能复用", 409, 4096)
    if int(record.get("expires_at") or 0) < _now_ms():
        _update_approval(aid, status="expired", expired_at=_now_ms())
        _audit(record.get("tool"), record.get("permission"), "approval_expired",
               actor="user", run_id=record.get("run_id"), project_id=record.get("project_id"),
               episode_id=record.get("episode_id"), args=record.get("args"),
               args_digest=record.get("args_digest"), approval_id=aid,
               idempotency_hash=record.get("idempotency_hash"), error="审批过期")
        raise ToolError("审批已过期，请重新发起", 409, 4095)

    if decision == "reject":
        _update_approval(aid, status="rejected", rejected_at=_now_ms(), decided_by="local-user")
        _audit(record.get("tool"), record.get("permission"), "approval_rejected",
               actor="user", run_id=record.get("run_id"), project_id=record.get("project_id"),
               episode_id=record.get("episode_id"), args=record.get("args"),
               args_digest=record.get("args_digest"), approval_id=aid,
               idempotency_hash=record.get("idempotency_hash"), error="用户取消")
        return 200, ok({"status": "rejected", "tool": record.get("tool"), "approval_id": aid})

    # 审批与参数摘要必须在执行前再次核对；记录从磁盘重载，防止内存旧值绕过。
    current = _find_approval_by_id(aid)
    if not current or current.get("status") != "pending":
        raise ToolError("审批状态已变化", 409, 4094)
    if current.get("args_digest") != _digest(current.get("args") or {}):
        _update_approval(aid, status="failed", failed_at=_now_ms(),
                         error="参数摘要不一致")
        raise ToolError("审批参数摘要不一致，拒绝执行", 409, 4097)
    tool = TOOLS.get(current.get("tool"))
    if not tool or tool["permission"] not in ("write", "external"):
        _update_approval(aid, status="failed", failed_at=_now_ms(),
                         error="工具已下线或权限变化")
        raise ToolError("工具已下线或权限变化", 403, 4030)
    if int(current.get("expires_at") or 0) < _now_ms():
        _update_approval(aid, status="expired", expired_at=_now_ms())
        raise ToolError("审批已过期，请重新发起", 409, 4095)

    _update_approval(aid, status="executing", executing_at=_now_ms())
    started = time.perf_counter()
    try:
        result, http_status, invoke_ms = _http_call(tool, current.get("args") or {})
    except ToolError as exc:
        _update_approval(aid, status="failed", failed_at=_now_ms(), error=exc.msg)
        _audit(tool["name"], tool["permission"], "failed", actor="user",
               run_id=current.get("run_id"), project_id=current.get("project_id"),
               episode_id=current.get("episode_id"), args=current.get("args"),
               args_digest=current.get("args_digest"), approval_id=aid,
               idempotency_hash=current.get("idempotency_hash"),
               duration_ms=int((time.perf_counter() - started) * 1000),
               error=exc.msg, http_status=exc.data.get("http_status"))
        raise
    _update_approval(aid, status="done", done_at=_now_ms(), result=result,
                     http_status=http_status)
    audit_id = _audit(tool["name"], tool["permission"], "executed", actor="user",
                      run_id=current.get("run_id"), project_id=current.get("project_id"),
                      episode_id=current.get("episode_id"), args=current.get("args"),
                      args_digest=current.get("args_digest"), approval_id=aid,
                      idempotency_hash=current.get("idempotency_hash"),
                      duration_ms=invoke_ms, result=result, http_status=http_status)
    return 200, ok({
        "status": "done", "tool": tool["name"], "permission": tool["permission"],
        "result": result, "approval_id": aid, "audit_id": audit_id,
    })
