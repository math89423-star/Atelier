"""Request-level auth helpers and the global API guard."""
from __future__ import annotations

import hmac
import ipaddress
import os
import secrets
import urllib.parse
from functools import wraps
from typing import Any, Callable

from flask import current_app, g, jsonify, request

from . import store


PUBLIC_PATHS = {
    "/api/health",
    "/api/v1/auth/login",
    "/api/v1/auth/register",
    "/api/v1/auth/config",
}
# Agent 工具网关：允许本机/容器私网直连；公网来源仍由登录网关拦截。
INTERNAL_HEADER = "X-Atelier-Internal"
AGENT_PREFIX = "/api/v1/agent"
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
PASSWORD_CHANGE_PATHS = {
    "/api/v1/auth/me",
    "/api/v1/auth/logout",
    "/api/v1/auth/change-password",
}


def auth_enabled() -> bool:
    raw = str(os.getenv("ATELIER_AUTH_DISABLED", "")).strip().lower()
    return raw not in ("1", "true", "yes", "on")


def trust_proxy() -> bool:
    return str(os.getenv("ATELIER_TRUST_PROXY", "")).strip().lower() in ("1", "true", "yes", "on")


def client_ip() -> str:
    if trust_proxy():
        fwd = request.headers.get("X-Forwarded-For", "")
        if fwd:
            return fwd.split(",")[0].strip()[:200]
        real = request.headers.get("X-Real-IP", "")
        if real:
            return real.strip()[:200]
    return str(request.remote_addr or "")[:200]


def _private_address(raw: str) -> bool:
    """回环、RFC1918、容器网段与链路本地地址。"""
    value = str(raw or "").strip().strip("[]").split("%", 1)[0]
    if not value:
        return False
    try:
        ip = ipaddress.ip_address(value)
    except ValueError:
        return False
    return bool(ip.is_loopback or ip.is_private or ip.is_link_local)


def _agent_gateway_request(path: str) -> bool:
    """Agent 网关的私网直连通道。

    允许本机回环、Docker bridge / 宿主机私网地址调用；如果反向代理带来了
    公网 X-Forwarded-For，则拒绝，避免把 `/api/v1/agent/*` 暴露到公网。
    """
    if not (path == AGENT_PREFIX or path.startswith(AGENT_PREFIX + "/")):
        return False
    if not _private_address(request.remote_addr):
        return False
    if trust_proxy():
        forwarded = str(request.headers.get("X-Forwarded-For", ""))
        for item in forwarded.split(","):
            item = item.strip()
            if item and not _private_address(item):
                return False
    return True


def internal_token() -> str:
    """进程内服务凭据；Agent 网关回环调用领域路由时携带。"""
    try:
        return str(current_app.config.get("ATELIER_INTERNAL_TOKEN") or "")
    except Exception:
        return str(os.getenv("ATELIER_INTERNAL_TOKEN", "")).strip()


def _internal_request(path: str) -> bool:
    """Agent 网关直连，或带有效进程内凭据的服务调用。

    - `/api/v1/agent/*`：本机/容器私网可直连，公网来源必须带有效凭据；
    - 其余路由：网关回环调用领域路由时带 `X-Atelier-Internal`，
      外部请求拿不到这条通道。
    """
    if _agent_gateway_request(path):
        return True
    sent = str(request.headers.get(INTERNAL_HEADER, ""))
    secret = internal_token()
    return bool(secret and sent and hmac.compare_digest(sent, secret))


def _a2a_service_request() -> bool:
    """跨项目服务凭据：L-Port 只读拉取方案素材。

    限定安全方法，避免服务 token 变成全站写权限；写回仍走
    `X-Atelier-Internal` 或各自带签名的回调路由。
    """
    if request.method not in SAFE_METHODS:
        return False
    sent = str(request.headers.get("X-A2A-Token", ""))
    expected = str(os.getenv("A2A_SERVICE_TOKEN", "")).strip()
    return bool(expected and sent and hmac.compare_digest(sent, expected))


def current_user() -> dict[str, Any] | None:
    user = getattr(g, "current_user", None)
    if isinstance(user, dict):
        return user
    if not auth_enabled():
        return {"id": "local", "username": "local", "role": "admin",
                "disabled": False, "must_change_password": False}
    return None


def current_session() -> dict[str, Any] | None:
    sess = getattr(g, "auth_session", None)
    return sess if isinstance(sess, dict) else None


def is_admin() -> bool:
    user = current_user()
    return bool(user and user.get("role") == "admin")


def admin_required(fn: Callable) -> Callable:
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = current_user()
        if not user:
            return jsonify({"code": 4010, "msg": "未登录"}), 401
        if user.get("role") != "admin":
            return jsonify({"code": 4030, "msg": "需要管理员权限"}), 403
        return fn(*args, **kwargs)
    return wrapper


def _cookie_secure() -> bool:
    raw = str(os.getenv("ATELIER_SECURE_COOKIES", "")).strip().lower()
    if raw in ("1", "true", "yes", "on"):
        return True
    if raw in ("0", "false", "no", "off"):
        return False
    return bool(request.is_secure)


def set_session_cookie(resp, token: str, max_age: int | None = None):
    resp.set_cookie(
        store.COOKIE_NAME,
        token,
        max_age=max_age if max_age is not None else store.SESSION_TTL_S,
        httponly=True,
        secure=_cookie_secure(),
        samesite="Lax",
        path="/",
    )
    return resp


def clear_session_cookie(resp):
    resp.delete_cookie(store.COOKIE_NAME, path="/", samesite="Lax", secure=_cookie_secure())
    return resp


def _allowed_origins() -> set[str]:
    out = {
        "http://localhost", "https://localhost",
        "http://127.0.0.1", "https://127.0.0.1",
        "http://localhost:5173", "https://localhost:5173",
        "http://127.0.0.1:5173", "https://127.0.0.1:5173",
        "capacitor://localhost", "ionic://localhost",
    }
    for key in ("ATELIER_PUBLIC_ORIGIN", "CORS_EXTRA_ORIGINS"):
        for item in str(os.getenv(key, "")).split(","):
            item = item.strip().rstrip("/")
            if item:
                out.add(item)
    try:
        out.add(request.host_url.rstrip("/"))
    except Exception:
        pass
    return out


def origin_allowed() -> bool:
    origin = str(request.headers.get("Origin", "")).strip().rstrip("/")
    if not origin:
        return True
    if origin in _allowed_origins():
        return True
    try:
        parsed = urllib.parse.urlsplit(origin)
        host = parsed.hostname or ""
        if host in ("localhost", "127.0.0.1"):
            return True
    except ValueError:
        return False
    return False


def install_guard(app) -> None:
    @app.before_request
    def _auth_guard():
        path = request.path or ""
        if not path.startswith("/api/"):
            return None
        if request.method == "OPTIONS" or path in PUBLIC_PATHS:
            return None
        if not auth_enabled():
            g.current_user = {"id": "local", "username": "local", "role": "admin",
                              "disabled": False, "must_change_password": False}
            return None

        if _internal_request(path) or _a2a_service_request():
            g.current_user = {"id": "agent-gateway", "username": "local-agent", "role": "admin",
                              "disabled": False, "must_change_password": False}
            return None

        token = request.cookies.get(store.COOKIE_NAME, "")
        sess = store.get_session(token)
        if not sess:
            return jsonify({"code": 4010, "msg": "未登录"}), 401
        g.auth_session = sess
        g.current_user = sess["user"]

        if request.method not in SAFE_METHODS:
            sent = str(request.headers.get("X-CSRF-Token", ""))
            if not sent or not hmac.compare_digest(sent, str(sess.get("csrf") or "")):
                return jsonify({"code": 4030, "msg": "CSRF 校验失败，请刷新页面后重试"}), 403

        if sess["user"].get("must_change_password") and path not in PASSWORD_CHANGE_PATHS:
            return jsonify({"code": 4031, "msg": "首次登录请先修改初始密码"}), 403
        return None


def init_auth(app) -> None:
    store.init_db()
    # 进程内服务凭据：Agent 网关回环调用领域路由时携带；外部拿不到（且仅回环放行）。
    app.config.setdefault(
        "ATELIER_INTERNAL_TOKEN",
        str(os.getenv("ATELIER_INTERNAL_TOKEN", "")).strip() or secrets.token_urlsafe(32),
    )
    if not auth_enabled():
        if str(os.getenv("ATELIER_ENV", "")).strip().lower() == "production":
            raise RuntimeError("生产环境禁止 ATELIER_AUTH_DISABLED=1")
        app.logger.warning("Atelier auth is disabled (ATELIER_AUTH_DISABLED=1); do not expose this instance.")
        return
    if store.count_users() > 0:
        return

    username = str(os.getenv("ATELIER_BOOTSTRAP_ADMIN_USER", "admin")).strip() or "admin"
    password = str(os.getenv("ATELIER_BOOTSTRAP_ADMIN_PASSWORD", ""))
    if not password:
        if str(os.getenv("ATELIER_ENV", "")).strip().lower() == "production":
            raise RuntimeError(
                "首次启动必须设置 ATELIER_BOOTSTRAP_ADMIN_PASSWORD（至少 8 位），"
                "或先运行 python -m app.auth.cli create-admin"
            )
        password = secrets.token_urlsafe(18)
        app.logger.warning(
            "No users found. Created bootstrap admin %r with one-time password: %s "
            "(change it immediately after login).",
            username, password,
        )
    try:
        user = store.bootstrap_admin(username, password)
        if user:
            app.logger.warning("Bootstrap admin %r created; first login requires a password change.", username)
    except store.AuthError as exc:
        raise RuntimeError(f"bootstrap admin failed: {exc.msg}") from exc
