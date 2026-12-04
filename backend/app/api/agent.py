"""Agent 工具网关 HTTP 入口。

M1 只暴露白名单工具；写工具返回审批 token，用户确认后才执行。
不是通用代理：路径、方法、权限全部来自 services/agent_tools.TOOLS。
"""
from flask import Blueprint, request, jsonify

from ..services import agent_tools as svc
from ..services import artifacts as artifact_svc
from ..services import agent_profile as profile_svc

bp = Blueprint("agent", __name__, url_prefix="/api/v1/agent")


def _ok(data):
    return jsonify({"code": 0, "data": data})


def _fail(exc):
    payload = {"code": exc.code, "msg": exc.msg}
    if exc.data:
        payload["data"] = exc.data
    return jsonify(payload), exc.http_status


@bp.get("/tools")
def list_tools():
    tools = svc.tool_catalog()
    return _ok({"tools": tools, "count": len(tools)})


@bp.get("/profile")
def get_profile():
    return _ok({"profile": profile_svc.get_profile(), "source": profile_svc.profile_source()})


@bp.get("/audit")
def audit_log():
    try:
        limit = int(request.args.get("limit", 50))
    except (TypeError, ValueError):
        limit = 50
    tool = str(request.args.get("tool") or "").strip()
    rows = svc.audit_tail(limit)
    if tool:
        rows = [r for r in rows if r.get("tool") == tool]
    return _ok({"records": rows, "count": len(rows)})


@bp.get("/approvals")
def list_approvals():
    try:
        limit = int(request.args.get("limit", 50))
    except (TypeError, ValueError):
        limit = 50
    rows = svc.list_approvals(request.args.get("status", ""), request.args.get("project_id", ""), limit)
    return _ok({"approvals": rows, "count": len(rows)})


@bp.get("/mode")
def get_mode():
    project_id = str(request.args.get("project_id") or "").strip()
    return _ok({"project_id": project_id, "mode": svc.get_project_mode(project_id)})


@bp.post("/mode")
def set_mode():
    body = request.get_json(force=True, silent=True) or {}
    try:
        return _ok(svc.set_project_mode(body.get("project_id"), body.get("mode")))
    except svc.ToolError as exc:
        return _fail(exc)


@bp.post("/tool")
def call_tool():
    body = request.get_json(force=True, silent=True)
    try:
        status, envelope = svc.call_tool(body or {})
    except svc.ToolError as exc:
        return _fail(exc)
    return jsonify(envelope), status


@bp.get("/artifacts")
def list_artifacts():
    try:
        limit = int(request.args.get("limit", 80))
    except (TypeError, ValueError):
        limit = 80
    include_unscoped = str(request.args.get("include_unscoped") or "").lower() in (
        "1", "true", "yes",
    )
    rows = artifact_svc.list_artifacts(
        project_id=request.args.get("project_id", ""),
        episode_id=request.args.get("episode_id", ""),
        artifact_type=request.args.get("type", ""),
        limit=limit,
        include_unscoped=include_unscoped,
    )
    return _ok({"artifacts": rows, "count": len(rows)})


@bp.get("/artifacts/<artifact_id>")
def get_artifact(artifact_id):
    item = artifact_svc.get_artifact(artifact_id)
    if not item:
        return jsonify({"code": 4040, "msg": "产物不存在"}), 404
    return _ok(item)


@bp.get("/approvals/<token>")
def get_approval(token):
    try:
        return _ok(svc.get_approval(token))
    except svc.ToolError as exc:
        return _fail(exc)


@bp.post("/approvals/<token>")
def decide_approval(token):
    body = request.get_json(force=True, silent=True) or {}
    try:
        status, envelope = svc.decide_approval(token, body.get("decision"))
    except svc.ToolError as exc:
        return _fail(exc)
    return jsonify(envelope), status
