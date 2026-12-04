"""SQLite-backed accounts, sessions and invites for Atelier.

Business data stays in backend/data/*.json.  Auth data is deliberately kept in a
separate SQLite file so a broken business store cannot lock the operator out and
so the password/session material never ends up in the JSON backups by accident.

Security properties:
- only a SHA-256 digest of the session token is stored;
- passwords use Werkzeug's scrypt hash;
- every session has its own CSRF token;
- login failures are rate-limited in the same database.
"""
from __future__ import annotations

import hashlib
import os
import re
import secrets
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from werkzeug.security import check_password_hash, generate_password_hash

DATA_ROOT = Path(__file__).resolve().parents[2] / "data"
DB_PATH = Path(os.getenv("ATELIER_AUTH_DB", str(DATA_ROOT / "auth.sqlite3")))
SESSION_TTL_S = int(os.getenv("ATELIER_SESSION_TTL_S", str(7 * 24 * 3600)))
SESSION_IDLE_S = int(os.getenv("ATELIER_SESSION_IDLE_S", str(12 * 3600)))
COOKIE_NAME = os.getenv("ATELIER_SESSION_COOKIE", "atelier_session")

USERNAME_RE = re.compile(r"^[^\W_][\w.\-]{2,31}$", re.UNICODE)
ROLES = ("admin", "member")
COMMON_PASSWORDS = {
    "123456789012", "password1234", "qwertyuiop12", "admin123456",
    "111111111111", "000000000000", "letmein12345", "iloveyou1234",
}


class AuthError(Exception):
    def __init__(self, msg: str, code: int = 4001, status: int = 400):
        super().__init__(msg)
        self.msg = msg
        self.code = code
        self.status = status


def now() -> int:
    return int(time.time())


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


@contextmanager
def _conn() -> Iterator[sqlite3.Connection]:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), timeout=10)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA busy_timeout=10000")
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with _conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'member',
                disabled INTEGER NOT NULL DEFAULT 0,
                must_change_password INTEGER NOT NULL DEFAULT 0,
                created_at INTEGER NOT NULL,
                updated_at INTEGER NOT NULL,
                last_login_at INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                csrf TEXT NOT NULL,
                created_at INTEGER NOT NULL,
                expires_at INTEGER NOT NULL,
                last_seen_at INTEGER NOT NULL,
                ip TEXT NOT NULL DEFAULT '',
                user_agent TEXT NOT NULL DEFAULT '',
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );
            CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id);
            CREATE INDEX IF NOT EXISTS idx_sessions_expiry ON sessions(expires_at);
            CREATE TABLE IF NOT EXISTS invites (
                code_hash TEXT PRIMARY KEY,
                role TEXT NOT NULL DEFAULT 'member',
                created_by TEXT NOT NULL,
                created_at INTEGER NOT NULL,
                expires_at INTEGER NOT NULL,
                used_by TEXT,
                used_at INTEGER
            );
            CREATE TABLE IF NOT EXISTS login_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ip TEXT NOT NULL DEFAULT '',
                username TEXT NOT NULL DEFAULT '',
                created_at INTEGER NOT NULL,
                success INTEGER NOT NULL DEFAULT 0
            );
            CREATE INDEX IF NOT EXISTS idx_attempts_time ON login_attempts(created_at);
            CREATE INDEX IF NOT EXISTS idx_attempts_ip ON login_attempts(ip, created_at);
            """
        )
    try:
        os.chmod(DB_PATH, 0o600)
    except OSError:
        pass


def validate_username(username: str) -> str:
    u = str(username or "").strip()
    if not USERNAME_RE.fullmatch(u):
        raise AuthError("用户名需 3-32 位，以字母/数字/中文开头，只含字母、数字、中文、下划线、点或短横线")
    return u


def validate_password(password: str, username: str = "") -> str:
    p = str(password or "")
    if len(p) < 8:
        raise AuthError("密码至少 8 位")
    if len(p) > 128:
        raise AuthError("密码不能超过 128 位")
    if p.casefold() in COMMON_PASSWORDS:
        raise AuthError("密码过于常见，请换一个")
    if username and p.casefold() == str(username).casefold():
        raise AuthError("密码不能与用户名相同")
    return p


def _public_user(row: sqlite3.Row | dict[str, Any]) -> dict[str, Any]:
    d = dict(row)
    d.pop("password_hash", None)
    d["disabled"] = bool(d.get("disabled"))
    d["must_change_password"] = bool(d.get("must_change_password"))
    return d


def count_users() -> int:
    with _conn() as conn:
        row = conn.execute("SELECT COUNT(*) AS n FROM users").fetchone()
    return int(row["n"] if row else 0)


def get_user_by_username(username: str) -> dict[str, Any] | None:
    with _conn() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE username = ? COLLATE NOCASE",
            (str(username or "").strip(),),
        ).fetchone()
    return dict(row) if row else None


def get_user(user_id: str) -> dict[str, Any] | None:
    with _conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (str(user_id or ""),)).fetchone()
    return dict(row) if row else None


def list_users() -> list[dict[str, Any]]:
    with _conn() as conn:
        rows = conn.execute(
            "SELECT * FROM users ORDER BY created_at ASC, username ASC"
        ).fetchall()
    return [_public_user(r) for r in rows]


def create_user(
    username: str,
    password: str,
    role: str = "member",
    *,
    must_change_password: bool = False,
) -> dict[str, Any]:
    u = validate_username(username)
    p = validate_password(password, u)
    if role not in ROLES:
        raise AuthError("角色只能是 admin 或 member")
    uid = "USR-" + secrets.token_hex(8)
    ts = now()
    try:
        with _conn() as conn:
            conn.execute(
                """INSERT INTO users
                   (id, username, password_hash, role, disabled, must_change_password,
                    created_at, updated_at, last_login_at)
                   VALUES (?, ?, ?, ?, 0, ?, ?, ?, 0)""",
                (uid, u, generate_password_hash(p, method="scrypt"), role,
                 1 if must_change_password else 0, ts, ts),
            )
    except sqlite3.IntegrityError:
        raise AuthError("用户名已存在", 4090, 409)
    user = get_user(uid)
    assert user is not None
    return _public_user(user)


def set_password(user_id: str, password: str, *, clear_must_change: bool = True) -> None:
    user = get_user(user_id)
    if not user:
        raise AuthError("用户不存在", 4040, 404)
    p = validate_password(password, str(user.get("username") or ""))
    with _conn() as conn:
        conn.execute(
            "UPDATE users SET password_hash = ?, updated_at = ?, must_change_password = ? WHERE id = ?",
            (generate_password_hash(p, method="scrypt"), now(), 0 if clear_must_change else 1, user_id),
        )
        conn.execute("DELETE FROM sessions WHERE user_id = ?", (user_id,))


def set_disabled(user_id: str, disabled: bool) -> dict[str, Any]:
    with _conn() as conn:
        cur = conn.execute(
            "UPDATE users SET disabled = ?, updated_at = ? WHERE id = ?",
            (1 if disabled else 0, now(), user_id),
        )
        if cur.rowcount == 0:
            raise AuthError("用户不存在", 4040, 404)
        if disabled:
            conn.execute("DELETE FROM sessions WHERE user_id = ?", (user_id,))
    user = get_user(user_id)
    assert user is not None
    return _public_user(user)


def set_role(user_id: str, role: str) -> dict[str, Any]:
    if role not in ROLES:
        raise AuthError("角色只能是 admin 或 member")
    with _conn() as conn:
        cur = conn.execute(
            "UPDATE users SET role = ?, updated_at = ? WHERE id = ?",
            (role, now(), user_id),
        )
        if cur.rowcount == 0:
            raise AuthError("用户不存在", 4040, 404)
    user = get_user(user_id)
    assert user is not None
    return _public_user(user)


def delete_user(user_id: str) -> None:
    with _conn() as conn:
        cur = conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
        if cur.rowcount == 0:
            raise AuthError("用户不存在", 4040, 404)


def check_login(username: str, password: str) -> dict[str, Any]:
    user = get_user_by_username(username)
    if not user or user.get("disabled"):
        # Keep the same work factor for unknown users to avoid a trivial timing oracle.
        check_password_hash(
            "scrypt:32768:8:1$AAAAAAAAAAAAAAAA$" + "0" * 64,
            str(password or ""),
        )
        raise AuthError("用户名或密码错误", 4010, 401)
    if not check_password_hash(str(user.get("password_hash") or ""), str(password or "")):
        raise AuthError("用户名或密码错误", 4010, 401)
    with _conn() as conn:
        conn.execute("UPDATE users SET last_login_at = ? WHERE id = ?", (now(), user["id"]))
    return _public_user(user)


def create_session(user_id: str, ip: str = "", user_agent: str = "") -> dict[str, Any]:
    token = secrets.token_urlsafe(32)
    csrf = secrets.token_urlsafe(32)
    ts = now()
    expires = ts + SESSION_TTL_S
    with _conn() as conn:
        conn.execute("DELETE FROM sessions WHERE expires_at <= ?", (ts,))
        conn.execute(
            """INSERT INTO sessions
               (token_hash, user_id, csrf, created_at, expires_at, last_seen_at, ip, user_agent)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (_hash_token(token), user_id, csrf, ts, expires, ts, str(ip)[:200], str(user_agent)[:500]),
        )
        # Keep only the 20 most recent sessions for one account.
        rows = conn.execute(
            "SELECT token_hash FROM sessions WHERE user_id = ? ORDER BY created_at DESC LIMIT -1 OFFSET 20",
            (user_id,),
        ).fetchall()
        for r in rows:
            conn.execute("DELETE FROM sessions WHERE token_hash = ?", (r["token_hash"],))
    return {"token": token, "csrf": csrf, "expires_at": expires}


def get_session(token: str) -> dict[str, Any] | None:
    if not token:
        return None
    th = _hash_token(token)
    ts = now()
    with _conn() as conn:
        row = conn.execute(
            """SELECT s.*, u.username, u.role, u.disabled, u.must_change_password
               FROM sessions s JOIN users u ON u.id = s.user_id
               WHERE s.token_hash = ?""",
            (th,),
        ).fetchone()
        if not row:
            return None
        s = dict(row)
        if s["expires_at"] <= ts or s["disabled"]:
            conn.execute("DELETE FROM sessions WHERE token_hash = ?", (th,))
            return None
        if s["last_seen_at"] + SESSION_IDLE_S <= ts:
            conn.execute("DELETE FROM sessions WHERE token_hash = ?", (th,))
            return None
        if s["last_seen_at"] + 60 <= ts:
            conn.execute("UPDATE sessions SET last_seen_at = ? WHERE token_hash = ?", (ts, th))
    user = {
        "id": s["user_id"],
        "username": s["username"],
        "role": s["role"],
        "disabled": bool(s["disabled"]),
        "must_change_password": bool(s["must_change_password"]),
    }
    return {
        "token_hash": th,
        "csrf": s["csrf"],
        "created_at": s["created_at"],
        "expires_at": s["expires_at"],
        "last_seen_at": s["last_seen_at"],
        "user": user,
    }


def revoke_session(token: str) -> None:
    if not token:
        return
    with _conn() as conn:
        conn.execute("DELETE FROM sessions WHERE token_hash = ?", (_hash_token(token),))


def revoke_user_sessions(user_id: str, *, except_token: str = "") -> None:
    with _conn() as conn:
        if except_token:
            conn.execute(
                "DELETE FROM sessions WHERE user_id = ? AND token_hash != ?",
                (user_id, _hash_token(except_token)),
            )
        else:
            conn.execute("DELETE FROM sessions WHERE user_id = ?", (user_id,))


# ── login rate limiting ────────────────────────────────────────────────

def record_attempt(ip: str, username: str, success: bool) -> None:
    with _conn() as conn:
        conn.execute(
            "INSERT INTO login_attempts (ip, username, created_at, success) VALUES (?, ?, ?, ?)",
            (str(ip)[:200], str(username)[:200], now(), 1 if success else 0),
        )
        # 30 days of audit is enough; keeps the table bounded.
        conn.execute("DELETE FROM login_attempts WHERE created_at < ?", (now() - 30 * 24 * 3600,))


def login_retry_after(ip: str, username: str, *, window_s: int = 15 * 60,
                      max_user_fail: int = 6, max_ip_fail: int = 30) -> int:
    """Return seconds to wait when locked, 0 when allowed.

    Two dimensions: one account+IP pair and the whole IP.  This stops both a
    single-account password guess and a spray across many usernames.
    """
    ts = now()
    with _conn() as conn:
        row = conn.execute(
            """SELECT COUNT(*) AS n, MIN(created_at) AS first
               FROM login_attempts
               WHERE success = 0 AND created_at >= ?
                 AND ip = ? AND username = ? COLLATE NOCASE""",
            (ts - window_s, ip, username),
        ).fetchone()
        user_fail = int(row["n"] if row else 0)
        if user_fail >= max_user_fail and row and row["first"]:
            return max(1, int(row["first"]) + window_s - ts)
        row = conn.execute(
            """SELECT COUNT(*) AS n, MIN(created_at) AS first
               FROM login_attempts
               WHERE success = 0 AND created_at >= ? AND ip = ?""",
            (ts - window_s, ip),
        ).fetchone()
        ip_fail = int(row["n"] if row else 0)
        if ip_fail >= max_ip_fail and row and row["first"]:
            return max(1, int(row["first"]) + window_s - ts)
    return 0


def clear_attempts(ip: str, username: str) -> None:
    with _conn() as conn:
        conn.execute(
            "DELETE FROM login_attempts WHERE success = 0 AND ip = ? AND username = ? COLLATE NOCASE",
            (ip, username),
        )


# ── invite codes ───────────────────────────────────────────────────────

def create_invite(created_by: str, role: str = "member", ttl_hours: int = 72) -> dict[str, Any]:
    if role not in ROLES:
        raise AuthError("角色只能是 admin 或 member")
    ttl_hours = max(1, min(int(ttl_hours or 72), 24 * 30))
    code = secrets.token_urlsafe(24)
    ts = now()
    with _conn() as conn:
        conn.execute(
            """INSERT INTO invites (code_hash, role, created_by, created_at, expires_at)
               VALUES (?, ?, ?, ?, ?)""",
            (_hash_token(code), role, created_by, ts, ts + ttl_hours * 3600),
        )
    return {"code": code, "role": role, "expires_at": ts + ttl_hours * 3600}


def list_invites() -> list[dict[str, Any]]:
    ts = now()
    with _conn() as conn:
        rows = conn.execute(
            """SELECT role, created_by, created_at, expires_at, used_by, used_at
               FROM invites ORDER BY created_at DESC LIMIT 100"""
        ).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["expired"] = int(d["expires_at"]) <= ts
        d["used"] = bool(d.get("used_by"))
        out.append(d)
    return out


def redeem_invite(code: str, username: str, password: str) -> dict[str, Any]:
    u = validate_username(username)
    p = validate_password(password, u)
    ch = _hash_token(str(code or ""))
    ts = now()
    with _conn() as conn:
        row = conn.execute("SELECT * FROM invites WHERE code_hash = ?", (ch,)).fetchone()
        if not row:
            raise AuthError("邀请码无效", 4011, 400)
        inv = dict(row)
        if inv.get("used_by"):
            raise AuthError("邀请码已使用", 4011, 400)
        if int(inv.get("expires_at") or 0) <= ts:
            raise AuthError("邀请码已过期", 4011, 400)
        uid = "USR-" + secrets.token_hex(8)
        try:
            conn.execute(
                """INSERT INTO users
                   (id, username, password_hash, role, disabled, must_change_password,
                    created_at, updated_at, last_login_at)
                   VALUES (?, ?, ?, ?, 0, 0, ?, ?, 0)""",
                (uid, u, generate_password_hash(p, method="scrypt"), inv["role"], ts, ts),
            )
        except sqlite3.IntegrityError:
            raise AuthError("用户名已存在", 4090, 409)
        cur = conn.execute(
            "UPDATE invites SET used_by = ?, used_at = ? WHERE code_hash = ? AND used_by IS NULL",
            (uid, ts, ch),
        )
        if cur.rowcount != 1:
            raise AuthError("邀请码已被使用", 4011, 400)
    user = get_user(uid)
    assert user is not None
    return _public_user(user)


def bootstrap_admin(username: str, password: str) -> dict[str, Any] | None:
    """Create the first admin only when the users table is empty."""
    if count_users() > 0:
        return None
    return create_user(username, password, "admin", must_change_password=True)
