"""首尾帧分流：临时集/镜 → LLM 生成起止 → 首尾帧提示词必须不同文 → 手工编辑净化 → 清理。"""
import uuid

from conftest import req


def _data(method, path, body=None, query=None, timeout=180):
    st, d = req(method, path, body=body, query=query, timeout=timeout)
    assert st == 200, f"{method} {path} http={st} {str(d)[:300]}"
    assert d.get("code") == 0, f"{method} {path} code={d.get('code')} msg={d.get('msg')}"
    return d["data"]


def test_boundary_generate_and_frame_split():
    suffix = uuid.uuid4().hex[:6].upper()
    pid = None
    try:
        proj = _data("POST", "/api/v1/projects", {"name": f"起止自检-{suffix}"})
        pid = proj["id"]
        eid = f"EP-BND-{suffix}"
        _data("POST", f"/api/v1/projects/{pid}/episodes", {"episode_id": eid, "title": "起止自检集"})
        shot = _data("POST", "/api/v1/scriptboard/shots",
                     {"episode_id": eid,
                      "duty": "雨夜便利店门口，女店员把透明伞递给躲雨的流浪猫，猫迟疑靠近",
                      "duty_en": "Rainy night convenience store entrance, a girl offers a transparent umbrella to a stray cat",
                      "sound": "", "duration_s": 5, "gen_mode": "i2v-first-last",
                      "camera": {"crop": "medium", "movement": "固定"}})
        sid = shot["id"]

        # 未写起止时：首尾帧同文（基线）
        asm0 = _data("POST", f"/api/v1/director/prompts/assemble-episode/{eid}", {})
        p0 = asm0["prompts"][0]
        assert p0["frames"]["first"]["assembled_en"] == p0["frames"]["last"]["assembled_en"]

        # LLM 生成起止状态
        gen = _data("POST", f"/api/v1/scriptboard/shots/{sid}/boundary/generate")
        assert gen["engine"] == "llm", gen
        sb, eb = gen["start_boundary"], gen["end_boundary"]
        assert sb.get("duty_en") and eb.get("duty_en"), gen
        assert sb["duty_en"] != eb["duty_en"], f"起止英文不应同文: {sb} / {eb}"

        # 分流生效：首尾帧提示词必须不同
        asm1 = _data("POST", f"/api/v1/director/prompts/assemble-episode/{eid}", {})
        p1 = asm1["prompts"][0]
        assert p1["frames"]["first"]["assembled_en"] != p1["frames"]["last"]["assembled_en"], "首尾帧仍同文"

        # 手工编辑：CJK 混入英文要被净化，字段长度收口
        upd = _data("PUT", f"/api/v1/scriptboard/shots/{sid}",
                    {"start_boundary": {"duty": "起始中文", "duty_en": "girl 递伞 crouching", "scene_en": "neon 雨夜"},
                     "end_boundary": {"duty": "结束中文", "duty_en": "cat grips umbrella handle", "scene_en": "rain curtain"}})
        assert upd["start_boundary"]["duty_en"] == "girl crouching", upd["start_boundary"]
        assert upd["start_boundary"]["scene_en"] == "neon", upd["start_boundary"]
        assert upd["end_boundary"]["duty_en"] == "cat grips umbrella handle"

        # 读回一致
        rows = _data("GET", "/api/v1/scriptboard/shots", query={"episode_id": eid})
        me = next(s for s in rows if s["id"] == sid)
        assert me["start_boundary"]["duty"] == "起始中文" and me["end_boundary"]["duty_en"] == "cat grips umbrella handle"
    finally:
        if pid:
            req("DELETE", f"/api/v1/projects/{pid}", query={"mode": "cascade"}, timeout=60)