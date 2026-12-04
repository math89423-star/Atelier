"""Agent 工作间 M1-4 / M1-6：工具白名单、审计、确认门、幂等与不覆盖人工稿。"""
import uuid

import pytest

from conftest import ok, req


def _suffix():
    return uuid.uuid4().hex[:6].upper()


def _data(method, path, body=None, query=None, timeout=60):
    st, d = req(method, path, body=body, query=query, timeout=timeout)
    assert st == 200, f"{method} {path} http={st} {str(d)[:300]}"
    assert d.get("code") == 0, f"{method} {path} code={d.get('code')} msg={d.get('msg')}"
    return d["data"]


@pytest.fixture()
def temp_episode():
    """独立项目 / 集，避免测试写碰正式演示集。"""
    suffix = _suffix()
    pid = _data("POST", "/api/v1/projects", {"name": f"Agent工具自检-{suffix}"})["id"]
    eid = f"EP-AGENT-{suffix}"
    _data("POST", f"/api/v1/projects/{pid}/episodes",
          {"episode_id": eid, "title": f"工具自检集-{suffix}"})
    try:
        yield {"pid": pid, "episode_id": eid, "suffix": suffix}
    finally:
        try:
            req("DELETE", f"/api/v1/projects/{pid}", query={"mode": "cascade"}, timeout=60)
        except Exception:
            pass


def _tool(name, args, key="", pid="", eid="", run_id="TEST-RUN"):
    body = {"tool": name, "args": args, "run_id": run_id}
    if key:
        body["idempotency_key"] = key
    if pid:
        body["project_id"] = pid
    if eid:
        body["episode_id"] = eid
    return body


def _call_tool(body):
    return req("POST", "/api/v1/agent/tool", body=body, timeout=60)


def _audit(tool):
    data = ok("/api/v1/agent/audit", query={"limit": 200, "tool": tool})
    return data["records"]


def test_tools_are_whitelisted_and_unknown_is_denied():
    data = ok("/api/v1/agent/tools")
    names = {t["name"] for t in data["tools"]}
    assert data["count"] == 23
    assert {"project.list", "project.create", "project.update", "project.delete",
            "story.confirm", "board.create_shot",
            "director.assemble", "artifact.read", "character.create"} <= names
    assert next(t for t in data["tools"] if t["name"] == "board.create_shot")["permission"] == "write"
    assert next(t for t in data["tools"] if t["name"] == "character.create")["permission"] == "write"
    deleter = next(t for t in data["tools"] if t["name"] == "project.delete")
    assert deleter["permission"] == "write"
    assert deleter["destructive"] is True

    st, d = _call_tool({"tool": "shell.exec", "args": {"cmd": "id"}})
    assert st == 403, d
    assert d.get("code") == 4030
    records = _audit("shell.exec")
    assert records and records[0]["status"] == "denied_unknown"


def test_read_tool_runs_and_records_audit():
    st, d = _call_tool(_tool("project.list", {}))
    assert st == 200, d
    assert d["code"] == 0
    body = d["data"]
    assert body["status"] == "executed"
    assert isinstance(body["result"], list)
    assert body["audit_id"].startswith("AUD-")
    records = _audit("project.list")
    assert any(r["id"] == body["audit_id"] and r["status"] == "executed" for r in records)


def test_artifact_index_and_read(temp_episode):
    pid, eid = temp_episode["pid"], temp_episode["episode_id"]
    data = ok("/api/v1/agent/artifacts",
              query={"project_id": pid, "include_unscoped": "true", "limit": 200})
    items = data["artifacts"]
    episode_item = next(x for x in items if x["type"] == "episode" and x["episode_id"] == eid)
    assert episode_item["id"].startswith("ART-EP-")
    assert episode_item["project_id"] == pid
    assert episode_item["refine_url"]

    st, d = _call_tool(_tool("artifact.read", {"artifact_id": episode_item["id"]}))
    assert st == 200, d
    assert d["code"] == 0
    result = d["data"]["result"]
    assert result["type"] == "episode"
    assert result["payload"]["episode_id"] == eid


def test_ideation_mode_denies_write(temp_episode):
    pid, eid = temp_episode["pid"], temp_episode["episode_id"]
    key = "mode-key-" + uuid.uuid4().hex[:12]
    args = {"episode_id": eid, "duty": "企划模式不允许写入"}
    try:
        st, d = req("POST", "/api/v1/agent/mode", body={"project_id": pid, "mode": "ideation"})
        assert st == 200 and d["code"] == 0, d
        assert d["data"]["mode"] == "ideation"

        st, d = _call_tool(_tool("board.create_shot", args, key=key, pid=pid, eid=eid))
        assert st == 403 and d.get("code") == 4032, d
        assert d.get("data", {}).get("mode") == "ideation"
        assert len(ok("/api/v1/scriptboard/shots", query={"episode_id": eid})) == 0

        records = _audit("board.create_shot")
        assert any(r["status"] == "denied_mode" for r in records)
    finally:
        req("POST", "/api/v1/agent/mode", body={"project_id": pid, "mode": "production"})


def test_write_requires_key_and_confirmation_then_is_idempotent(temp_episode):
    eid, pid = temp_episode["episode_id"], temp_episode["pid"]
    before = ok("/api/v1/scriptboard/shots", query={"episode_id": eid})
    assert len(before) == 0

    st, d = _call_tool(_tool("board.create_shot", {"episode_id": eid, "duty": "缺少幂等键的镜"},
                            pid=pid, eid=eid))
    assert st == 400 and d.get("code") == 4001, d
    assert len(ok("/api/v1/scriptboard/shots", query={"episode_id": eid})) == 0

    key = "test-key-" + uuid.uuid4().hex[:12]
    args = {"episode_id": eid, "duty": "工具网关确认门自检镜", "duration_s": 3}
    st, d = _call_tool(_tool("board.create_shot", args, key=key))
    assert st == 202 and d.get("code") == 0, d
    pending = d["data"]
    assert pending["status"] == "approval_required" and pending["approval_token"]
    token = pending["approval_token"]
    listed = ok("/api/v1/agent/approvals",
                query={"status": "pending", "project_id": pid})["approvals"]
    assert any(a["approval_id"] == pending["approval_id"] for a in listed)
    assert len(ok("/api/v1/scriptboard/shots", query={"episode_id": eid})) == 0

    st, d = req("POST", f"/api/v1/agent/approvals/{token}", body={"decision": "reject"})
    assert st == 200 and d["code"] == 0, d
    assert d["data"]["status"] == "rejected"
    assert len(ok("/api/v1/scriptboard/shots", query={"episode_id": eid})) == 0

    key2 = "test-key-" + uuid.uuid4().hex[:12]
    st, d = _call_tool(_tool("board.create_shot", args, key=key2, pid=pid, eid=eid))
    assert st == 202, d
    approval_id = d["data"]["approval_id"]
    st, d = req("POST", f"/api/v1/agent/approvals/{approval_id}", body={"decision": "approve"})
    assert st == 200 and d["code"] == 0, d
    done = d["data"]
    assert done["status"] == "done" and done["result"]["id"].startswith("SHOT-")
    shot_id = done["result"]["id"]
    assert len(ok("/api/v1/scriptboard/shots", query={"episode_id": eid})) == 1

    # 重复审批与重复幂等键都只读回放，不再建第二颗镜。
    st, d = req("POST", f"/api/v1/agent/approvals/{approval_id}", body={"decision": "approve"})
    assert st == 200 and d["data"]["replayed"] is True, d
    st, d = _call_tool(_tool("board.create_shot", args, key=key2, pid=pid, eid=eid))
    assert st == 200 and d["data"]["status"] == "replayed", d
    assert len(ok("/api/v1/scriptboard/shots", query={"episode_id": eid})) == 1
    assert shot_id in [s["id"] for s in ok("/api/v1/scriptboard/shots", query={"episode_id": eid})]


def test_project_delete_tool_requires_approval_and_explicit_target():
    suffix = _suffix()
    pid = _data("POST", "/api/v1/projects", {"name": f"Agent删除自检-{suffix}"})["id"]
    eid = f"EP-DEL-{suffix}"
    _data("POST", f"/api/v1/projects/{pid}/episodes",
          {"episode_id": eid, "title": f"删除自检集-{suffix}"})
    try:
        def project_ids():
            return {p["id"] for p in ok("/api/v1/projects")}

        args = {"project_id": pid, "mode": "cascade"}
        st, d = _call_tool(_tool("project.delete", args, key="del-key-" + uuid.uuid4().hex[:12], pid=pid))
        assert st == 202 and d.get("code") == 0, d
        pending = d["data"]
        assert pending["status"] == "approval_required"
        assert pid in project_ids(), "审批前不得删除项目"

        # 拒绝必须无副作用。
        st, d = req("POST", f"/api/v1/agent/approvals/{pending['approval_id']}",
                    body={"decision": "reject"})
        assert st == 200 and d["code"] == 0, d
        assert pid in project_ids(), "拒绝审批后项目必须仍在"

        st, d = _call_tool(_tool("project.delete", args, key="del-key-" + uuid.uuid4().hex[:12], pid=pid))
        assert st == 202 and d.get("code") == 0, d
        approval_id = d["data"]["approval_id"]
        st, d = req("POST", f"/api/v1/agent/approvals/{approval_id}", body={"decision": "approve"})
        assert st == 200 and d["code"] == 0, d
        result = d["data"]["result"]
        assert result["project_id"] == pid and result["mode"] == "cascade", result
        assert eid in result["episodes"], result
        assert pid not in project_ids(), "审批通过后项目必须被删除"
        assert any(r["status"] in ("approval_pending", "executed", "approval_rejected")
                   for r in _audit("project.delete"))
    finally:
        try:
            req("DELETE", f"/api/v1/projects/{pid}", query={"mode": "cascade"})
        except Exception:
            pass


def test_character_create_tool_requires_approval_and_persists(temp_episode):
    pid = temp_episode["pid"]
    name = f"Agent 角色自检 {temp_episode['suffix']}"
    args = {
        "project_id": pid,
        "name": name,
        "identity": "潮汐邮局的夜班邮差",
        "hairstyle": "短发，海盐灰",
        "face": "窄脸，浅色瞳孔",
        "physique": "偏瘦，肩线松",
        "anchor_en": "short gray hair, pale eyes, slim build",
    }
    key = "char-key-" + uuid.uuid4().hex[:12]
    st, d = _call_tool(_tool("character.create", args, key=key, pid=pid))
    assert st == 202 and d.get("code") == 0, d
    pending = d["data"]
    assert pending["status"] == "approval_required" and pending["approval_id"]
    assert not [c for c in ok("/api/v1/characters", query={"project_id": pid}) if c.get("name") == name]

    st, d = req("POST", f"/api/v1/agent/approvals/{pending['approval_id']}", body={"decision": "approve"})
    assert st == 200 and d["code"] == 0, d
    done = d["data"]
    assert done["status"] == "done", done
    created = done["result"]
    assert created["id"].startswith("CHAR-") and created["name"] == name
    assert created["project_id"] == pid
    assert created.get("mode") == "created", created
    rows = ok("/api/v1/characters", query={"project_id": pid})
    assert any(c["id"] == created["id"] for c in rows), rows
    assert len([c for c in rows if c.get("name") == name]) == 1

    # 同项目同名再次保存必须更新原角色，不新增重复角色。
    args2 = dict(args, identity="潮汐邮局的夜班邮差，已核对第二版")
    key2 = "char-key-" + uuid.uuid4().hex[:12]
    st, d = _call_tool(_tool("character.create", args2, key=key2, pid=pid))
    assert st == 202 and d.get("code") == 0, d
    st, d = req("POST", f"/api/v1/agent/approvals/{d['data']['approval_id']}", body={"decision": "approve"})
    assert st == 200 and d["code"] == 0, d
    updated = d["data"]["result"]
    assert updated["id"] == created["id"], updated
    assert updated.get("mode") == "updated", updated
    assert updated["identity"] == args2["identity"], updated
    rows2 = ok("/api/v1/characters", query={"project_id": pid})
    assert len([c for c in rows2 if c.get("name") == name]) == 1, rows2
    assert len(rows2) == len(rows), "同名保存不应新增角色"
    try:
        req("DELETE", f"/api/v1/characters/{created['id']}")
    except Exception:
        pass


def test_agent_profile_is_lilune_without_permission_override():
    profile = ok("/api/v1/agent/profile")
    assert profile["source"] in ("default", "override")
    row = profile["profile"]
    assert row["name"] == "莉露恩"
    assert row["latin_name"] == "Lilune"
    assert row["short_name"] == "莉露"
    assert "成年" in row["appearance"] and "外冷内热" in row["personality"]
    assert row["role"] == "Atelier 艺术总监 / Agent"
    assert "工具权限" in row["system_prompt"] and "安全边界不因人格改变" in row["system_prompt"]


def test_story_confirm_does_not_double_count_same_pick():
    pick_id = "STORY-TEST-" + uuid.uuid4().hex[:8].upper()
    total0 = len(ok("/api/v1/story/list").get("confirmed", []))
    try:
        first = _data("POST", "/api/v1/story/confirm",
                      {"pick": {"id": pick_id, "logline": "自检方向"}})
        assert first["already_confirmed"] is False
        second = _data("POST", "/api/v1/story/confirm",
                       {"pick": {"id": pick_id, "logline": "自检方向"}})
        assert second["already_confirmed"] is True
        assert len(ok("/api/v1/story/list").get("confirmed", [])) == total0 + 1
    finally:
        try:
            req("DELETE", f"/api/v1/story/confirmed/{pick_id}")
        except Exception:
            pass


def test_confirm_to_episode_preserves_manual_screenplay(temp_episode):
    eid, pid = temp_episode["episode_id"], temp_episode["pid"]
    manual = "# 人工稿\n\nSC-001 外 · 雨夜 · 人工写下的正文\n"
    _data("PUT", f"/api/v1/scriptboard/screenplay/{eid}", {"screenplay_md": manual})
    pick_id = "STORY-TEST-" + uuid.uuid4().hex[:8].upper()
    try:
        got = _data("POST", "/api/v1/story/confirm-to-episode", {
            "pick": {"id": pick_id, "logline": "确认转集不应覆盖人工稿"},
            "episode_id": eid,
        })
        assert got["screenplay_wrote"] is False
        assert ok("/api/v1/scriptboard/screenplay/" + eid)["screenplay_md"] == manual
    finally:
        try:
            req("DELETE", f"/api/v1/story/confirmed/{pick_id}")
        except Exception:
            pass
