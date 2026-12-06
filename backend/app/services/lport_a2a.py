# backend/app/services/lport_a2a.py
"""Atelier → L-Port A2A 客户端。

只走 HTTP 控制面，不在 Atelier 里直连 ComfyUI。
服务 token 只证明“这是 Atelier 后端”，不构成用户授权；
用户授权由 production_service 在用户点击后签发 approval_token。
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import urllib.error
import urllib.parse
import urllib.request

BASE = os.getenv("LPORT_API_BASE", "http://host.docker.internal:8080").rstrip("/")
PUBLIC_BASE = os.getenv("LPORT_PUBLIC_BASE", BASE).rstrip("/")
SERVICE_TOKEN = os.getenv("A2A_SERVICE_TOKEN", "local-dev-service-token")
SHARED_SECRET = os.getenv("A2A_SHARED_SECRET", "atelier-lport-dev-secret")
TIMEOUT = max(5, int(os.getenv("A2A_HTTP_TIMEOUT_S", "90")))
EXECUTE_TIMEOUT = max(TIMEOUT, int(os.getenv("A2A_EXECUTE_TIMEOUT_S", "240")))

DEV_TOKEN = "local-dev-service-token"
DEV_SECRET = "atelier-lport-dev-secret"


def assert_secure_config():
    """启动时 fail-closed：生产密钥缺失/仍是本地默认值时拒绝起来。

    本地单机调试可显式设置 A2A_ALLOW_DEV_DEFAULTS=1；生产不设即默认拒绝。
    """
    allow = str(os.getenv("A2A_ALLOW_DEV_DEFAULTS", "")).strip().lower() in ("1", "true", "yes", "on")
    if allow:
        return
    if not SERVICE_TOKEN or not SHARED_SECRET or SERVICE_TOKEN == DEV_TOKEN or SHARED_SECRET == DEV_SECRET:
        raise RuntimeError(
            "A2A 密钥未收口：请设置 A2A_SERVICE_TOKEN / A2A_SHARED_SECRET；"
            "仅本地调试可设 A2A_ALLOW_DEV_DEFAULTS=1"
        )


class LPortA2AError(Exception):
    def __init__(self, message, http_status=502, code=5020, data=None):
        super().__init__(message)
        self.message = message
        self.http_status = http_status
        self.code = code
        self.data = data or {}


def _b64e(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _request(method, path, body=None, timeout=None):
    data = None
    headers = {"Accept": "application/json", "X-A2A-Token": SERVICE_TOKEN}
    if body is not None:
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout or TIMEOUT) as resp:
            raw = resp.read()
            parsed = json.loads(raw.decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        try:
            parsed = json.loads(raw.decode("utf-8"))
        except Exception:
            parsed = {}
        raise LPortA2AError(parsed.get("msg") or ("L-Port HTTP %s" % exc.code),
                            exc.code, int(parsed.get("code") or 5020), parsed.get("data"))
    except Exception as exc:
        raise LPortA2AError("无法连接 L-Port：%s" % exc, 502, 5020)
    if not isinstance(parsed, dict) or parsed.get("code") != 0:
        raise LPortA2AError((parsed or {}).get("msg") or "L-Port 返回错误",
                            502, int((parsed or {}).get("code") or 5020), (parsed or {}).get("data"))
    return parsed.get("data")


def submit_task(payload):
    """投递任务单：接不接、怎么执行、要不要人确认，都由 L-Port 判断。"""
    return _request("POST", "/api/a2a/tasks", payload, timeout=EXECUTE_TIMEOUT)


def _task_path(task_id, action=""):
    base = "/api/a2a/tasks/%s" % urllib.parse.quote(str(task_id), safe="")
    return "%s/%s" % (base, action) if action else base


def task_status(task_id):
    """按 Task_ID 取单张单子的状态。"""
    return _request("GET", _task_path(task_id))


def task_cancel(task_id):
    return _request("POST", _task_path(task_id, "cancel"), {}, timeout=EXECUTE_TIMEOUT)


def task_pause(task_id):
    return _request("POST", _task_path(task_id, "pause"), {})


def task_resume(task_id):
    return _request("POST", _task_path(task_id, "resume"), {})


def task_retry(task_id):
    return _request("POST", _task_path(task_id, "retry"), {}, timeout=EXECUTE_TIMEOUT)


def task_reply(task_id, text):
    """回答对方的提问；回答内容由对方判断怎么用。"""
    return _request("POST", _task_path(task_id, "reply"), {"text": text})


def list_active(limit=100):
    """一次拉回所有未完结的单，用来追平本地账本；不推送，自己来取。

    列表要秒回，所以这条给短超时——连不上就当没有，不拖住整个列表。
    """
    safe_limit = max(1, min(int(limit or 100), 200))
    return _request("GET", "/api/a2a/tasks?active=1&limit=%d" % safe_limit, timeout=2)


def orders(status="", origin="atelier", project_id="", q="", limit=100, offset=0, timeout=20):
    """拉 L-Port 统一任务单读模型；状态/排序/计数都在 L-Port 算好。

    列表要秒回：页面读它时给短超时，连不上就退回本地那一段，不拖住整个任务单栏。
    """
    params = {
        "origin": origin or "atelier",
        "limit": str(max(1, min(int(limit or 100), 100))),
        "offset": str(max(0, int(offset or 0))),
    }
    if status:
        params["status"] = status
    if project_id:
        params["project_id"] = project_id
    if q:
        params["q"] = q
    return _request("GET", "/api/a2a/orders?" + urllib.parse.urlencode(params), timeout=timeout)


def order(job_id):
    return _request("GET", "/api/a2a/orders/%s" % urllib.parse.quote(str(job_id), safe=""), timeout=20)


def health():
    return _request("GET", "/api/a2a/health", timeout=10)


def verify_callback(raw: bytes, signature: str) -> bool:
    """验证 L-Port 任务终态回调的 HMAC（服务级，不代表用户授权）。"""
    if not signature:
        return False
    expected = hmac.new(SHARED_SECRET.encode("utf-8"), raw, hashlib.sha256).hexdigest()
    return hmac.compare_digest(str(signature), expected)


def absolute_media_url(media_url: str) -> str:
    text = str(media_url or "").strip()
    if not text or text.startswith("http://") or text.startswith("https://"):
        return text
    return PUBLIC_BASE + ("" if text.startswith("/") else "/") + text


def download_artifact(media_url: str, max_bytes: int = 64 * 1024 * 1024):
    """把 L-Port 成图抓回 Atelier；返回 (bytes, content_type, ext)。"""
    if not media_url:
        raise LPortA2AError("成图 URL 为空", 502, 5021)
    url = absolute_media_url(media_url)
    req = urllib.request.Request(url, headers={"Accept": "image/*"})
    try:
        with urllib.request.urlopen(req, timeout=max(10, TIMEOUT)) as resp:
            content_type = (resp.headers.get("Content-Type") or "image/png").split(";")[0].strip()
            data = resp.read(max_bytes + 1)
    except Exception as exc:
        raise LPortA2AError("下载成图失败：%s" % exc, 502, 5022)
    if len(data) > max_bytes:
        raise LPortA2AError("成图超过大小上限", 502, 5023)
    if not data:
        raise LPortA2AError("成图为空", 502, 5024)
    ext = ".png"
    if content_type == "image/jpeg":
        ext = ".jpg"
    elif content_type == "image/webp":
        ext = ".webp"
    else:
        parsed = urllib.parse.urlparse(url)
        suffix = os.path.splitext(parsed.path)[1].lower()
        if suffix in (".png", ".jpg", ".jpeg", ".webp"):
            ext = ".jpg" if suffix == ".jpeg" else suffix
    return data, content_type, ext
