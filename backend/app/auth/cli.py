"""Small auth CLI.

Usage (inside backend container):
  python -m app.auth.cli create-admin --username admin
  python -m app.auth.cli passwd --username admin
  python -m app.auth.cli list-users
  python -m app.auth.cli invite --role member --hours 72
"""
from __future__ import annotations

import argparse
import getpass
import os
import sys

from . import store


def _password(prompt: str) -> str:
    if not sys.stdin.isatty():
        value = os.getenv("ATELIER_ADMIN_PASSWORD", "")
        if not value:
            raise SystemExit("非交互环境请设置 ATELIER_ADMIN_PASSWORD")
        return value
    first = getpass.getpass(prompt)
    second = getpass.getpass("再输入一次: ")
    if first != second:
        raise SystemExit("两次密码不一致")
    return first


def main(argv=None):
    parser = argparse.ArgumentParser(prog="atelier-auth")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("create-admin")
    p.add_argument("--username", default="admin")
    p = sub.add_parser("passwd")
    p.add_argument("--username", required=True)
    sub.add_parser("list-users")
    p = sub.add_parser("invite")
    p.add_argument("--role", choices=store.ROLES, default="member")
    p.add_argument("--hours", type=int, default=72)
    p.add_argument("--created-by", default="cli")
    args = parser.parse_args(argv)

    store.init_db()
    if args.cmd == "create-admin":
        if store.get_user_by_username(args.username):
            raise SystemExit("用户已存在")
        user = store.create_user(args.username, _password("管理员密码: "), "admin")
        print(f"created admin {user['username']} ({user['id']})")
    elif args.cmd == "passwd":
        user = store.get_user_by_username(args.username)
        if not user:
            raise SystemExit("用户不存在")
        store.set_password(user["id"], _password("新密码: "))
        print(f"password updated for {user['username']}")
    elif args.cmd == "list-users":
        for u in store.list_users():
            print(f"{u['id']}\t{u['username']}\t{u['role']}\tdisabled={u['disabled']}")
    elif args.cmd == "invite":
        inv = store.create_invite(args.created_by, args.role, args.hours)
        print(inv["code"])


if __name__ == "__main__":
    main()
