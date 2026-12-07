import ipaddress
import os
import urllib.parse
from pathlib import Path

from flask import Flask, g, jsonify, request, send_from_directory
from werkzeug.middleware.proxy_fix import ProxyFix

from .config import Config
from .models import db
from .auth import bp as auth_bp, init_auth, install_guard
from .auth.authz import install_resource_guard
from .api.story import bp as story_bp
from .api.character import bp as character_bp
from .api.scriptboard import bp as scriptboard_bp
from .api.director import bp as director_bp
from .api.uploads import bp as uploads_bp
from .api.art import bp as art_bp
from .api.projects import bp as projects_bp
from .api.dsh import bp as dsh_bp
from .api.agent import bp as agent_bp
from .api.receipts import bp as receipts_bp
from .api.settings import bp as settings_bp
from .api.tools import bp as tools_bp
from .api.reports import bp as reports_bp
from .api.creation import bp as creation_bp
from .api.canvas import bp as canvas_bp
from .services.container_migration import run_container_migrations
from .services.lport_a2a import assert_secure_config

def create_app():
    # 生产密钥 fail-closed：缺 A2A 密钥或仍是本地默认值时拒绝启动。
    assert_secure_config()
    # 持久化真源：data/*.json（services/disk_store 原子写 + services/repo 统一读）。
    # models.db 仅 LEGACY 建表兼容保留，不承载业务。
    app = Flask(__name__)
    app.config.from_object(Config)
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    # 反向代理后 Flask 需要知道原始协议/主机，否则 Secure Cookie 与同源校验会误判。
    if str(os.getenv("ATELIER_TRUST_PROXY", "")).strip().lower() in ("1", "true", "yes", "on"):
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=0)
    init_auth(app)
    install_guard(app)
    install_resource_guard(app)
    try:
        from .api.projects import ensure_project_owners
        ensure_project_owners()
    except Exception:
        app.logger.exception("project owner migration failed")
    db.init_app(app)
    with app.app_context():
        db.create_all()
        try:
            run_container_migrations()
        except Exception:
            app.logger.exception("project container migration failed")
    app.register_blueprint(auth_bp)
    app.register_blueprint(story_bp)
    app.register_blueprint(character_bp)
    app.register_blueprint(scriptboard_bp)
    app.register_blueprint(director_bp)
    app.register_blueprint(uploads_bp)
    app.register_blueprint(art_bp)
    app.register_blueprint(projects_bp)
    app.register_blueprint(dsh_bp)
    app.register_blueprint(agent_bp)
    app.register_blueprint(receipts_bp)
    app.register_blueprint(settings_bp)
    app.register_blueprint(tools_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(creation_bp)
    app.register_blueprint(canvas_bp)

    @app.get("/api/health")
    def health():
        rules = list(app.url_map.iter_rules())
        api_v1_routes = [
            rule for rule in rules
            if str(rule.rule).startswith("/api/v1/")
        ]
        return jsonify({"code": 0, "data": {
            "ok": True,
            "blueprints": ["story", "character", "scriptboard", "director", "uploads", "art", "projects", "dsh", "agent", "receipts", "settings", "tools", "reports", "creation"],
            "route_count": len(api_v1_routes),
            "route_total": len(rules),
        }})

    # 别名：上传接口返回的都是 /api/images/<name>，而 uploads 蓝图实际挂在 /api/v1/images 下。
    # 统一用 /api/images 取图，这里补一个直达路由（与蓝图同目录）。
    @app.get("/api/images/<name>")
    def serve_images(name):
        root = Path(__file__).resolve().parents[1] / "data" / "uploads"
        return send_from_directory(root, name)

    # ── CORS：APK 壳 / 手机浏览器 / 局域网访问都要跨域 ──
    # 不引 flask-cors，避免多一个依赖。放行规则：
    #   · localhost / 127.0.0.1（含 Capacitor 的 http://localhost）
    #   · capacitor:// / ionic:// 壳协议
    #   · 任意私网 IP（10.x / 172.16-31.x / 192.168.x）——手机连局域网时够用
    #   · 额外来源写环境变量 CORS_EXTRA_ORIGINS（逗号分隔）
    _CORS_STATIC = {
        "http://localhost", "https://localhost",
        "http://127.0.0.1", "https://127.0.0.1",
        "http://localhost:5173", "http://127.0.0.1:5173",
        "capacitor://localhost", "ionic://localhost",
    }

    def _origin_allowed(origin: str) -> bool:
        if not origin:
            return False
        if origin in _CORS_STATIC:
            return True
        extra = os.getenv("CORS_EXTRA_ORIGINS", "")
        public_origin = os.getenv("ATELIER_PUBLIC_ORIGIN", "")
        allowed_extra = {o.strip().rstrip("/") for o in (extra + "," + public_origin).split(",") if o.strip()}
        if origin in allowed_extra:
            return True
        try:
            host = urllib.parse.urlsplit(origin).hostname or ""
        except ValueError:
            return False
        if host in ("localhost", "127.0.0.1"):
            return True
        try:
            return ipaddress.ip_address(host).is_private
        except ValueError:
            return False

    @app.after_request
    def _cors(resp):
        origin = request.headers.get("Origin", "")
        if _origin_allowed(origin):
            resp.headers["Access-Control-Allow-Origin"] = origin
            resp.headers["Vary"] = "Origin"
            resp.headers["Access-Control-Allow-Credentials"] = "true"
            resp.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
            resp.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization, X-Requested-With, X-CSRF-Token"
            resp.headers["Access-Control-Expose-Headers"] = "Retry-After"
            resp.headers["Access-Control-Max-Age"] = "600"
        # 预检：Flask 对已注册路由会自动回 200/Allow，这里统一成 204 且不带 body
        if request.method == "OPTIONS" and resp.status_code in (200, 204, 404, 405):
            resp.status_code = 204
        return resp

    return app
