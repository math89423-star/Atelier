"""Atelier 侧任务单视图。

单一权威：每张单任一时刻只有一个写者。
  custody=atelier —— 还没交出去，Atelier 是唯一写者，L-Port 没有这条；
  custody=lport   —— 已移交，L-Port 是唯一写者，这里只读它的读模型合并，
                     本地那个 status 只是最后一次同步的快照，不再被当作真相。
"""
from __future__ import annotations

import threading
import time
from datetime import datetime, timedelta, timezone

ACTIVE = {"waiting", "submitted", "queued", "running", "blocked", "paused"}
SNAPSHOT_TTL_S = 1.5

_SNAPSHOT_LOCK = threading.Lock()
_SNAPSHOT = {"at": 0.0, "data": None}

# L-Port 读模型的词与本地同源，这里只做兜底收敛，防止旧词漏进来。
_REMOTE_STATUS = {
    "waiting": "waiting", "pending": "submitted", "submitted": "submitted",
    "accepted": "submitted", "queued": "queued", "running": "running",
    "executing": "running", "blocked": "blocked", "question": "blocked",
    "paused": "paused", "completed": "completed", "succeeded": "completed",
    "failed": "failed", "error": "failed", "cancelled": "cancelled",
    "canceled": "cancelled",
}


def _remote_orders(limit=100):
    """拉 L-Port 读模型；连不上抛异常，由调用方决定怎么降级。

    origin 传 all：Atelier 历史单投递时没带 origin.app，按 atelier 过滤会把它们漏掉。
    本地只有自己的 Task_ID，全量拉回来按 job_id 合并不会串。
    """
    from . import lport_a2a

    out = {}
    offset = 0
    while offset < 300:
        data = lport_a2a.orders(origin="all", limit=limit, offset=offset, timeout=3)
        items = (data or {}).get("items") or []
        for item in items:
            job_id = str((item or {}).get("job_id") or "").strip()
            if job_id:
                out[job_id] = item
        total = int((data or {}).get("total") or 0)
        if len(items) < limit or offset + limit >= total:
            break
        offset += limit
    return out


def _order_from_row(job, remote=None, reason=""):
    task_order = dict(job.get("task_order") or {})
    status = str(job.get("status") or "")
    if remote:
        mapped = _REMOTE_STATUS.get(str(remote.get("status") or "").strip().lower())
        if mapped:
            status = mapped
        task_order.update(remote.get("task") or {})
    return {
        "job_id": job["task_id"],
        "task_id": job["task_id"],
        "task_ref": job.get("task_ref") or "",
        "plan_id": job.get("plan_id"),
        "status": status,
        "status_reason": reason,
        "custody": job.get("custody") or "",
        "created_at": job.get("created_at"),
        "updated_at": job.get("updated_at"),
        "error": job.get("error") or "",
        "task": task_order,
        "task_order": task_order,
        "artifact": job.get("artifact") or {},
        "receipt": job.get("receipt") or {},
        "progress": (remote or {}).get("progress") or {},
    }


def local_snapshot(ttl=SNAPSHOT_TTL_S):
    """两段拼一张单：本地待投的读账本，已移交的读 L-Port。"""
    from . import production_service

    now = time.monotonic()
    with _SNAPSHOT_LOCK:
        cached = _SNAPSHOT["data"]
        if cached is not None and now - _SNAPSHOT["at"] < ttl:
            return cached

    rows = production_service.list_all(limit=500)
    pending = [r for r in rows if str(r.get("custody") or "") != "lport"]
    handed = [r for r in rows if str(r.get("custody") or "") == "lport"]

    items = [_order_from_row(production_service.project(r)) for r in pending]
    if handed:
        reachable = True
        try:
            remote_map = _remote_orders()
        except Exception:
            remote_map = {}
            reachable = False
        for row in handed:
            job = production_service.project(row)
            remote = remote_map.get(job["task_id"])
            reason = ""
            if remote is None:
                reason = ("L-Port 暂时不可达，显示的是上次同步的状态"
                          if not reachable else "L-Port 读模型里没有这张单")
            items.append(_order_from_row(job, remote, reason))

    data = {"items": items, "total": len(items)}
    with _SNAPSHOT_LOCK:
        _SNAPSHOT["data"] = data
        _SNAPSHOT["at"] = time.monotonic()
    return data


def _parse(value):
    text = str(value or "").strip()
    if not text:
        return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None


def _matches(order, status="", project_id="", q=""):
    if project_id and str(order.get("project_id") or "") != project_id:
        return False
    if q:
        task = order.get("task") or {}
        haystack = " ".join(str(order.get(key) or "") for key in (
            "job_id", "task_id", "task_ref", "plan_id", "project_name", "plan_title",
        )) + " " + str(task.get("Task_Description") or "")
        if q.lower() not in haystack.lower():
            return False
    if status == "active":
        return str(order.get("status") or "") in ACTIVE
    if status == "executing":
        return str(order.get("status") or "") in ("queued", "running")
    if status and status != "all" and str(order.get("status") or "") != status:
        return False
    return True


def _sort_key(order):
    parsed = _parse(order.get("updated_at") or order.get("created_at"))
    stamp = -int(parsed.timestamp()) if parsed else 0
    active = 0 if str(order.get("status") or "") in ACTIVE else 1
    return (active, stamp, str(order.get("job_id") or ""))


def counts(orders):
    out = {key: 0 for key in ("waiting", "submitted", "queued", "running", "blocked",
                              "paused", "completed", "failed", "cancelled")}
    for order in orders:
        key = str(order.get("status") or "")
        if key in out:
            out[key] += 1
    out["all"] = len(orders)
    out["active"] = sum(out[key] for key in
                        ("waiting", "submitted", "queued", "running", "blocked", "paused"))
    out["executing"] = out["queued"] + out["running"]
    since = datetime.now(timezone.utc) - timedelta(hours=24)
    recent = 0
    for order in orders:
        if order.get("status") != "completed":
            continue
        finished = _parse(order.get("updated_at"))
        if finished is None:
            continue
        if finished.tzinfo is None:
            finished = finished.replace(tzinfo=timezone.utc)
        if finished >= since:
            recent += 1
    out["recent_completed"] = recent
    return out


def view(items, status="", project_id="", q="", limit=50, offset=0):
    status = str(status or "").strip().lower()
    project_id = str(project_id or "").strip()
    q = str(q or "").strip()
    base = [item for item in items if _matches(item, "", project_id, q)]
    filtered = [item for item in base if _matches(item, status, "", "")]
    filtered.sort(key=_sort_key)
    try:
        limit = max(1, min(int(limit or 50), 100))
        offset = max(0, int(offset or 0))
    except (TypeError, ValueError):
        limit, offset = 50, 0
    return {
        "items": filtered[offset:offset + limit],
        "counts": counts(base),
        "total": len(filtered),
        "limit": limit,
        "offset": offset,
        "server_time": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
    }
