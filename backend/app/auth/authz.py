"""Project-scoped authorization guards.

The Atelier data model is project-centric: characters, episodes, shots, art
plans and receipts all hang off a project.  Instead of scattering ownership
checks across 200 route bodies, this module resolves the IDs that appear in
URL patterns and rejects access to a project the caller cannot see.

Body-based endpoints still need their own checks in the blueprint; those are
added where the blueprint accepts project_id / episode_id directly.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from flask import jsonify, request

from .service import current_user, is_admin


def _uid() -> str:
    user = current_user()
    return str((user or {}).get("id") or "")


def _project_row(pid: str):
    try:
        from ..api.projects import _find_project, _refresh
        _refresh()
        return _find_project(pid)
    except Exception:
        return None


def can_access_project(pid: str) -> bool:
    if not pid:
        return True
    if is_admin():
        return True
    try:
        from ..api.projects import _can_view
        return bool(_can_view(_project_row(pid)))
    except Exception:
        return False


def project_for_episode(eid: str) -> str:
    try:
        from ..api.projects import project_id_for_episode_raw
        return project_id_for_episode_raw(eid)
    except Exception:
        return ""


def project_for_shot(sid: str) -> str:
    try:
        from ..api.scriptboard import _SHOTS
        shot = _SHOTS.get(str(sid or ""))
        if isinstance(shot, dict):
            return project_for_episode(str(shot.get("episode_id") or ""))
    except Exception:
        pass
    return ""


def project_for_character(cid: str) -> str:
    try:
        from ..api.character import _CHARS
        row = _CHARS.get(str(cid or ""))
        if isinstance(row, dict):
            return str(row.get("project_id") or "")
    except Exception:
        pass
    return ""


def project_for_plan(plan_id: str) -> str:
    try:
        from ..api.art import _plan
        plan = _plan(str(plan_id or "")) or {}
        pid = str(plan.get("project_id") or "").strip()
        if pid:
            return pid
        page = plan.get("page") if isinstance(plan.get("page"), dict) else {}
        return project_for_episode(str(page.get("episode_id") or ""))
    except Exception:
        return ""


def project_for_report(rid: str) -> str:
    try:
        from ..api.reports import ROOT, _ID_RE
        if not _ID_RE.match(str(rid or "")):
            return ""
        p = Path(ROOT) / f"{rid}.json"
        if not p.is_file():
            return ""
        data = json.loads(p.read_text(encoding="utf-8"))
        return project_for_episode(str(data.get("episode_id") or ""))
    except Exception:
        return ""


def _deny():
    # 404 rather than 403: do not confirm that another tenant's object exists.
    return jsonify({"code": 4040, "msg": "对象不存在"}), 404


def install_resource_guard(app) -> None:
    @app.before_request
    def _resource_guard():
        if not request.path.startswith("/api/"):
            return None
        if request.method == "OPTIONS":
            return None
        user = current_user()
        if not user:
            return None
        # Global capabilities: a member must never reach a shell-capable Agent,
        # install skills/plugins, or rewrite the shared model/key settings.
        if request.blueprint in ("agent", "tools", "dsh"):
            if not is_admin():
                return jsonify({"code": 4030, "msg": "该功能仅管理员可用"}), 403
        if request.blueprint == "settings" and request.method not in ("GET", "HEAD", "OPTIONS"):
            if not is_admin():
                return jsonify({"code": 4030, "msg": "只有管理员可以修改全局设置"}), 403
        if is_admin():
            return None
        args = request.view_args or {}
        checks: list[str] = []
        if args.get("pid"):
            checks.append(str(args["pid"]))
        if args.get("eid"):
            pid = project_for_episode(str(args["eid"]))
            if not pid:
                return _deny()
            checks.append(pid)
        if args.get("sid"):
            try:
                from ..api.scriptboard import _SHOTS
                if str(args["sid"]) in _SHOTS:
                    pid = project_for_shot(str(args["sid"]))
                    if not pid:
                        return _deny()
                    checks.append(pid)
            except Exception:
                pass
        if args.get("cid"):
            try:
                from ..api.character import _CHARS
                if str(args["cid"]) in _CHARS:
                    pid = project_for_character(str(args["cid"]))
                    if not pid:
                        return _deny()
                    checks.append(pid)
            except Exception:
                pass
        if args.get("plan_id"):
            try:
                from ..api.art import _plan
                if _plan(str(args["plan_id"])):
                    pid = project_for_plan(str(args["plan_id"]))
                    if not pid:
                        return _deny()
                    checks.append(pid)
            except Exception:
                pass
        if args.get("rid") and request.blueprint == "reports":
            checks.append(project_for_report(str(args["rid"])))
        for pid in checks:
            if not can_access_project(pid):
                return _deny()
        return None
