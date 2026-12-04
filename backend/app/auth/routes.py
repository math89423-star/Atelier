"""Auth HTTP API: login, logout, registration, account and admin user management."""
from __future__ import annotations

from flask import Blueprint, jsonify, request

from . import store
from .service import (
    admin_required,
    clear_session_cookie,
    client_ip,
    current_session,
    current_user,
    origin_allowed,
    set_session_cookie,
)

bp = Blueprint("auth", __name__, url_prefix="/api/v1/auth")


def _ok(data):
    return jsonify({"code": 0, "data": data})


def _err(msg, code=4001, status=400):
    return jsonify({"code": code, "msg": msg}), status


def _body():
    return request.get_json(force=True, silent=True) or {}


def _user_payload(user: dict, csrf: str = "", expires_at: int = 0) -> dict:
    out = {"user": user}
    if csrf:
        out["csrf_token"] = csrf
    if expires_at:
        out["expires_at"] = expires_at
    return out


def _admin_count() -> int:
    return sum(1 for u in store.list_users() if u.get("role") == "admin" and not u.get("disabled"))


@bp.get("/config")
def config():
    return _ok({
        "auth_required": True,
        "registration": "invite",
        "password_min_length": 12,
        "session_cookie": store.COOKIE_NAME,
    })


@bp.post("/login")
def login():
    if not origin_allowed():
        return _err("来源不被允许", 4030, 403)
    body = _body()
    username = str(body.get("username") or "").strip()
    password = str(body.get("password") or "")
    ip = client_ip()
    retry = store.login_retry_after(ip, username)
    if retry > 0:
        resp = _err(f"尝试次数过多，请 {retry} 秒后再试", 4290, 429)
        resp[0].headers["Retry-After"] = str(retry)
        return resp
    try:
        user = store.check_login(username, password)
    except store.AuthError as exc:
        store.record_attempt(ip, username, False)
        return _err(exc.msg, exc.code, exc.status)
    store.record_attempt(ip, username, True)
    store.clear_attempts(ip, username)
    sess = store.create_session(user["id"], ip, request.headers.get("User-Agent", ""))
    resp = jsonify({"code": 0, "data": _user_payload(user, sess["csrf"], sess["expires_at"])})
    return set_session_cookie(resp, sess["token"])


@bp.post("/register")
def register():
    if not origin_allowed():
        return _err("来源不被允许", 4030, 403)
    ip = client_ip()
    retry = store.login_retry_after(ip, "__register__", max_user_fail=10, max_ip_fail=40)
    if retry > 0:
        resp = _err(f"尝试次数过多，请 {retry} 秒后再试", 4290, 429)
        resp[0].headers["Retry-After"] = str(retry)
        return resp
    body = _body()
    try:
        user = store.redeem_invite(
            str(body.get("code") or ""),
            str(body.get("username") or ""),
            str(body.get("password") or ""),
        )
    except store.AuthError as exc:
        store.record_attempt(ip, "__register__", False)
        return _err(exc.msg, exc.code, exc.status)
    store.record_attempt(ip, "__register__", True)
    sess = store.create_session(user["id"], ip, request.headers.get("User-Agent", ""))
    resp = jsonify({"code": 0, "data": _user_payload(user, sess["csrf"], sess["expires_at"])})
    return set_session_cookie(resp, sess["token"])


@bp.get("/me")
def me():
    user = current_user()
    sess = current_session()
    if not user:
        return _err("未登录", 4010, 401)
    if not sess:
        return _ok(_user_payload(user))
    return _ok(_user_payload(user, str(sess.get("csrf") or ""), int(sess.get("expires_at") or 0)))


@bp.post("/logout")
def logout():
    sess = current_session()
    if sess:
        token = request.cookies.get(store.COOKIE_NAME, "")
        store.revoke_session(token)
    resp = jsonify({"code": 0, "data": {"ok": True}})
    return clear_session_cookie(resp)


@bp.post("/logout-all")
def logout_all():
    user = current_user()
    if not user:
        return _err("未登录", 4010, 401)
    store.revoke_user_sessions(user["id"])
    resp = jsonify({"code": 0, "data": {"ok": True}})
    return clear_session_cookie(resp)


@bp.post("/change-password")
def change_password():
    user = current_user()
    sess = current_session()
    if not user or not sess:
        return _err("未登录", 4010, 401)
    body = _body()
    old = str(body.get("current_password") or "")
    new = str(body.get("new_password") or "")
    try:
        store.check_login(user["username"], old)
        store.set_password(user["id"], new)
    except store.AuthError as exc:
        return _err(exc.msg, exc.code, exc.status)
    # set_password revokes every session; issue a fresh one for this browser.
    fresh = store.create_session(user["id"], client_ip(), request.headers.get("User-Agent", ""))
    updated = store.get_user(user["id"]) or user
    updated.pop("password_hash", None)
    updated["disabled"] = bool(updated.get("disabled"))
    updated["must_change_password"] = bool(updated.get("must_change_password"))
    resp = jsonify({"code": 0, "data": _user_payload(updated, fresh["csrf"], fresh["expires_at"])})
    return set_session_cookie(resp, fresh["token"])


@bp.get("/users")
@admin_required
def users():
    return _ok({"users": store.list_users(), "count": len(store.list_users())})


@bp.post("/users")
@admin_required
def create_user():
    body = _body()
    try:
        user = store.create_user(
            str(body.get("username") or ""),
            str(body.get("password") or ""),
            str(body.get("role") or "member"),
            must_change_password=bool(body.get("must_change_password", True)),
        )
    except store.AuthError as exc:
        return _err(exc.msg, exc.code, exc.status)
    return _ok({"user": user})


@bp.patch("/users/<uid>")
@admin_required
def update_user(uid):
    target = store.get_user(uid)
    if not target:
        return _err("用户不存在", 4040, 404)
    body = _body()
    actor = current_user() or {}
    target_is_admin = target.get("role") == "admin" and not target.get("disabled")

    if "role" in body and str(body.get("role")) != target.get("role"):
        new_role = str(body.get("role") or "")
        if target_is_admin and new_role != "admin" and _admin_count() <= 1:
            return _err("不能移除最后一个管理员", 4090, 409)
        try:
            target = store.set_role(uid, new_role)
        except store.AuthError as exc:
            return _err(exc.msg, exc.code, exc.status)

    if "disabled" in body:
        disabled = bool(body.get("disabled"))
        if target_is_admin and disabled and _admin_count() <= 1:
            return _err("不能停用最后一个管理员", 4090, 409)
        if actor.get("id") == uid and disabled:
            return _err("不能停用当前登录账号", 4090, 409)
        target = store.set_disabled(uid, disabled)

    if body.get("password"):
        if actor.get("id") == uid and target_is_admin and _admin_count() <= 1:
            pass
        try:
            store.set_password(uid, str(body.get("password")))
        except store.AuthError as exc:
            return _err(exc.msg, exc.code, exc.status)
        target = store.get_user(uid) or target
        target.pop("password_hash", None)

    return _ok({"user": target})


@bp.delete("/users/<uid>")
@admin_required
def delete_user(uid):
    actor = current_user() or {}
    if actor.get("id") == uid:
        return _err("不能删除当前登录账号", 4090, 409)
    target = store.get_user(uid)
    if not target:
        return _err("用户不存在", 4040, 404)
    if target.get("role") == "admin" and _admin_count() <= 1:
        return _err("不能删除最后一个管理员", 4090, 409)
    store.delete_user(uid)
    return _ok({"deleted": uid})


@bp.get("/invites")
@admin_required
def invites():
    return _ok({"invites": store.list_invites()})


@bp.post("/invites")
@admin_required
def create_invite():
    body = _body()
    user = current_user() or {}
    try:
        inv = store.create_invite(
            str(user.get("id") or ""),
            str(body.get("role") or "member"),
            int(body.get("ttl_hours") or 72),
        )
    except store.AuthError as exc:
        return _err(exc.msg, exc.code, exc.status)
    return _ok(inv)
