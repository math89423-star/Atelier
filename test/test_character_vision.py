"""/vision 不再是占位：无图回 400；上传 1x1 PNG 后至少算出色板，VLM 可用才出描述。"""
import base64
import urllib.request
import uuid

from conftest import BASE, req

# 1x1 红色 PNG
PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")


def _upload_avatar(cid):
    boundary = "----suli" + uuid.uuid4().hex
    body = (
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="file"; filename="avatar.png"\r\n'
        "Content-Type: image/png\r\n\r\n"
    ).encode() + PNG + f"\r\n--{boundary}--\r\n".encode()
    r = urllib.request.Request(
        BASE + f"/api/v1/characters/{cid}/avatar", data=body, method="POST",
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    with urllib.request.urlopen(r, timeout=60) as resp:
        return resp.status


def test_character_vision_palette():
    cid = None
    try:
        cid = req("POST", "/api/v1/characters", body={"name": "读图自检"})[1]["data"]["id"]
        st, d = req("POST", f"/api/v1/characters/{cid}/vision", body={})
        assert st == 400 and d.get("code") == 4001, d

        assert _upload_avatar(cid) == 200
        st, d = req("POST", f"/api/v1/characters/{cid}/vision", body={}, timeout=120)
        assert st == 200 and d.get("code") == 0, d
        out = d["data"]
        assert out["engine"] in ("vlm", "palette"), out
        assert isinstance(out["palette"], list) and out["palette"], out
        for c in out["palette"]:
            assert c["hex"].startswith("#") and len(c["hex"]) == 7, c
        if out["engine"] == "palette":
            assert out["warning"], out
    finally:
        if cid:
            try:
                req("DELETE", f"/api/v1/characters/{cid}", timeout=30)
            except Exception:
                pass
