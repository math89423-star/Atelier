# backend/app/services/lport_canvas.py
"""Atelier → L-Port 画布生成客户端。

画布是 Atelier 的产品层；生成只走 L-Port 的轻量执行接口（/api/generate/*），
不直连 ComfyUI，也不占 A2A 任务单。模板参数按 semantic_role 映射，避免写死参数名。
"""
from __future__ import annotations

import json
import os
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = os.getenv("LPORT_API_BASE", "http://host.docker.internal:8080").rstrip("/")
TOKEN = str(os.getenv("A2A_SERVICE_TOKEN", "") or "").strip()
TIMEOUT = max(5, int(os.getenv("LPORT_CANVAS_TIMEOUT_S", "30")))
TEMPLATE_ID = str(
    os.getenv("LPORT_CANVAS_TEMPLATE_ID", "8c98d2ca-2760-4db8-a8a5-0ec8a45f700e")
).strip()

_LOCK = threading.Lock()
_CACHE = {"at": 0.0, "id": "", "name": "", "roles": {}}

_FALLBACK = {
    "positive_prompt_slot": "text_2",
    "negative_prompt_slot": "text_3",
    "width_slot": "width_4",
    "height_slot": "height_4",
    "seed_slot": "seed_5",
    "steps_slot": "steps_5",
    "cfg_slot": "cfg_5",
}


class LPortCanvasError(Exception):
    pass


def _request(method, path, body=None, timeout=None, raw=False):
    data = None
    headers = {"Accept": "application/json"}
    if TOKEN:
        headers["X-A2A-Token"] = TOKEN
    if body is not None:
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout or TIMEOUT) as resp:
            payload = resp.read()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "ignore")[:300]
        raise LPortCanvasError("L-Port HTTP %s：%s" % (exc.code, detail))
    except Exception as exc:
        raise LPortCanvasError("无法连接 L-Port：%s" % exc)
    if raw:
        return payload
    try:
        parsed = json.loads(payload.decode("utf-8"))
    except Exception:
        raise LPortCanvasError("L-Port 返回非 JSON")
    if isinstance(parsed, dict) and parsed.get("message") == "error":
        raise LPortCanvasError(str(parsed.get("error") or "L-Port 返回错误")[:300])
    return parsed


def _normalize(payload):
    if isinstance(payload, dict) and "data" in payload:
        return payload.get("data")
    return payload


def template_info():
    """读模板的 semantic_role → 参数名映射；10 分钟缓存，失败回退到内置映射。"""
    now = time.time()
    with _LOCK:
        if _CACHE["roles"] and now - _CACHE["at"] < 600:
            return dict(_CACHE)
        tid = TEMPLATE_ID
        info = {"id": tid, "name": "", "roles": dict(_FALLBACK)}
        try:
            tpl = _normalize(_request("GET", "/api/templates/%s" % urllib.parse.quote(tid)))
            if isinstance(tpl, dict):
                info["name"] = str(tpl.get("name") or "")
                schemas = tpl.get("param_schemas") or []
                default = next(
                    (s for s in schemas if s.get("is_default")),
                    schemas[0] if schemas else {},
                )
                fields = (default or {}).get("fields") or []
                roles = {}
                for f in fields:
                    role = str(f.get("semantic_role") or "").strip()
                    name = str(f.get("name") or "").strip()
                    if role and name:
                        roles[role] = name
                if roles:
                    info["roles"] = roles
        except Exception:
            pass
        _CACHE.update({"at": now, **info})
        return info


def submit(prompt, negative="", width=1024, height=1024, steps=28, cfg=6, seed=-1):
    info = template_info()
    roles = info["roles"]
    params = {}

    def put(role, value):
        key = roles.get(role)
        if key and value is not None and value != "":
            params[key] = value

    put("positive_prompt_slot", str(prompt or "").strip())
    put("negative_prompt_slot", str(negative or "").strip())
    put("width_slot", int(width))
    put("height_slot", int(height))
    put("steps_slot", int(steps))
    put("cfg_slot", float(cfg))
    put("seed_slot", int(seed))
    if not params:
        raise LPortCanvasError("模板没有可用参数槽")
    payload = {
        "template_id": info["id"],
        "params": params,
        "priority": 5,
        "display_name": "Atelier 画布",
    }
    data = _normalize(_request("POST", "/api/generate/submit", payload, timeout=max(TIMEOUT, 60)))
    if not isinstance(data, dict):
        raise LPortCanvasError("提交返回格式异常")
    tid = data.get("task_id") or data.get("id")
    if not tid:
        raise LPortCanvasError("提交未返回 task_id")
    return {"task_id": str(tid), "status": str(data.get("status") or "pending")}


def status(task_id):
    data = _normalize(
        _request("GET", "/api/generate/status/%s" % urllib.parse.quote(str(task_id)))
    )
    return data if isinstance(data, dict) else {}


def download(image_url):
    """下载成图；只接受 /api/generate/image/ 路径或同源绝对地址。"""
    raw = str(image_url or "").strip()
    if not raw:
        raise LPortCanvasError("成图地址为空")
    if raw.startswith("http://") or raw.startswith("https://"):
        parsed = urllib.parse.urlparse(raw)
        path = parsed.path + (("?" + parsed.query) if parsed.query else "")
    else:
        path = raw if raw.startswith("/") else "/" + raw
    if not path.startswith("/api/generate/image/"):
        raise LPortCanvasError("不支持的成图地址：%s" % path[:120])
    return _request("GET", path, raw=True, timeout=max(TIMEOUT, 120))


def health():
    try:
        _request("GET", "/api/health", timeout=3)
        return True
    except Exception:
        return False
