"""创作蓝图：小说大纲 / 章节正文生成。

写操作不在这里做：前端 Agent 拿到正文后，仍走 projects / scriptboard 的现有
写接口建立项目、集号与 screenplay。这样生成失败可重试，也不会产生第二套真源。
"""
from flask import Blueprint, request, jsonify

from ..services import novel as svc

bp = Blueprint("creation", __name__, url_prefix="/api/v1/creation")


def _ok(data):
    return jsonify({"code": 0, "data": data})


def _fail(msg, code=4001, status=400):
    return jsonify({"code": code, "msg": msg}), status


@bp.get("/capabilities")
def capabilities():
    """给前端 Agent 的创作参数与边界。"""
    return _ok({
        "formats": ["novel", "novel_illustrated"],
        "chapters": {"min": svc.CHAPTERS_MIN, "max": svc.CHAPTERS_MAX, "default": 12},
        "chapter_chars": {"min": svc.CHAPTER_MIN, "max": svc.CHAPTER_MAX, "default": 4200},
        "engine": "text-model",
        "illustration": "image-external",
    })


@bp.post("/outline")
def outline():
    b = request.get_json(force=True, silent=True) or {}
    idea = str(b.get("idea") or "").strip()
    if len(idea) < 2:
        return _fail("idea 不能为空")
    try:
        chapters = int(b.get("chapters") or 12)
        target_chars = int(b.get("chapter_chars") or b.get("target_chars") or 4200)
    except (TypeError, ValueError):
        return _fail("chapters / chapter_chars 必须是整数")
    if not (svc.CHAPTERS_MIN <= chapters <= svc.CHAPTERS_MAX):
        return _fail(f"chapters 需在 {svc.CHAPTERS_MIN}-{svc.CHAPTERS_MAX} 之间")
    if not (svc.CHAPTER_MIN <= target_chars <= svc.CHAPTER_MAX):
        return _fail(f"chapter_chars 需在 {svc.CHAPTER_MIN}-{svc.CHAPTER_MAX} 之间")
    data = svc.build_outline(idea, title=str(b.get("title") or ""), chapters=chapters, target_chars=target_chars)
    return _ok(data)


@bp.post("/chapter")
def chapter():
    b = request.get_json(force=True, silent=True) or {}
    series = b.get("series") if isinstance(b.get("series"), dict) else {}
    chapter = b.get("chapter") if isinstance(b.get("chapter"), dict) else {}
    if not str(series.get("title") or "").strip():
        return _fail("series.title 不能为空")
    if not str(chapter.get("summary") or "").strip():
        return _fail("chapter.summary 不能为空")
    try:
        no = int(chapter.get("no") or 1)
    except (TypeError, ValueError):
        return _fail("chapter.no 必须是整数")
    if no < 1 or no > svc.CHAPTERS_MAX:
        return _fail(f"chapter.no 需在 1-{svc.CHAPTERS_MAX} 之间")
    try:
        target_chars = int(b.get("target_chars") or series.get("target_chars") or 4200)
    except (TypeError, ValueError):
        target_chars = 4200
    target_chars = max(svc.CHAPTER_MIN, min(svc.CHAPTER_MAX, target_chars))
    prev = b.get("prev_chapters") if isinstance(b.get("prev_chapters"), list) else []
    chapter = dict(chapter, no=no)
    data = svc.write_chapter(series, chapter, prev_chapters=prev,
                             target_chars=target_chars, style=str(b.get("style") or ""))
    return _ok({"chapter": data, "no": no, "title": str(chapter.get("title") or f"第{no}章")})
