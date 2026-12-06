# backend/app/services/production_service.py
"""Atelier 侧任务单：写单、交出去、按 Task_ID 收状态。

关键边界：
- 任务单只有四字段（Task_ID / Task_Description / Task_Doc / Task_Sources），不含执行参数；
- 能不能执行、什么时候执行、要不要人确认，由 L-Port 判断；
- 状态与操作只认一个 Task_ID，两边共用，不维护第二套 id；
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

from . import lport_a2a
from .job_request import build_task
from ..auth.service import internal_token

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
DB_PATH = DATA_DIR / "production_jobs.db"
UPLOAD_DIR = DATA_DIR / "uploads"
_LOCK = threading.RLock()

STATUS_WAITING = "waiting"
STATUS_SUBMITTED = "submitted"
STATUS_QUEUED = "queued"
STATUS_RUNNING = "running"
STATUS_BLOCKED = "blocked"
STATUS_PAUSED = "paused"
STATUS_COMPLETED = "completed"
STATUS_FAILED = "failed"
STATUS_CANCELLED = "cancelled"

# 远端状态 -> 本地状态。对方用什么词都往这八个里收。
REMOTE_STATUS = {
    "waiting": STATUS_WAITING,
    "pending": STATUS_SUBMITTED,
    "submitted": STATUS_SUBMITTED,
    "accepted": STATUS_SUBMITTED,
    "queued": STATUS_QUEUED,
    "running": STATUS_RUNNING,
    "executing": STATUS_RUNNING,
    "blocked": STATUS_BLOCKED,
    "question": STATUS_BLOCKED,
    "paused": STATUS_PAUSED,
    "completed": STATUS_COMPLETED,
    "succeeded": STATUS_COMPLETED,
    "failed": STATUS_FAILED,
    "error": STATUS_FAILED,
    "cancelled": STATUS_CANCELLED,
    "canceled": STATUS_CANCELLED,
}
TERMINAL = {STATUS_COMPLETED, STATUS_FAILED, STATUS_CANCELLED}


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
                    quote_id TEXT NOT NULL DEFAULT '',
                    plan_id TEXT NOT NULL,
                    plan_revision TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'waiting',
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
                CREATE INDEX IF NOT EXISTS idx_atelier_plan
                    ON production_jobs(plan_id, created_at DESC);
                """
            )
            # quote_id 是报价体系遗留列：唯一索引会挡住第二张单，先拆掉。
            conn.execute("DROP INDEX IF EXISTS idx_atelier_quote")
            # 老库没有 task_json：任务单是新形态，补列不重建表。
            cols = {row[1] for row in conn.execute("PRAGMA table_info(production_jobs)")}
            if "task_json" not in cols:
                conn.execute(
                    "ALTER TABLE production_jobs ADD COLUMN task_json TEXT NOT NULL DEFAULT '{}'")
            # task_ref 是远端回执号，可以为空；Task_ID 就是 job_id，不另建映射。
            if "task_ref" not in cols:
                conn.execute(
                    "ALTER TABLE production_jobs ADD COLUMN task_ref TEXT NOT NULL DEFAULT ''")
            # log_json 是任务单的流转附记，从对方流水同步来的镜像。
            if "log_json" not in cols:
                conn.execute(
                    "ALTER TABLE production_jobs ADD COLUMN log_json TEXT NOT NULL DEFAULT '[]'")
            # custody 记这张单归谁管：atelier=还没交出去，L-Port 没有这条；
            # lport=已移交，状态只认 L-Port，本地绝不回写。
            if "custody" not in cols:
                conn.execute(
                    "ALTER TABLE production_jobs ADD COLUMN custody TEXT NOT NULL DEFAULT ''")
            if "handed_off_at" not in cols:
                conn.execute(
                    "ALTER TABLE production_jobs ADD COLUMN handed_off_at TEXT NOT NULL DEFAULT ''")
            # 历史行回填（幂等）：waiting 的归 atelier，其余视为已移交。
            conn.execute(
                "UPDATE production_jobs SET custody='atelier' WHERE custody='' AND status='waiting'")
            conn.execute(
                "UPDATE production_jobs SET custody='lport' WHERE custody=''")
            conn.execute(
                "UPDATE production_jobs SET handed_off_at=updated_at "
                "WHERE custody='lport' AND handed_off_at=''")
            # 本地取消的意图单从来没进过 L-Port，归 atelier，别标成失联。
            conn.execute(
                "UPDATE production_jobs SET custody='atelier' "
                "WHERE status='cancelled' AND error='用户取消'")
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_atelier_task_ref ON production_jobs(task_ref)")
            # 报价体系遗留状态：这两档已经不存在了，旧单统一作废，别混进状态里。
            conn.execute(
                "UPDATE production_jobs SET status='cancelled' "
                "WHERE status IN ('quoted','capacity_changed')")
            conn.commit()
        finally:
            conn.close()


def _row_to_job(row):
    if row is None:
        return None
    out = dict(row)
    for key in ("quote_json", "capacity_json", "brief_json", "result_json",
                "receipt_json", "task_json"):
        try:
            out[key.replace("_json", "")] = json.loads(out.get(key) or "{}")
        except Exception:
            out[key.replace("_json", "")] = {}
    # 流水是数组，不能按对象兜底。
    try:
        out["log"] = json.loads(out.get("log_json") or "[]")
    except Exception:
        out["log"] = []
    return out


def _create_job(*, job_id, plan_id, plan_revision, status, feasibility,
                quote, capacity, brief, task=None, task_ref=""):
    now = _now_iso()
    with _LOCK:
        conn = _connect()
        try:
            conn.execute(
                """INSERT INTO production_jobs
                   (job_id,quote_id,plan_id,plan_revision,status,feasibility,
                    quote_json,capacity_json,brief_json,task_json,task_ref,custody,created_at,updated_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (job_id, "", plan_id, str(plan_revision), status, feasibility,
                 json.dumps(quote, ensure_ascii=False),
                 json.dumps(capacity, ensure_ascii=False),
                 json.dumps(brief, ensure_ascii=False),
                 json.dumps(task or {}, ensure_ascii=False),
                 str(task_ref or ""), "atelier", now, now),
            )
            conn.commit()
            return get_job(job_id)
        finally:
            conn.close()


def _update_job(job_id, **fields):
    allowed = {"status", "feasibility", "task_ref", "quote_json", "capacity_json",
               "result_json", "receipt_json", "task_json", "log_json", "error",
               "custody", "handed_off_at"}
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
    where = ["j.status = ?", "j.created_at >= ?"]
    params = [STATUS_WAITING, cutoff]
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


def list_all(limit=500):
    """整本任务账；任务单栏只读这里，不再并列拉 L-Port 那份。"""
    try:
        limit = max(1, min(int(limit or 500), 1000))
    except Exception:
        limit = 500
    with _LOCK:
        conn = _connect()
        try:
            rows = conn.execute(
                "SELECT * FROM production_jobs ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [_row_to_job(r) for r in rows]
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


def _brief_from_plan(plan, body):
    body = body or {}
    intent = str(plan.get("intent_text") or "").strip()
    positive = str(body.get("positive_prompt") or plan.get("positive_prompt") or intent).strip()
    negative = str(body.get("negative_prompt") or plan.get("negative_prompt") or "").strip()
    aspect = str(body.get("aspect") or plan.get("aspect") or "3:4").strip()
    # 模板、LoRA、执行参数都不归 Atelier 管：只说画什么，不说怎么画。
    return {
        "intent_text": intent,
        "positive_prompt": positive,
        "negative_prompt": negative,
        "aspect": aspect,
        "ref_images": plan.get("ref_images") or [],
    }


def submit(plan, body=None):
    """生成任务单并投递。

    能不能执行、要不要人确认、什么时候跑，全由 L-Port 判断；Atelier 只做
    「写单 → 交出去 → 等状态」，不再报价、不算容量、不签发批文。
    """
    body = body or {}
    if not str(plan.get("intent_text") or "").strip():
        raise ProductionError("方案缺少 intent_text，先把任务内容写清楚", 400, 4002)
    brief = _brief_from_plan(plan, body)
    job_id = "JOB-%s" % uuid.uuid4().hex[:16]
    task = build_task(plan, body, job_id)
    payload = {
        "schema_version": "2.0",
        "task": task,
        "plan_id": plan.get("id"),
        "plan_revision": str(plan.get("updated_at") or ""),
        "origin": body.get("origin") if isinstance(body.get("origin"), dict) else {},
    }
    # 先落库：对方接不上也要能看到单子，状态停在「等待接单」。
    _create_job(
        job_id=job_id,
        plan_id=plan.get("id"),
        plan_revision=str(plan.get("updated_at") or ""),
        status=STATUS_WAITING,
        feasibility="",
        quote={},
        capacity={},
        brief=brief,
        task=task,
    )
    try:
        remote = lport_a2a.submit_task(payload)
    except lport_a2a.LPortA2AError as exc:
        _update_job(job_id, error="等待接单：%s" % exc.message)
        return project(get_job(job_id))
    except Exception as exc:  # 网络层异常也不能把任务单丢掉
        _update_job(job_id, error="等待接单：%s" % str(exc)[:200])
        return project(get_job(job_id))

    # 对方如果回了别的号，只当回执存着；Task_ID 永远是 job_id。
    remote_ref = str(remote.get("task_ref") or remote.get("task_id") or "")
    if remote_ref == job_id:
        remote_ref = ""
    if remote_ref:
        _update_job(job_id, task_ref=remote_ref)
    # 对方接了单：所有权移交 L-Port，此后本地一个字都不再写 status。
    _update_job(job_id, custody="lport", handed_off_at=_now_iso())
    # 状态与流水都以对方为准：可能直接进队列，也可能一上来就挂起提问。
    return _apply_remote(get_job(job_id), remote)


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


def status(task_id=None, plan_id=None):
    """按 Task_ID 拉状态；没给 Task_ID 就取该方案最新一张单。

    custody=atelier 的单还在本地手里，L-Port 那边没有，不需要也不能去问它。
    """
    row = get_job(task_id) if task_id else latest_for_plan(plan_id)
    if not row:
        raise ProductionError("找不到这张任务单", 404, 4040)
    if str(row.get("custody") or "") != "lport" or row["status"] in TERMINAL:
        return project(row)
    try:
        remote = lport_a2a.task_status(row["job_id"])
    except lport_a2a.LPortA2AError as exc:
        raise ProductionError("读取 L-Port 状态失败：%s" % exc.message, 502, exc.code, exc.data)
    return _apply_remote(row, remote)


# 对方的流水事件 -> 一句人话。没登记的事件直接用事件名，不丢。
EVENT_TEXT = {
    "job.received": "收到任务单",
    "job.queued": "已进队列",
    "job.running": "开始执行",
    "job.completed": "执行完成",
    "job.failed": "执行失败",
    "job.cancelled": "已取消",
    "job.paused": "已暂停",
    "job.resumed": "已继续",
    "job.requeued": "重新排队",
    "job.question": "在等回答",
    "job.reply": "已回答",
}


def _event_entry(item):
    """把对方一条事件压成流水里的一行。"""
    kind = str(item.get("event_type") or "").strip()
    payload = item.get("payload") if isinstance(item.get("payload"), dict) else {}
    text = str(payload.get("text") or payload.get("error") or EVENT_TEXT.get(kind) or kind)
    return {
        "at": str(item.get("created_at") or ""),
        "kind": kind,
        "text": text[:400],
    }


def _merge_log(row, remote):
    """流水以对方为准，本地只存镜像；对方没给就保留原地。"""
    events = remote.get("events") if isinstance(remote, dict) else None
    if not isinstance(events, list):
        return row.get("log") or []
    out = [_event_entry(item) for item in events if isinstance(item, dict)]
    return out[-50:]


def _apply_remote(row, remote):
    """把远端状态收进本地状态里，顺手把流水、成图与回执落地。"""
    remote_status = str(remote.get("status") or "").strip().lower()
    next_status = REMOTE_STATUS.get(remote_status) or row["status"]
    log = _merge_log(row, remote)
    if next_status == STATUS_COMPLETED:
        task = remote.get("task") or {}
        image_url = (task.get("image_url") or (remote.get("artifact") or {}).get("url") or "")
        artifact = (row.get("result") or {}).get("artifact")
        if not artifact and image_url:
            try:
                artifact = _download_result(image_url)
            except lport_a2a.LPortA2AError as exc:
                artifact = {"url": image_url, "download_error": exc.message}
        result = dict(row.get("result") or {})
        result.update({"artifact": artifact})
        updated = _update_job(row["job_id"], status=STATUS_COMPLETED,
                              result_json=result, log_json=log, error="")
        receipt = _write_receipt(updated, artifact, "done")
        updated = _update_job(row["job_id"], receipt_json=receipt)
        return project(updated, remote)
    updated = _update_job(row["job_id"], status=next_status, log_json=log,
                          error=str(remote.get("error") or ""))
    return project(updated, remote)


def _operate(task_id, action, label):
    row = get_job(task_id)
    if not row:
        raise ProductionError("找不到这张任务单", 404, 4040)
    if row["status"] in TERMINAL:
        raise ProductionError("这张单已经结束了，不能再%s" % label, 409, 4090)
    if str(row.get("custody") or "") == "atelier":
        # 还没交出去：只有取消有意义，而且只作废本地这一张，远端没有对象。
        if action == "cancel":
            return project(_update_job(task_id, status=STATUS_CANCELLED, error="用户取消"))
        raise ProductionError("这张单还没交出去，不能%s" % label, 409, 4091)
    try:
        remote = getattr(lport_a2a, "task_%s" % action)(row["job_id"])
    except lport_a2a.LPortA2AError as exc:
        raise ProductionError("%s失败：%s" % (label, exc.message), 502, exc.code, exc.data)
    if isinstance(remote, dict) and remote.get("status"):
        return _apply_remote(row, remote)
    # 远端没回状态就不猜：保持原状态，等下一次读模型。
    return project(row)


def reply(task_id, text):
    """回答 L-Port 的提问；只有 blocked 的单子在等回答。"""
    row = get_job(task_id)
    if not row:
        raise ProductionError("找不到这张任务单", 404, 4040)
    if row["status"] != STATUS_BLOCKED:
        raise ProductionError("这张单没有在等你回答", 409, 4090)
    text = str(text or "").strip()
    if not text:
        raise ProductionError("回答不能为空", 400, 4001)
    try:
        remote = lport_a2a.task_reply(row["job_id"], text)
    except lport_a2a.LPortA2AError as exc:
        raise ProductionError("回话失败：%s" % exc.message, 502, exc.code, exc.data)
    return _apply_remote(row, remote)


def cancel(task_id):
    return _operate(task_id, "cancel", "取消")


def pause(task_id):
    return _operate(task_id, "pause", "暂停")


def resume(task_id):
    return _operate(task_id, "resume", "继续")


def retry(task_id):
    """重试用同一个 Task_ID 重投，不换号；对方没接就继续停在等待接单。"""
    row = get_job(task_id)
    if not row:
        raise ProductionError("找不到这张任务单", 404, 4040)
    if row["status"] not in (STATUS_WAITING, STATUS_FAILED, STATUS_CANCELLED):
        return _operate(task_id, "retry", "重试")
    payload = {
        "schema_version": "2.0",
        "task": row.get("task") or {},
        "plan_id": row.get("plan_id"),
        "plan_revision": row.get("plan_revision") or "",
        "origin": {},
    }
    try:
        remote = lport_a2a.submit_task(payload)
    except lport_a2a.LPortA2AError as exc:
        if row["status"] == STATUS_WAITING:
            return project(_update_job(task_id, error="等待接单：%s" % exc.message))
        raise ProductionError("重试失败：%s" % exc.message, 502, exc.code, exc.data)
    remote_ref = str(remote.get("task_ref") or remote.get("task_id") or "")
    if remote_ref == task_id:
        remote_ref = ""
    return project(_update_job(task_id, status=STATUS_SUBMITTED, task_ref=remote_ref,
                               custody="lport", handed_off_at=_now_iso(), error=""))


def project(row, remote=None):
    if not row:
        return None
    out = {
        "task_id": row["job_id"],
        "task_ref": row.get("task_ref") or "",
        "plan_id": row["plan_id"],
        "plan_revision": row.get("plan_revision") or "",
        "status": row["status"],
        "custody": row.get("custody") or "",
        "handed_off_at": row.get("handed_off_at") or "",
        "task_order": row.get("task") or {},
        "artifact": (row.get("result") or {}).get("artifact"),
        "receipt": row.get("receipt") or {},
        "error": row.get("error") or "",
        "created_at": row.get("created_at"),
        "updated_at": row.get("updated_at"),
    }
    # 报价字段已废弃，空壳只为老前端不崩。
    out["quote"] = {}
    out["capacity"] = {}
    out["feasibility"] = row.get("feasibility") or ""
    out["brief"] = row.get("brief") or {}
    # 任务单的流转附记：对方流水在本地的镜像，任何状态都能看。
    out["log"] = row.get("log") or []
    # 详情面板直接读 task / events / progress；没有 remote 时给空壳，
    # 否则前端 detail.task.xxx 会抛 TypeError，整块详情渲染不出来。
    out["task"] = {}
    out["events"] = []
    out["progress"] = {}
    if remote:
        out["task"] = remote.get("task") or {}
        out["events"] = remote.get("events") or []
        out["progress"] = remote.get("progress") or {}
    return out


init_db()
