"""Atelier 侧任务单视图：ACL 已在外层完成，这里只做项目/状态/搜索过滤与计数。"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

ACTIVE = {"pending", "blocked", "queued", "running"}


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
        haystack = " ".join(str(order.get(key) or "") for key in (
            "job_id", "quote_id", "plan_id", "project_name", "plan_title", "prompt_preview",
        )).lower()
        if q.lower() not in haystack:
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
    out = {key: 0 for key in ("pending", "blocked", "queued", "running", "completed", "failed", "cancelled")}
    for order in orders:
        key = str(order.get("status") or "")
        if key in out:
            out[key] += 1
    out["all"] = len(orders)
    out["active"] = sum(out[key] for key in ("pending", "blocked", "queued", "running"))
    out["executing"] = out["queued"] + out["running"]
    since = datetime.now(timezone.utc) - timedelta(hours=24)
    recent = 0
    for order in orders:
        if order.get("status") != "completed":
            continue
        finished = _parse((order.get("task") or {}).get("completed_at") or order.get("updated_at"))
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
