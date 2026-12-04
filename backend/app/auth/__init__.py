"""Atelier authentication package."""
from .routes import bp
from .service import (
    admin_required,
    auth_enabled,
    current_session,
    current_user,
    init_auth,
    install_guard,
    is_admin,
)

__all__ = [
    "bp",
    "admin_required",
    "auth_enabled",
    "current_session",
    "current_user",
    "init_auth",
    "install_guard",
    "is_admin",
]
