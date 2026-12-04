"""健康 + 蓝图注册（demo 蓝图必须已下线）。"""
from conftest import ok, req


def test_health_ok():
    d = ok("/api/health")
    assert d.get("ok") is True


def test_blueprints_no_demo():
    d = ok("/api/health")
    bps = d.get("blueprints", [])
    expected = [
        "story", "character", "scriptboard", "director", "uploads", "art",
        "projects", "dsh", "agent", "receipts", "settings", "tools",
        "reports", "creation",
    ]
    assert len(bps) == len(expected), f"蓝图数应为 {len(expected)}，实际 {len(bps)}"
    for b in expected:
        assert b in bps, f"缺蓝图 {b}"
    assert "demo" not in bps, "demo 蓝图应已删除"
    assert "traffic" not in bps, "traffic 蓝图已下线"


def test_route_surface_matches_docs():
    """公开架构文档写 201 条 /api/v1 路由，健康接口必须能自证。"""
    d = ok("/api/health")
    assert d.get("route_count") == 201, f"route_count={d.get('route_count')}，文档写 201"
    assert d.get("route_total") == 204, f"route_total={d.get('route_total')}，预期 204（含 health 与图片别名）"
