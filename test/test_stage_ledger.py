"""集级状态机 + 回执台账：临时项目/集/镜 → 审查敲定 → 历史交付标记 → 回执 → 台账 → 清理。"""
import uuid

from conftest import req


def _data(method, path, body=None, query=None):
    st, d = req(method, path, body=body, query=query, timeout=120)
    assert st == 200, f"{method} {path} http={st} {str(d)[:300]}"
    assert d.get("code") == 0, f"{method} {path} code={d.get('code')} msg={d.get('msg')}"
    return d["data"]


def test_stage_machine_and_ledger_roundtrip():
    suffix = uuid.uuid4().hex[:6].upper()
    pid = None
    try:
        proj = _data("POST", "/api/v1/projects", {"name": f"状态机自检-{suffix}"})
        pid = proj["id"]
        eid = f"EP-STAGE-{suffix}"
        pkg = f"PKG-{eid}-1"
        _data("POST", f"/api/v1/projects/{pid}/episodes", {"episode_id": eid, "title": "状态机自检集"})
        shot = _data("POST", "/api/v1/scriptboard/shots",
                     {"episode_id": eid, "duty": "自检镜", "sound": "", "duration_s": 12,
                      "camera": {"crop": "medium", "movement": "固定"}})

        stage = _data("GET", f"/api/v1/scriptboard/episode/{eid}/stage")
        assert stage["stage"] == "draft" and stage["approved"] is False, stage
        assert stage["pushes"]["count"] == 0, stage

        # 没过审查门不许人工敲定（force 才放行）
        st, d = req("POST", f"/api/v1/scriptboard/episode/{eid}/stage", body={"stage": "approved"})
        assert st == 409 and d.get("code") == 4003, d

        _data("POST", f"/api/v1/scriptboard/review/run/{eid}")
        approved = _data("POST", f"/api/v1/scriptboard/episode/{eid}/stage",
                         {"stage": "approved", "force": True, "note": "自检强制敲定"})
        assert approved["stage"] == "approved" and approved["approved"] is True, approved

        # L-Port 直投已下线：delivered 不再由投递自动推进；无 force 明确拒绝，force 只作历史标记
        st, d = req("POST", f"/api/v1/scriptboard/episode/{eid}/stage",
                    body={"stage": "delivered"})
        assert st == 409 and d.get("code") == 4003, d
        historical = _data("POST", f"/api/v1/scriptboard/episode/{eid}/stage",
                           {"stage": "delivered", "force": True, "note": "历史交付标记"})
        assert historical["stage"] == "delivered", historical

        receipt = _data("POST", "/api/v1/receipts",
                       {"package_id": pkg, "shot_id": shot["id"], "task_id": f"TASK-{suffix}",
                        "engine": "pixai", "status": "done",
                        "episode_id": eid, "project_id": pid})
        assert receipt["package_id"] == pkg, receipt

        done = _data("GET", f"/api/v1/scriptboard/episode/{eid}/stage")
        assert done["stage"] == "registered" and done["coverage"] == 1.0, done

        ledger = _data("GET", "/api/v1/receipts/ledger", query={"project_id": pid})
        row = [r for r in ledger["rows"] if r["package_id"] == pkg]
        assert len(row) == 1, ledger
        row = row[0]
        assert row["state"] == "done" and row["done"] == 1 and row["shot_count"] == 1, row
        assert row["missing"] == [] and row["coverage"] == 1.0, row
        assert row["approved_at_push"] is None, row
        assert ledger["summary"]["done"] >= 1, ledger["summary"]
        assert ledger["summary"]["pending"] == 0, ledger["summary"]
    finally:
        if pid:
            try:
                req("DELETE", f"/api/v1/projects/{pid}", query={"mode": "cascade"}, timeout=60)
            except Exception:
                pass
