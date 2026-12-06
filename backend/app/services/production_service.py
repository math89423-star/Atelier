# backend/app/services/production_service.py
"""Atelier 侧生产工单：报价、用户确认、批文签发、状态回收与回执。

关键边界：
- Agent / 聊天只能走到 quote；approve 只由用户在 UI 点击后调用；
- approval_token 是一次性、短时、绑定 job/quote/plan/摘要/成本上限的 HMAC；
- 任务账本放 SQLite，不用进程内 dict，避免 Flask 多线程/多进程丢状态。
"""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import threading
import time
import urllib.request
import uuid
from pathlib import Path
from urllib.parse import quote as _urlquote

from . import lport_a2a
from ..auth.service import internal_token

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
DB_PATH = DATA_DIR / "production_jobs.db"
UPLOAD_DIR = DATA_DIR / "uploads"
_LOCK = threading.RLock()

STATUS_QUOTED = "quoted"
STATUS_SUBMITTED = "submitted"
STATUS_QUEUED = "queued"
STATUS_RUNNING = "running"
STATUS_COMPLETED = "completed"
STATUS_FAILED = "failed"
STATUS_CANCELLED = "cancelled"
STATUS_CAPACITY_CHANGED = "capacity_changed"


class ProductionError(Exception):
    def __init__(self, message, http_status=400, code=4001, data=None):
        super().__init__(message)
        self.message = message
        self.http_status = http_status
        self.code = code
        self.data = data or {}


def _now_iso():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _hash(value):
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _connect():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    return conn


def init_db():
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    with _LOCK:
        conn = _connect()
        try:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS production_jobs (
                    job_id TEXT PRIMARY KEY,
                    quote_id TEXT NOT NULL,
                    plan_id TEXT NOT NULL,
                    plan_revision TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'quoted',
                    feasibility TEXT NOT NULL DEFAULT 'ready',
                    quote_json TEXT NOT NULL DEFAULT '{}',
                    capacity_json TEXT NOT NULL DEFAULT '{}',
                    brief_json TEXT NOT NULL DEFAULT '{}',
                    result_json TEXT NOT NULL DEFAULT '{}',
                    receipt_json TEXT NOT NULL DEFAULT '{}',
                    error TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE UNIQUE INDEX IF NOT EXISTS idx_atelier_quote
                    ON production_jobs(quote_id);
                CREATE INDEX IF NOT EXISTS idx_atelier_plan
                    ON production_jobs(plan_id, created_at DESC);
                """
            )
            conn.commit()
        finally:
            conn.close()


def _row_to_job(row):
    if row is None:
        return None
    out = dict(row)
    for key in ("quote_json", "capacity_json", "brief_json", "result_json", "receipt_json"):
        try:
            out[key.replace("_json", "")] = json.loads(out.get(key) or "{}")
        except Exception:
            out[key.replace("_json", "")] = {}
    return out


def _create_job(*, job_id, quote_id, plan_id, plan_revision, status, feasibility,
                quote, capacity, brief):
    now = _now_iso()
    with _LOCK:
        conn = _connect()
        try:
            conn.execute(
                """INSERT INTO production_jobs
                   (job_id,quote_id,plan_id,plan_revision,status,feasibility,
                    quote_json,capacity_json,brief_json,created_at,updated_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                (job_id, quote_id, plan_id, str(plan_revision), status, feasibility,
                 json.dumps(quote, ensure_ascii=False),
                 json.dumps(capacity, ensure_ascii=False),
                 json.dumps(brief, ensure_ascii=False), now, now),
            )
            conn.commit()
            return get_job(job_id)
        finally:
            conn.close()


def _update_job(job_id, **fields):
    allowed = {"status", "feasibility", "quote_json", "capacity_json", "result_json",
               "receipt_json", "error"}
    clean = {}
    for key, value in fields.items():
        if key not in allowed:
            continue
        clean[key] = json.dumps(value, ensure_ascii=False) if key.endswith("_json") else value
    clean["updated_at"] = _now_iso()
    with _LOCK:
        conn = _connect()
        try:
            cur = conn.execute(
                "UPDATE production_jobs SET %s WHERE job_id=?" %
                ",".join("%s=?" % k for k in clean),
                list(clean.values()) + [job_id],
            )
            conn.commit()
            return get_job(job_id) if cur.rowcount else None
        finally:
            conn.close()


def get_job(job_id):
    with _LOCK:
        conn = _connect()
        try:
            return _row_to_job(conn.execute(
                "SELECT * FROM production_jobs WHERE job_id=?", (job_id,)
            ).fetchone())
        finally:
            conn.close()


def latest_for_plan(plan_id):
    with _LOCK:
        conn = _connect()
        try:
            return _row_to_job(conn.execute(
                "SELECT * FROM production_jobs WHERE plan_id=? ORDER BY created_at DESC LIMIT 1",
                (plan_id,),
            ).fetchone())
        finally:
            conn.close()


def latest_pending(plan_id="", max_age_hours=12):
    """最近一张待用户确认的工单（quoted / capacity_changed）。

    Agent 聊天页用它把“确认卡”贴在回复下方。两个收敛：
    - 传 plan_id 时只看这个方案，避免并行讨论别的方案时卡片串台；
    - 超过 max_age_hours 的旧报价不再自动弹卡，避免历史测试单反复出现。
    只取每个方案最新的一张单，防止把该方案早期的测试报价重新翻出来；
    报价本身不做时间过期，确认时仍由 L-Port 复核容量。
    """
    plan_id = str(plan_id or "").strip()
    try:
        max_age_hours = max(1, min(int(max_age_hours), 24 * 30))
    except (TypeError, ValueError):
        max_age_hours = 12
    cutoff = time.strftime("%Y-%m-%dT%H:%M:%SZ",
                           time.gmtime(time.time() - max_age_hours * 3600))
    where = ["j.status IN (?, ?)", "j.created_at >= ?"]
    params = [STATUS_QUOTED, STATUS_CAPACITY_CHANGED, cutoff]
    if plan_id:
        where.append("j.plan_id = ?")
        params.append(plan_id)
    sql = (
        "SELECT j.* FROM production_jobs j WHERE " + " AND ".join(where) +
        " AND j.created_at = ("
        "  SELECT MAX(p.created_at) FROM production_jobs p WHERE p.plan_id = j.plan_id"
        ") ORDER BY j.created_at DESC LIMIT 1"
    )
    with _LOCK:
        conn = _connect()
        try:
            row = conn.execute(sql, params).fetchone()
            return project(_row_to_job(row)) if row else None
        finally:
            conn.close()


def list_for_plan(plan_id, limit=10):
    """按 plan 列最近工单；只读缓存账本，不触发 L-Port 轮询。"""
    try:
        limit = max(1, min(int(limit), 50))
    except Exception:
        limit = 10
    with _LOCK:
        conn = _connect()
        try:
            rows = conn.execute(
                "SELECT * FROM production_jobs WHERE plan_id=? ORDER BY created_at DESC LIMIT ?",
                (plan_id, limit),
            ).fetchall()
            return [project(_row_to_job(r)) for r in rows]
        finally:
            conn.close()


def find_quote(plan_id, quote_id):
    with _LOCK:
        conn = _connect()
        try:
            return _row_to_job(conn.execute(
                "SELECT * FROM production_jobs WHERE plan_id=? AND quote_id=?",
                (plan_id, quote_id),
            ).fetchone())
        finally:
            conn.close()


ASSET_BASE = os.getenv("ATELIER_ASSET_BASE", "http://suli-anime-backend:5001").rstrip("/")
MAX_JOB_ASSETS = 8
_IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".gif")


def _asset_url(raw):
    """方案里的图片引用 → L-Port 可直连的素材地址。

    uploads 路径按文件名转服务地址；只放行图片扩展名，uploads 里混着
    .txt 和垃圾 blob，别让它们上任务单。已是 http(s) 的原样透传，
    由 L-Port 侧的白名单和魔数再挡一次。
    """
    value = str(raw or "").strip()
    if not value:
        return ""
    if value.startswith(("http://", "https://")):
        return value
    name = os.path.basename(value)
    if not name or name.startswith("."):
        return ""
    if os.path.splitext(name)[1].lower() not in _IMAGE_EXTS:
        return ""
    return "%s/api/v1/art/assets/%s" % (ASSET_BASE, _urlquote(name))


def _job_assets(plan, body):
    """任务单素材：上一轮成图当底图（可选）+ 方案参考图。

    底图会让 L-Port 走 img2img；参考图当前只能进提示词，agent 侧看到
    `assets.ref.prompt_only` 就知道没真生效。
    """
    body = body or {}
    assets = []
    artifact = (plan.get("production") or {}).get("artifact") or {}
    if body.get("use_last_artifact") and artifact.get("url"):
        url = _asset_url(artifact.get("url"))
        if url:
            assets.append({"role": "base", "url": url,
                           "name": os.path.basename(str(artifact.get("url")))})
    for item in plan.get("ref_images") or []:
        if isinstance(item, dict):
            url = _asset_url(item.get("url") or item.get("path"))
            name = str(item.get("name") or "")
            borrow = item.get("borrow") if isinstance(item.get("borrow"), list) else []
        else:
            url, name, borrow = _asset_url(item), "", []
        if not url:
            continue
        asset = {"role": "ref", "url": url}
        if name:
            asset["name"] = name
        if borrow:
            asset["borrow"] = borrow
        assets.append(asset)
    return assets[:MAX_JOB_ASSETS]


def _brief_from_plan(plan, body):
    body = body or {}
    intent = str(plan.get("intent_text") or "").strip()
    positive = str(body.get("positive_prompt") or plan.get("positive_prompt") or intent).strip()
    negative = str(body.get("negative_prompt") or plan.get("negative_prompt") or "").strip()
    aspect = str(body.get("aspect") or plan.get("aspect") or "3:4").strip()
    template_id = str(body.get("template_id") or plan.get("template_id")
                      or os.getenv("LPORT_DEFAULT_TEMPLATE_ID", "")).strip()
    params = body.get("params") if isinstance(body.get("params"), dict) else {}
    return {
        "intent_text": intent,
        "positive_prompt": positive,
        "negative_prompt": negative,
        "aspect": aspect,
        "template_id": template_id,
        "params": params,
        "ref_images": plan.get("ref_images") or [],
    }


def quote(plan, body=None):
    body = body or {}
    if not str(plan.get("intent_text") or "").strip():
        raise ProductionError("方案缺少 intent_text，先把画面意图写清楚", 400, 4002)
    brief = _brief_from_plan(plan, body)
    job_request = {
        "intent": {
            "text": brief["intent_text"],
            "positive": brief["positive_prompt"],
            "negative": brief["negative_prompt"],
            "aspect": brief["aspect"],
        },
        "assets": _job_assets(plan, body),
        "constraints": {},
    }
    if brief["template_id"]:
        job_request["template_id"] = brief["template_id"]
    if isinstance(body.get("constraints"), dict):
        job_request["constraints"] = body["constraints"]
    job_id = "JOB-%s" % uuid.uuid4().hex[:16]
    payload = {
        "schema_version": "1.1",
        "job_id": job_id,
        "plan_id": plan.get("id"),
        "plan_revision": str(plan.get("updated_at") or ""),
        "job_request": job_request,
        # 1.0 brief 双发：老版本 L-Port 仍能报价，升级顺序不用卡死。
        "brief": brief,
        "origin": body.get("origin") if isinstance(body.get("origin"), dict) else {},
        "execution_policy": body.get("execution_policy") or {
            "deadline_sec": 1800,
            "allow_wait_sec": 600,
            "max_cost": 0,
            "allow_cloud": False,
            "quality_floor": "draft",
        },
    }
    try:
        lport_job = lport_a2a.quote(payload)
    except lport_a2a.LPortA2AError as exc:
        raise ProductionError("L-Port 报价失败：%s" % exc.message, 502 if exc.http_status >= 500 else exc.http_status,
                              exc.code, exc.data)
    row = _create_job(
        job_id=lport_job["job_id"],
        quote_id=lport_job["quote_id"],
        plan_id=plan.get("id"),
        plan_revision=str(plan.get("updated_at") or ""),
        status=STATUS_QUOTED,
        feasibility=lport_job.get("feasibility") or "unknown",
        quote=lport_job.get("quote") or {},
        capacity=lport_job.get("capacity") or {},
        brief=brief,
    )
    return project(row, lport_job)


def _is_recoverable_capacity(capacity):
    """L-Port 能自愈的离线：ComfyUI 离线且建议动作是 prepare_model。"""
    reasons = {str(x) for x in (capacity.get("reasons") or [])}
    action = capacity.get("recommended_action") or {}
    return "COMFYUI_OFFLINE" in reasons and str(action.get("type") or "") == "prepare_model"


def _note_rejected(job_id, reason, message):
    """把 Atelier 本地拒绝写回 L-Port，保证两端任务单都显示 blocked。

    这只是状态备注，不改变 L-Port 工单状态；失败时不影响本地拒绝路径。
    """
    try:
        lport_a2a.append_event(job_id, "job.approval_rejected", {
            "reason": str(reason or "approval_rejected")[:80],
            "message": str(message or "")[:240],
            "source": "atelier",
        })
    except Exception:
        pass


def approve(plan, quote_id):
    row = find_quote(plan.get("id"), quote_id)
    if not row:
        raise ProductionError("报价不存在或不属于该方案", 404, 4040)
    if row["status"] in (STATUS_SUBMITTED, STATUS_QUEUED, STATUS_RUNNING, STATUS_COMPLETED):
        return project(row)
    if row["status"] in (STATUS_FAILED, STATUS_CANCELLED, STATUS_CAPACITY_CHANGED):
        raise ProductionError("该报价已终止（%s），请重新报价" % row["status"], 409, 4092)

    if str(plan.get("updated_at") or "") != str(row.get("plan_revision") or ""):
        _update_job(row["job_id"], status=STATUS_CAPACITY_CHANGED,
                    error="方案在报价后被修改，请重新报价")
        _note_rejected(row["job_id"], "plan_revision_changed", "方案在报价后被修改，请重新报价")
        raise ProductionError("方案在报价后被修改，请重新报价", 409, 4091)

    quote_data = row.get("quote") or {}
    capacity = row.get("capacity") or quote_data.get("capacity") or {}
    if capacity.get("state") == "unavailable" and not _is_recoverable_capacity(capacity):
        _note_rejected(row["job_id"], "capacity_unavailable", "当前容量不可用，不能执行")
        raise ProductionError("当前容量不可用，不能执行", 409, 4093,
                              {"capacity": capacity, "quote_id": quote_id})

    now = int(time.time())
    approval = {
        "schema_version": "1.0",
        "job_id": row["job_id"],
        "quote_id": row["quote_id"],
        "plan_id": row["plan_id"],
        "plan_revision": row["plan_revision"],
        "brief_hash": _hash(row.get("brief") or {}),
        "prompt_hash": quote_data.get("prompt_hash"),
        "engine": quote_data.get("engine"),
        "route": quote_data.get("route") or "local",
        "max_cost": float((quote_data.get("estimated_cost") or {}).get("amount") or 0),
        "prepare_model": _is_recoverable_capacity(capacity),
        "nonce": uuid.uuid4().hex,
        "issued_by": "atelier-user",
        "user_confirmed": True,
        "issued_at": now,
        "expires_at": now + 300,
    }
    token = lport_a2a.sign_approval(approval)
    payload = {
        "job_id": row["job_id"],
        "quote_id": row["quote_id"],
        "approval_token": token,
        "idempotency_key": "atelier:%s:%s" % (row["job_id"], approval["nonce"]),
        "approved_by": "local-user",
    }
    try:
        lport_job = lport_a2a.execute(payload)
    except lport_a2a.LPortA2AError as exc:
        if exc.http_status == 409 and str(exc.code) == "4093":
            _update_job(row["job_id"], status=STATUS_CAPACITY_CHANGED,
                        capacity_json=(exc.data or {}).get("capacity") or capacity,
                        error=exc.message)
            raise ProductionError("L-Port 容量已变化：%s" % exc.message, 409, 4093, exc.data)
        _update_job(row["job_id"], status=STATUS_FAILED,
                    error="L-Port 执行失败：%s" % exc.message)
        raise ProductionError("L-Port 执行失败：%s" % exc.message, 502 if exc.http_status >= 500 else exc.http_status,
                              exc.code, exc.data)
    updated = _update_job(
        row["job_id"], status=STATUS_SUBMITTED,
        quote_json=lport_job.get("quote") or quote_data,
        capacity_json=lport_job.get("capacity") or capacity,
        result_json={"task_id": lport_job.get("task_id") or ""},
        error="",
    )
    return project(updated, lport_job)


def _download_result(media_url):
    data, content_type, ext = lport_a2a.download_artifact(media_url)
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    name = "art_%s%s" % (uuid.uuid4().hex, ext)
    path = UPLOAD_DIR / name
    path.write_bytes(data)
    return {
        "url": "/api/images/%s" % name,
        "path": str(path),
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "content_type": content_type,
        "width": None,
        "height": None,
    }


def _write_receipt(row, artifact, status="done"):
    if row.get("receipt") and row["receipt"].get("id"):
        return row["receipt"]
    quote_data = row.get("quote") or {}
    payload = {
        "package_id": "A2A-%s" % row["job_id"],
        "plan_id": row["plan_id"],
        "job_id": row["job_id"],
        "quote_id": row["quote_id"],
        "task_id": (row.get("result") or {}).get("task_id") or "",
        "engine": quote_data.get("engine") or "comfyui",
        "provider": quote_data.get("route") or "local",
        "media_url": artifact.get("url") if artifact else "",
        "status": status,
        "sha256": artifact.get("sha256") if artifact else "",
        "cost_actual": {"amount": 0, "currency": "CNY", "gpu_minutes": 0},
        "deviations": [],
        "allow_unscoped": True,
        "log_tail": "",
    }
    base = os.getenv("AGENT_LOOPBACK_BASE", "http://127.0.0.1:5001").rstrip("/")
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    token = internal_token()
    if token:
        headers["X-Atelier-Internal"] = token
    req = urllib.request.Request(
        base + "/api/v1/receipts",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        return {"error": "回执登记失败：%s" % exc}
    if body.get("code") != 0:
        return {"error": body.get("msg") or "回执登记失败"}
    return body.get("data") or {}


def status(plan_or_job, job_id=None):
    row = get_job(job_id) if job_id else latest_for_plan(plan_or_job)
    if not row:
        raise ProductionError("该方案还没有生产工单", 404, 4040)
    if row["status"] in (STATUS_COMPLETED, STATUS_FAILED, STATUS_CANCELLED):
        return project(row)
    try:
        lport_job = lport_a2a.status(row["job_id"])
    except lport_a2a.LPortA2AError as exc:
        raise ProductionError("读取 L-Port 状态失败：%s" % exc.message, 502, exc.code, exc.data)

    next_status = lport_job.get("status") or row["status"]
    if next_status == "completed":
        task = lport_job.get("task") or {}
        image_url = task.get("image_url") or ""
        artifact = (row.get("result") or {}).get("artifact")
        if not artifact and image_url:
            try:
                artifact = _download_result(image_url)
            except lport_a2a.LPortA2AError as exc:
                artifact = {"url": image_url, "download_error": exc.message}
        result = dict(row.get("result") or {})
        result.update({"task_id": task.get("task_id") or row.get("task") or "",
                       "image_url": image_url, "artifact": artifact})
        updated = _update_job(row["job_id"], status=STATUS_COMPLETED,
                              result_json=result, error="")
        receipt = _write_receipt(updated, artifact, "done")
        updated = _update_job(row["job_id"], receipt_json=receipt)
        return project(updated, lport_job)
    if next_status in (STATUS_FAILED, STATUS_CANCELLED):
        _update_job(row["job_id"], status=next_status, error=lport_job.get("error") or "")
        return project(get_job(row["job_id"]), lport_job)
    if next_status in (STATUS_QUEUED, STATUS_RUNNING, STATUS_SUBMITTED):
        _update_job(row["job_id"], status=next_status,
                    result_json={"task_id": (lport_job.get("task") or {}).get("task_id") or ""})
    return project(get_job(row["job_id"]), lport_job)


def cancel(plan_id):
    row = latest_for_plan(plan_id)
    if not row:
        raise ProductionError("该方案还没有生产工单", 404, 4040)
    if row["status"] in (STATUS_COMPLETED, STATUS_CANCELLED):
        return project(row)
    try:
        lport_job = lport_a2a.cancel(row["job_id"])
    except lport_a2a.LPortA2AError as exc:
        raise ProductionError("取消失败：%s" % exc.message, 502, exc.code, exc.data)
    updated = _update_job(row["job_id"], status=STATUS_CANCELLED, error="用户取消")
    return project(updated, lport_job)


def project(row, lport_job=None):
    if not row:
        return None
    quote = dict(row.get("quote") or {})
    # 报价不再设过期；旧工单里已有的 expires_at 也不向 UI / Agent 暴露。
    quote.pop("expires_at", None)
    quote.pop("expires_at_epoch", None)
    out = {
        "job_id": row["job_id"],
        "quote_id": row["quote_id"],
        "plan_id": row["plan_id"],
        "status": row["status"],
        "feasibility": row["feasibility"],
        "task_id": (row.get("result") or {}).get("task_id") or "",
        "quote": quote,
        "capacity": row.get("capacity") or {},
        "brief": row.get("brief") or {},
        "artifact": (row.get("result") or {}).get("artifact"),
        "receipt": row.get("receipt") or {},
        "error": row.get("error") or "",
        "created_at": row.get("created_at"),
        "updated_at": row.get("updated_at"),
    }
    if lport_job:
        out["task"] = lport_job.get("task") or {}
        out["events"] = lport_job.get("events") or []
    return out


init_db()
