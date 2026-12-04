"""小说创作接口契约：只验参数边界与能力声明，不在测试里跑长文本生成。"""
from conftest import ok, req


def test_creation_capabilities():
    d = ok("/api/v1/creation/capabilities")
    assert d.get("formats") == ["novel", "novel_illustrated"]
    assert d.get("chapters", {}).get("default") == 12
    assert d.get("chapter_chars", {}).get("default") == 4200


def test_creation_outline_rejects_missing_idea():
    st, d = req("POST", "/api/v1/creation/outline", body={})
    assert st == 400, d
    assert d.get("code") == 4001
    assert "idea" in d.get("msg", "")


def test_creation_outline_rejects_bad_chapter_count():
    st, d = req("POST", "/api/v1/creation/outline", body={"idea": "海边小城", "chapters": 2})
    assert st == 400, d
    assert "chapters" in d.get("msg", "")


def test_creation_chapter_rejects_missing_summary():
    st, d = req("POST", "/api/v1/creation/chapter", body={
        "series": {"title": "潮汐邮局"}, "chapter": {"no": 1, "title": "雨"},
    })
    assert st == 400, d
    assert "summary" in d.get("msg", "")
