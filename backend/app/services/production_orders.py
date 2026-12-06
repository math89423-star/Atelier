"""Atelier 侧任务单视图：ACL 已在外层完成，这里只做项目/状态/搜索过滤与计数。

数据只来自自己的任务账本（production_jobs），不并列读 L-Port 的读模型：
两套 id 永远会对不上，统一按 Task_ID 一套算。
"""
from __future__ import annotations

import threading
import time
from datetime import datetime, timedelta, timezone

ACTIVE = {"waiting", "submitted", "queued", "running", "blocked", "paused"}
SNAPSHOT_TTL_S = 2.0

_SNAPSHOT_LOCK = threading.Lock()
_SNAPSHOT = {"at": 0.0, "data": None}


def local_snapshot(ttl=SNAPSHOT_TTL_S):
    """取本地任务账本，ttl 秒内复用；任务单栏与聊天卡共用一次读。"""
    from . import production_service

    now = time.monotonic()
    with _SNAPSHOT_LOCK:
        cached = _SNAPSHOT["data"]
        if cached is not None and now - _SNAPSHOT["at"] < ttl:
            return cached
    # 拉一次对方未完结的单追平本地；失败或超时都不影响下面读本地。
    try:
        production_service.sync_active()
    except Exception:
        pass
    items = []
    for row in production_service.list_all(limit=500):
        job = production_service.project(row)
        task_order = job.get("task_order") or {}
        items.append({
            "job_id": job["task_id"],
            "task_id": job["task_id"],
            "task_ref": job.get("task_ref") or "",
            "plan_id": job.get("plan_id"),
            "status": job.get("status"),
            "created_at": job.get("created_at"),
            "updated_at": job.get("updated_at"),
            "error": job.get("error") or "",
            "task": task_order,
            "task_order": task_order,
            "artifact": job.get("artifact") or {},
            "receipt": job.get("receipt") or {},
        })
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
