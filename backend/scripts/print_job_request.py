"""打印方案的任务单：`python3 scripts/print_job_request.py [plan.json]`

不依赖 Flask、数据库、L-Port——只跑 `app.services.job_request.build_task`。
不带参数时打印内置样例，用来核对四个字段的结构。
"""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# 按文件加载，绕开 app/__init__.py（那里会拉起 Flask，宿主没装依赖）。
_spec = importlib.util.spec_from_file_location(
    "job_request", ROOT / "app" / "services" / "job_request.py")
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
build_task = _mod.build_task

SAMPLE = {
    "id": "AP-demo",
    "title": "雨夜便利店回眸",
    "updated_at": "2026-12-06T11:20:00+08:00",
    "intent_text": "雨夜便利店门口回头，透明伞，背景换成霓虹招牌",
    "aspect": "3:4",
    "must_keep": ["人物", "透明伞"],
    "must_avoid": ["第二个人"],
    "production": {"artifact": {"url": "/api/images/art_prev.png"}},
    "resources": [
        {"url": "/uploads/char.png", "name": "角色设定", "kind": "image",
         "note": "发型和瞳色必须保持"},
        {"url": "/uploads/style.md", "name": "文风说明", "kind": "text"},
        {"url": "https://cdn.example.com/ref.mp4", "name": "参考运镜", "kind": "video"},
    ],
}


def main():
    if len(sys.argv) > 1:
        plan = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    else:
        plan = SAMPLE
    task = build_task(plan, {}, "JOB-0123456789abcdef")
    print(json.dumps(task, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

