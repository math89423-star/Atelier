"""L-Port 共享交付路径。

导演包与单图方案都要写进 L-Port 的收件箱 `suli_packages/`。路径只在这里解析，
蓝图不要各自拼绝对路径；容器优先用挂载点，宿主回退到 L-Port 仓库的素材库目录。
"""
from __future__ import annotations

import os
from pathlib import Path


def _candidates() -> list[Path]:
    env_path = os.environ.get("LPORT_LIB_PATH", "").strip()
    out = []
    if env_path:
        out.append(Path(env_path).expanduser())
    out.append(Path("/lport-lib"))
    out.append(Path.home() / "projects" / "comfy" / "L-Port-Comfy" /
               "app" / "backend" / "data" / "libraries" / "投流素材库")
    return out


def lport_lib_root() -> Path | None:
    """返回 L-Port 素材库根；未挂载时返回 None。"""
    for path in _candidates():
        try:
            if path.is_dir():
                return path
        except OSError:
            continue
    return None
