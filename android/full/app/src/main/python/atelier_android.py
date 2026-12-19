"""Android 独立包的后端引导：在本机进程内拉起 Atelier Flask 与 dsh 引擎。

由 Java 侧在解压 assets/local/*.zip 之后调用 `start(...)`。Python 代码本身
由 Chaquopy 打包；Atelier 后端源码、技能与 dsh 引擎从已解压的目录加载。
"""
from __future__ import annotations

import os
import sys
import threading
import time
import traceback
from pathlib import Path

LOCAL_HOST = "127.0.0.1"
LOCAL_FLASK_PORT = 18766


def _ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def _link(link: Path, target: Path) -> None:
    try:
        if link.is_symlink() or link.exists():
            if link.is_dir() and not link.is_symlink():
                return
            link.unlink()
        link.parent.mkdir(parents=True, exist_ok=True)
        link.symlink_to(target, target_is_directory=target.is_dir())
    except OSError:
        pass


def _prepare_profile_links(home: Path, node_modules: Path) -> None:
    """把 sdk-lilune profile 的插件入口指向随包的扁平 node_modules。"""
    pnode = _ensure_dir(home / "profiles" / "sdk-lilune" / "node_modules")
    _link(pnode / "dsh-corebreak", node_modules / "dsh-corebreak")
    _link(pnode / "dsh-sdk-server-lilune", node_modules / "dsh-sdk-server-lilune")
    _link(pnode / "dsh-sdk-stream", node_modules / "dsh-sdk-stream")
    _link(pnode / "@tr1v3r" / "dsh-ltm", node_modules / "@tr1v3r" / "dsh-ltm")


def _configure_env(files: Path, native: Path, tz: str, shell: str, node_bin: str) -> None:
    engine = files / "engine"
    backend = files / "backend"
    home = files / "dsh-home"
    node_modules = engine / "node_modules"
    tmp = _ensure_dir(files / "tmp")
    _ensure_dir(files / "node-cache")
    for rel in ("data", "data/uploads", "memory", "skills-enabled", "skills-imported",
                "sessions", "storages", "tmp"):
        _ensure_dir(home / rel)
    path_parts = ["/system/bin", "/system/xbin", "/vendor/bin", str(native)]
    cur_path = os.environ.get("PATH") or ""
    os.environ["PATH"] = ":".join(path_parts + ([cur_path] if cur_path else []))
    env = {
        "ATELIER_ENV": "development",
        "ATELIER_AUTH_DISABLED": "1",
        "A2A_ALLOW_DEV_DEFAULTS": "1",
        "ATELIER_SECURE_COOKIES": "0",
        "ATELIER_TRUST_PROXY": "0",
        "FLASK_DEBUG": "0",
        "DATABASE_URL": "sqlite:///" + str(files / "atelier.db"),
        "DSH_BIN": str(node_modules / "@deepseek-ai" / "dsh" / "lib" / "bin.js"),
        "DSH_NODE_BIN": node_bin,
        "DSH_PRELOAD": str(engine / "android-env.cjs"),
        "DSH_NATIVE_DIR": str(native),
        "DSH_NODE_MODULES": str(node_modules),
        "DSH_HOME": str(home),
        "DSH_BASH_SHELL": shell,
        "DSH_RG_PATH": str(native / "librg.so"),
        "DSH_ANDROID_TZ": tz,
        "TZ": tz,
        "HOME": str(files),
        "TMPDIR": str(tmp),
        "NODE_COMPILE_CACHE": str(files / "node-cache"),
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    for key, value in env.items():
        os.environ[key] = value
    # 显式设 HOME 后，_dsh_env 等其他模块读到的也是这里。
    os.environ["ATELIER_BACKEND_DIR"] = str(backend)
    # 手机直连，不用宿主 shell 遗留的代理变量；设置页仍可自行开关。
    for name in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"):
        os.environ.pop(name, None)
    for name in ("libnode.so", "libdshnode.so", "libdsh_flock.so", "libdsh_pty.so", "librg.so"):
        p = native / name
        if p.is_file():
            try:
                os.chmod(p, p.stat().st_mode | 0o111)
            except OSError:
                pass


def start(files_dir: str, native_lib_dir: str, tz: str = "",
          port: int = LOCAL_FLASK_PORT, shell: str = "/system/bin/sh",
          node_bin: str = "", log=print) -> str:
    """在后台线程启动 Flask；返回后由 Java 侧轮询 /api/health。"""
    files = Path(files_dir)
    native = Path(native_lib_dir)
    backend = files / "backend"
    engine = files / "engine"
    home = files / "dsh-home"
    node_modules = engine / "node_modules"
    log_path = files / "atelier-boot.log"
    try:
        if not backend.is_dir() or not (backend / "app" / "__init__.py").is_file():
            raise RuntimeError("backend 资源缺失：%s" % backend)
        if not (node_modules / "@deepseek-ai" / "dsh" / "lib" / "bin.js").is_file():
            raise RuntimeError("dsh 引擎资源缺失：%s" % node_modules)
        if not (home / "profiles" / "sdk-lilune" / "package.json").is_file():
            raise RuntimeError("dsh-home 资源缺失：%s" % home)
        node = node_bin or str(native / "libdshnode.so")
        _configure_env(files, native, tz or "Asia/Shanghai", shell, node)
        _prepare_profile_links(home, node_modules)

        if str(backend) not in sys.path:
            sys.path.insert(0, str(backend))
        from app import create_app
        from app.services.dsh_extensions import DshExtensions

        # 生成 skills-enabled 软链与 dsh-skills.patch.yml（指向设备上的真实路径）。
        DshExtensions(str(home), skills_root=None, backend_dir=str(backend)).list_skills()
        app = create_app()
        from werkzeug.serving import make_server

        server = make_server(LOCAL_HOST, port, app, threaded=True)
        thread = threading.Thread(target=server.serve_forever, name="atelier-flask", daemon=True)
        thread.start()
        # 等端口就绪，确保 Java 侧后面能看到健康检查通过。
        import socket
        deadline = time.time() + 30
        while time.time() < deadline:
            try:
                with socket.create_connection((LOCAL_HOST, port), timeout=0.5):
                    break
            except OSError:
                time.sleep(0.1)
        log("atelier_android: backend on %s:%d, dsh=%s" % (LOCAL_HOST, port, node))
        return "ok"
    except Exception:
        detail = traceback.format_exc()
        try:
            log_path.write_text(detail, encoding="utf-8")
        except Exception:
            pass
        raise RuntimeError(detail[-1800:])


def boot_log(files_dir: str) -> str:
    try:
        return (Path(files_dir) / "atelier-boot.log").read_text(encoding="utf-8")
    except Exception:
        return ""
