"""整页版面（comic_layout）归一化与画幅绑定测试。"""
from app.api import art


def test_layout_normalizes_2x2_and_binds_aspect():
    raw = {
        "page_size": {"width": 1200, "height": 1700},
        "margin": 40,
        "gutter": 12,
        "reading_order": "rtl",
        "pages": [{"panels": [
            {"id": "p1", "x": 0, "y": 0, "w": 0.5, "h": 0.5},
            {"x": 0.5, "y": 0, "w": 0.5, "h": 0.5},
            {"x": 0, "y": 0.5, "w": 0.5, "h": 0.5},
            {"x": 0.5, "y": 0.5, "w": 0.5, "h": 0.5},
        ]}],
    }
    out = art._norm_comic_layout(raw, "PRJ-T")
    panels = out["pages"][0]["panels"]
    assert out["page_size"] == {"width": 1200, "height": 1700}
    assert out["margin"] == 40 and out["gutter"] == 12
    assert out["reading_order"] == "rtl" and out["locked"] is False
    assert len(panels) == 4
    assert len({p["id"] for p in panels}) == 4
    cw, ch = 1200 - 80, 1700 - 80
    expect = (0.5 * cw - 12) / (0.5 * ch - 12)
    assert abs(panels[0]["aspect"] - expect) < 0.001
    assert all(0 <= p["x"] <= 1 and 0 <= p["y"] <= 1 for p in panels)
    assert all("poly" not in p for p in panels)


def test_layout_clamps_bad_values_and_dedupes_ids():
    raw = {
        "page_size": {"width": 99999, "height": 1},
        "margin": 9999,
        "gutter": 9999,
        "frame": {"width": 99, "color": "red"},
        "reading_order": "sideways",
        "pages": [
            {"panels": [
                {"id": "dup", "x": 0.9, "y": 0.9, "w": 0.9, "h": 0.9},
                {"id": "dup", "x": 0, "y": 0, "w": 0.5, "h": 0.5},
            ]},
            {"panels": []},
        ],
    }
    out = art._norm_comic_layout(raw, "PRJ-T")
    assert out["page_size"] == {"width": 4000, "height": 600}
    assert out["margin"] == 150          # min(9999, min(4000,600)//4)
    assert out["gutter"] == 75           # min(9999, min(cw,ch)//4)
    assert out["frame"] == {"width": 20, "color": "#111111"}
    assert out["reading_order"] == "rtl"
    panels = out["pages"][0]["panels"]
    assert len(panels) == 2
    assert panels[0]["id"] != panels[1]["id"]
    assert panels[0]["x"] == 0.9 and panels[0]["w"] == 0.1
    assert panels[0]["y"] == 0.9 and panels[0]["h"] == 0.1


def test_layout_always_has_one_page_and_panel_intent_mentions_aspect():
    out = art._norm_comic_layout({}, "PRJ-T")
    assert len(out["pages"]) == 1
    assert out["pages"][0]["panels"] == []
    intent = art._panel_intent({"page": 2, "panel": 3, "aspect": 1.25, "text": "雨夜"})
    assert "第 2 页第 3 格" in intent
    assert "1.2500" in intent
    assert "斜切格" not in intent


def test_poly_panel_bbox_drives_aspect():
    raw = {
        "page_size": {"width": 1200, "height": 1700},
        "margin": 40,
        "gutter": 12,
        "pages": [{"panels": [
            {"id": "tri", "poly": [[0, 0], [1, 0], [0.5, 0.5]]},
            {"id": "rect", "x": 0, "y": 0.5, "w": 1, "h": 0.5},
        ]}],
    }
    out = art._norm_comic_layout(raw, "PRJ-T")
    tri, rect = out["pages"][0]["panels"]
    assert tri["poly"] == [[0.0, 0.0], [1.0, 0.0], [0.5, 0.5]]
    # 外接矩形由 poly 决定，而不是请求里的 x/y/w/h
    assert tri["x"] == 0 and tri["y"] == 0 and tri["w"] == 1 and tri["h"] == 0.5
    cw, ch = 1120, 1620
    assert abs(tri["aspect"] - (1 * cw - 12) / (0.5 * ch - 12)) < 0.001
    assert "poly" not in rect
    intent = art._panel_intent({"page": 1, "panel": 1, "aspect": tri["aspect"], "poly": tri["poly"]})
    assert "斜切格" in intent           # 三角格也要蒙版裁剪
    assert "斜切格" not in art._panel_intent({"page": 1, "panel": 2, "aspect": 1.0,
                                              "poly": [[0, 0], [1, 0], [1, 1], [0, 1]]})


def test_poly_sanitizing_and_fallback():
    raw = {
        "pages": [{"panels": [
            # 越界 + 重复点 + 脏点 → 清洗后仍是合法多边形
            {"id": "a", "poly": [[-1, 0], [2, 0], [1, 1], [1, 1], ["x", 0], [0, 1]]},
            # 退化（两点）→ 退回矩形
            {"id": "b", "x": 0, "y": 0, "w": 0.5, "h": 0.5, "poly": [[0, 0], [1, 1]]},
            # 面积为 0 的共线三点 → 退回矩形
            {"id": "c", "x": 0, "y": 0.5, "w": 0.5, "h": 0.5, "poly": [[0, 0], [0.5, 0.5], [1, 1]]},
        ]}],
    }
    out = art._norm_comic_layout(raw, "PRJ-T")
    a, b, c = out["pages"][0]["panels"]
    assert a["poly"] == [[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]]
    assert "poly" not in b and "poly" not in c
    assert b["w"] == 0.5 and c["y"] == 0.5


def test_script_panel_and_page_keep_poly():
    sp = art._norm_script_panel({"page": 1, "panel": 2, "text": "雨夜", "panel_id": "pn-1",
                                 "aspect": 1.5, "poly": [[0, 0], [1, 0], [1, 1], [0, 1]]})
    assert sp["poly"] == [[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]]
    assert art._norm_script_panel({"page": 1, "panel": 1, "text": "x", "poly": "bad"})["poly"] == []
    pg = art._norm_page({"episode_id": "EP-1", "index": 1, "panel_index": 1, "aspect": 1.5,
                         "layout_panel_id": "pn-1", "poly": [[0, 0], [1, 0], [0.5, 0.5]]})
    assert pg["poly"] == [[0.0, 0.0], [1.0, 0.0], [0.5, 0.5]]


def test_panel_intent_flags_slanted_cell():
    poly = [[0, 0], [1, 0], [1, 0.5], [0, 1]]
    intent = art._panel_intent({"page": 1, "panel": 2, "aspect": 0.8, "poly": poly})
    assert "斜切格" in intent and "多边形蒙版裁剪" in intent
