"""character 蓝图：原创角色设计（承接 CharacterMaker）。落盘 backend/data/character_db.json。
skill catalog说明：本会话仅有 openviking-memory（记忆库），与脚手架任务不匹配，未调用；用常规读写完成。
"""
from flask import Blueprint, request, jsonify
import uuid
import time
from ..auth.authz import can_access_project
from ..auth import is_admin
from ..services.disk_store import load, save
from ..services.character_prompts import build_slot_prompt, SLOT_CN

bp = Blueprint("character", __name__, url_prefix="/api/v1/characters")

SECTIONS = ["head", "half", "full"]
ATTIRES = ["base", "dressed"]
SLOTS = ["front", "side", "back"]
OUTFIT_CATS = ["headwear", "top", "bottom", "shoes"]
DIMS = ["hairstyle", "face", "physique", "identity", "anchor_en"]

_DB = load("character_db.json", {})
_CHARS = _DB.get("chars", {})
_ASSETS = {int(k): v for k, v in _DB.get("assets", {}).items()}
_SLOT_PROMPTS = {tuple(k.split("|")): v for k, v in _DB.get("slot_prompts", {}).items()}
_SLOT_SVGS = {tuple(k.split("|")): v for k, v in _DB.get("slot_svgs", {}).items()}
_OUTFITS = {int(k): v for k, v in _DB.get("outfits", {}).items()}
_OUTFIT_CATS_MAP = {tuple(k.split("|")): v for k, v in _DB.get("outfit_cats", {}).items()}
_DOCS = _DB.get("docs", {})
_VERSIONS = _DB.get("versions", {})
_SEQ = _DB.get("seq", {"asset": 1, "outfit": 1, "version": 1})

def _persist():
    save("character_db.json", {
        "chars": _CHARS,
        "assets": {str(k): v for k, v in _ASSETS.items()},
        "slot_prompts": {"|".join(k): v for k, v in _SLOT_PROMPTS.items()},
        "slot_svgs": {"|".join(k): v for k, v in _SLOT_SVGS.items()},
        "outfits": {str(k): v for k, v in _OUTFITS.items()},
        "outfit_cats": {"|".join(k): v for k, v in _OUTFIT_CATS_MAP.items()},
        "docs": _DOCS, "versions": _VERSIONS, "seq": _SEQ,
    })

def ok(data):
    return jsonify({"code": 0, "data": data})

def _now():
    return int(time.time() * 1000)

def _project_of(row):
    return str((row or {}).get("project_id") or "").strip()

def _clean_project_id(value):
    return str(value or "").strip()[:64]


def _project_ok(pid):
    if not pid:
        return bool(is_admin())
    return can_access_project(pid)


def _chars_for_user():
    return [c for c in _CHARS.values() if _project_ok(_project_of(c))]

@bp.post("")
def create():
    b = request.get_json(force=True) or {}
    pid = _clean_project_id(b.get("project_id"))
    if not _project_ok(pid):
        return jsonify({"code": 4030, "msg": "无权在该项目下创建角色"}), 403
    cid = "CHAR-" + uuid.uuid4().hex[:6].upper()
    _CHARS[cid] = {"id": cid, "name": b.get("name", "新角色"),
        "project_id": pid,
        "hairstyle": b.get("hairstyle", ""), "face": b.get("face", ""),
        "physique": b.get("physique", ""), "identity": b.get("identity", ""),
        "anchor_en": b.get("anchor_en", ""),
        "avatar_path": "", "created_at": _now(), "updated_at": _now()}
    _DOCS[cid] = {"doc_html": ""}
    _VERSIONS[cid] = []
    _persist()
    return ok(_CHARS[cid])


@bp.post("/upsert")
def upsert():
    """按项目 + 角色名保存：同名更新原角色，避免 Agent 反复保存产生重复角色。"""
    b = request.get_json(force=True) or {}
    pid = _clean_project_id(b.get("project_id"))
    name = str(b.get("name") or "").strip()
    if not pid or not name:
        return jsonify({"code": 4001, "msg": "project_id 与 name 必填"}), 400
    if not _project_ok(pid):
        return jsonify({"code": 4030, "msg": "无权在该项目下保存角色"}), 403

    key = name.casefold()
    existing = next(
        (c for c in _CHARS.values()
         if _project_of(c) == pid and str(c.get("name") or "").strip().casefold() == key),
        None,
    )
    if existing:
        existing["name"] = name
        for field in DIMS:
            if field in b:
                existing[field] = b[field]
        existing["updated_at"] = _now()
        _persist()
        return ok({**existing, "mode": "updated"})

    cid = "CHAR-" + uuid.uuid4().hex[:6].upper()
    _CHARS[cid] = {"id": cid, "name": name, "project_id": pid,
        "hairstyle": b.get("hairstyle", ""), "face": b.get("face", ""),
        "physique": b.get("physique", ""), "identity": b.get("identity", ""),
        "anchor_en": b.get("anchor_en", ""),
        "avatar_path": "", "created_at": _now(), "updated_at": _now()}
    _DOCS[cid] = {"doc_html": ""}
    _VERSIONS[cid] = []
    _persist()
    return ok({**_CHARS[cid], "mode": "created"})

@bp.get("")
def list_all():
    pid = _clean_project_id(request.args.get("project_id"))
    if pid and not _project_ok(pid):
        return jsonify({"code": 4040, "msg": "项目不存在"}), 404
    rows = list(_CHARS.values()) if not pid else [c for c in _CHARS.values() if _project_of(c) == pid]
    if not pid:
        rows = [c for c in rows if _project_ok(_project_of(c))]
    return ok(rows)

@bp.get("/gallery")
def gallery():
    """项目扉页/角色墙聚合：头像url+四维摘要+服装数+版本数+槽位提示词数。注意放 /<cid> 前。"""
    pid = _clean_project_id(request.args.get("project_id"))
    if pid and not _project_ok(pid):
        return jsonify({"code": 4040, "msg": "项目不存在"}), 404
    rows = []
    for c in _CHARS.values():
        if pid and _project_of(c) != pid:
            continue
        if not pid and not _project_ok(_project_of(c)):
            continue
        cid = c["id"]
        av = c.get("avatar_path", "")
        rows.append({
            "id": cid, "name": c.get("name", ""),
            "project_id": _project_of(c),
            "avatar_url": f"/api/images/{av}" if av else "",
            "hairstyle": c.get("hairstyle", ""), "face": c.get("face", ""),
            "physique": c.get("physique", ""), "identity": c.get("identity", ""),
            "outfits": sum(1 for o in _OUTFITS.values() if o.get("character_id") == cid),
            "versions": len(_VERSIONS.get(cid, [])),
            "slots": sum(1 for (cc, _k, _s) in _SLOT_PROMPTS if cc == cid),
            "updated_at": c.get("updated_at", 0),
        })
    rows.sort(key=lambda r: r["updated_at"], reverse=True)
    return ok(rows)

@bp.get("/<cid>")
def get_one(cid):
    return ok(_CHARS.get(cid, {}))

@bp.put("/<cid>")
def update_one(cid):
    b = request.get_json(force=True) or {}
    c = _CHARS.get(cid)
    if not c:
        return ok({})
    for k in ["name", "hairstyle", "face", "physique", "identity", "anchor_en"]:
        if k in b:
            c[k] = b[k]
    if "project_id" in b:
        new_pid = _clean_project_id(b.get("project_id"))
        if not _project_ok(new_pid):
            return jsonify({"code": 4030, "msg": "无权把角色移到该项目"}), 403
        c["project_id"] = new_pid
    c["updated_at"] = _now()
    _persist()
    return ok(c)

@bp.delete("/<cid>")
def delete_one(cid):
    """删角色：连带清掉它在各子表里的行（docs / versions / slot_prompts / slot_svgs / assets）。

    只 pop 主表的话，删完角色库里还挂着它的槽位提示词与版本记录，属于残渣。
    """
    existed = cid in _CHARS
    _CHARS.pop(cid, None)
    _DOCS.pop(cid, None)
    _VERSIONS.pop(cid, None)
    for k in [k for k in _SLOT_PROMPTS if k and k[0] == cid]:
        _SLOT_PROMPTS.pop(k, None)
    for k in [k for k in _SLOT_SVGS if k and k[0] == cid]:
        _SLOT_SVGS.pop(k, None)
    for aid in [aid for aid, a in _ASSETS.items() if (a or {}).get("character_id") == cid]:
        _ASSETS.pop(aid, None)
    _persist()
    return ok({"deleted": cid, "existed": existed})

@bp.delete("")
def delete_all():
    """清空角色库：角色、设定图、槽位提示词、文档、版本记录一起抹掉。

    单独删角色只清它自己的行；历史上删掉的角色会在子表里留下孤儿行
    （docs / versions / slot_prompts），要彻底干净就走这个口。
    """
    if not is_admin():
        return jsonify({"code": 4030, "msg": "只有管理员可以清空角色库"}), 403
    counts = {
        "chars": len(_CHARS),
        "assets": len(_ASSETS),
        "slot_prompts": len(_SLOT_PROMPTS),
        "slot_svgs": len(_SLOT_SVGS),
        "outfits": len(_OUTFITS),
        "outfit_cats": len(_OUTFIT_CATS_MAP),
        "docs": len(_DOCS),
        "versions": len(_VERSIONS),
    }
    _CHARS.clear()
    _ASSETS.clear()
    _SLOT_PROMPTS.clear()
    _SLOT_SVGS.clear()
    _OUTFITS.clear()
    _OUTFIT_CATS_MAP.clear()
    _DOCS.clear()
    _VERSIONS.clear()
    _persist()
    return ok({"cleared": counts})


def _kind(section, attire):
    return f"{section}_{attire}"

@bp.get("/<cid>/assets")
def list_assets(cid):
    return ok([a for a in _ASSETS.values() if a["character_id"] == cid])

@bp.post("/<cid>/assets")
def upsert_asset_meta(cid):
    b = request.get_json(force=True) or {}
    aid = _SEQ["asset"]; _SEQ["asset"] += 1
    row = {"id": aid, "character_id": cid, "kind": b.get("kind", "head_dressed"),
           "slot": b.get("slot", "front"), "path": b.get("path", ""),
           "url": b.get("url", ""), "note": b.get("note", ""),
           "created_at": _now(), "updated_at": _now()}
    _ASSETS[aid] = row
    _persist()
    return ok(row)

@bp.delete("/<cid>/assets/<int:aid>")
def delete_asset(cid, aid):
    _ASSETS.pop(aid, None)
    _persist()
    return ok({"deleted": aid})

@bp.delete("/<cid>/assets")
def clear_assets(cid):
    """清除槽位图（角色页「清除」按钮的图侧）：按 kind(+slot) 批量删。
    不传 slot → 清该 kind 的 front/side/back 三槽；kind、slot 都不传 → 清该角色全部槽位图。
    顺带删 uploads 里的真文件（只删 data/uploads 下的裸文件名，删不动不影响库内清除）。"""
    from pathlib import Path
    b = request.get_json(silent=True) or {}
    kind = str(b.get("kind") or request.args.get("kind") or "").strip()
    slot = str(b.get("slot") or request.args.get("slot") or "").strip()
    root = Path(__file__).resolve().parents[2] / "data" / "uploads"
    hit = []
    for aid, a in list(_ASSETS.items()):
        if a.get("character_id") != cid:
            continue
        if kind and a.get("kind") != kind:
            continue
        if slot and a.get("slot") != slot:
            continue
        hit.append(aid)
        name = str(a.get("path") or "")
        if name and "/" not in name and "\\" not in name:
            try:
                (root / name).unlink(missing_ok=True)
            except OSError:
                pass
        _ASSETS.pop(aid, None)
    if hit:
        _persist()
    return ok({"cleared": len(hit), "kind": kind, "slot": slot})

@bp.post("/<cid>/avatar/from-asset")
def avatar_from_asset(cid):
    b = request.get_json(force=True) or {}
    c = _CHARS.get(cid, {})
    c["avatar_path"] = str(b.get("asset_id", ""))
    _persist()
    return ok({"avatar_path": c.get("avatar_path", "")})

@bp.get("/<cid>/slot-prompts")
def list_slot_prompts(cid):
    return ok([{"kind": k, "slot": s, "prompt": p} for (cc, k, s), p in _SLOT_PROMPTS.items() if cc == cid])

@bp.put("/<cid>/slot-prompts")
def set_slot_prompt(cid):
    b = request.get_json(force=True) or {}
    _SLOT_PROMPTS[(cid, b.get("kind", ""), b.get("slot", ""))] = b.get("prompt", "")
    _persist()
    return ok({"kind": b.get("kind"), "slot": b.get("slot"), "prompt": b.get("prompt")})

@bp.delete("/<cid>/slot-prompts")
def clear_slot_prompts(cid):
    """清除槽位提示词（角色页「清空」按钮）：{kind, slot, which=both|cn|en}。
    不传 slot → 清该组的 front/side/back；不传 kind → 清该角色全部槽位提示词。
    `front` 与 `front_cn` 视为同一槽（cn 是英文槽 +_cn 后缀）。"""
    b = request.get_json(silent=True) or {}
    kind = str(b.get("kind") or request.args.get("kind") or "").strip()
    slot = str(b.get("slot") or request.args.get("slot") or "").strip()
    which = str(b.get("which") or request.args.get("which") or "both").strip().lower()
    if which not in ("both", "cn", "en"):
        which = "both"
    base = slot[:-3] if slot.endswith("_cn") else slot
    hit = []
    for key in list(_SLOT_PROMPTS):
        parts = list(key) if isinstance(key, (tuple, list)) else str(key).split("|")
        if len(parts) != 3:  # 脏键不动它
            continue
        c0, k0, s0 = parts[0], parts[1], str(parts[2])
        if c0 != cid:
            continue
        if kind and k0 != kind:
            continue
        s_base = s0[:-3] if s0.endswith("_cn") else s0
        if base and s_base != base:
            continue
        is_cn = s0.endswith("_cn")
        if which == "cn" and not is_cn:
            continue
        if which == "en" and is_cn:
            continue
        hit.append(key)
    for key in hit:
        _SLOT_PROMPTS.pop(key, None)
    if hit:
        _persist()
    return ok({"cleared": len(hit), "kind": kind, "slot": base, "which": which})

# SLOT_CN 见 services/character_prompts（唯一真源，此处保留导入名兼容）


@bp.post("/<cid>/slot-prompts/generate")
def gen_slot_prompt(cid):
    """槽位提示词：按目标出图引擎出稿（novelai=tag 轨 / tsubaki3=五槽自然语言 / seedream=用途+连贯描述）。
    不传 engine 时保持默认行为。craft 归 skills/creation/creation-image-prompt/references/models/production-models.md。"""
    b = request.get_json(force=True) or {}
    kind, slot = b.get("kind", ""), b.get("slot", "")
    engine = (b.get("engine") or "").strip()
    c = _CHARS.get(cid, {})
    prompt = build_slot_prompt(c, kind, slot, engine)
    _SLOT_PROMPTS[(cid, kind, slot)] = prompt
    _persist()
    return ok({"kind": kind, "slot": slot, "prompt": prompt, "mocked": True, "engine": engine or "default"})

@bp.get("/<cid>/slot-svgs")
def list_slot_svgs(cid):
    return ok([{"kind": k, "slot": s, "svg": v} for (cc, k, s), v in _SLOT_SVGS.items() if cc == cid])

@bp.post("/<cid>/slot-svg/generate")
def gen_slot_svg(cid):
    b = request.get_json(force=True) or {}
    kind, slot = b.get("kind", ""), b.get("slot", "")
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="300" height="400">'
           f'<rect width="300" height="400" fill="#f7f7f7"/>'
           f'<text x="20" y="200" font-size="16">{cid} {kind}/{slot}</text></svg>')
    _SLOT_SVGS[(cid, kind, slot)] = svg
    _persist()
    return ok({"kind": kind, "slot": slot, "svg": svg, "mocked": True})

@bp.get("/constants")
def constants():
    return ok({"sections": SECTIONS, "attires": ATTIRES, "slots": SLOTS,
               "outfit_categories": OUTFIT_CATS, "dims": DIMS})

@bp.get("/<cid>/outfits")
def list_outfits(cid):
    return ok([o for o in _OUTFITS.values() if o["character_id"] == cid])

@bp.post("/<cid>/outfits")
def create_outfit(cid):
    b = request.get_json(force=True) or {}
    oid = _SEQ["outfit"]; _SEQ["outfit"] += 1
    row = {"id": oid, "character_id": cid, "name": b.get("name", "新服装"),
           "description": b.get("description", ""), "category": b.get("category", "top"),
           "cover_asset_id": None, "cover_path": "", "is_active": 0,
           "created_at": _now(), "updated_at": _now()}
    _OUTFITS[oid] = row
    _persist()
    return ok(row)

@bp.put("/<cid>/outfits/<int:oid>")
def update_outfit(cid, oid):
    b = request.get_json(force=True) or {}
    o = _OUTFITS.get(oid, {})
    for k in ["name", "description", "category", "cover_asset_id"]:
        if k in b:
            o[k] = b[k]
    o["updated_at"] = _now()
    _persist()
    return ok(o)

@bp.delete("/<cid>/outfits/<int:oid>")
def delete_outfit(cid, oid):
    _OUTFITS.pop(oid, None)
    _persist()
    return ok({"deleted": oid})

@bp.post("/<cid>/outfits/<int:oid>/activate")
def activate_outfit(cid, oid):
    for o in _OUTFITS.values():
        if o["character_id"] == cid:
            o["is_active"] = 1 if o["id"] == oid else 0
    _persist()
    return ok(_OUTFITS.get(oid, {}))

@bp.get("/<cid>/outfit-categories")
def list_cats(cid):
    return ok([{"category": c, "description": _OUTFIT_CATS_MAP.get((cid, c), "")} for c in OUTFIT_CATS])

@bp.put("/<cid>/outfit-categories")
def save_cat(cid):
    b = request.get_json(force=True) or {}
    _OUTFIT_CATS_MAP[(cid, b.get("category", ""))] = b.get("description", "")
    _persist()
    return ok({"category": b.get("category"), "description": b.get("description")})

@bp.get("/<cid>/doc")
def get_doc(cid):
    return ok(_DOCS.get(cid, {"doc_html": ""}))

@bp.put("/<cid>/doc")
def save_doc(cid):
    b = request.get_json(force=True) or {}
    _DOCS[cid] = {"doc_html": b.get("doc_html", "")}
    _persist()
    return ok(_DOCS[cid])

@bp.post("/<cid>/iterate")
def iterate(cid):
    b = request.get_json(force=True) or {}
    dim, ins = b.get("dimension", "identity"), b.get("instruction", "")
    c = _CHARS.get(cid, {})
    if dim in c and ins:
        c[dim] = (c.get(dim, "") + "；" + ins).strip("；")
    vno = _SEQ["version"]; _SEQ["version"] += 1
    v = {"id": vno, "version_no": vno, "dimension": dim, "instruction": ins,
         "note": "本地规则迭代", "frozen": 0, "created_at": _now(), "snapshot": dict(c)}
    _VERSIONS.setdefault(cid, []).append(v)
    _persist()
    return ok({"character": c, "version_no": vno, "changed": True,
               "issues": [], "checks": [], "dimension": dim, "mocked": True})

@bp.get("/<cid>/versions")
def list_versions(cid):
    return ok(_VERSIONS.get(cid, []))

@bp.post("/<cid>/rollback")
def rollback(cid):
    b = request.get_json(force=True) or {}
    vid = b.get("version_id")
    for v in _VERSIONS.get(cid, []):
        if v["id"] == vid:
            _CHARS[cid] = dict(v["snapshot"])
            _persist()
            return ok({"character": _CHARS[cid], "version_no": v["version_no"]})
    return ok({"character": _CHARS.get(cid, {})})

@bp.post("/<cid>/snapshot")
def snapshot(cid):
    """给当前设定打一版快照（用于「清空」前的保底），rollback 可原样恢复。"""
    c = _CHARS.get(cid)
    if not c:
        return ok({"version_no": 0, "skipped": True})
    # 四维本来就空就别留垃圾快照（否则版本表会堆一串没内容的「清空前快照」）
    if not any(str(c.get(k, "") or "").strip() for k in DIMS):
        return ok({"version_no": 0, "skipped": True})
    vno = _SEQ["version"]; _SEQ["version"] += 1
    v = {"id": vno, "version_no": vno, "dimension": "all", "instruction": "清空前快照",
         "note": "清空前快照", "frozen": 1, "created_at": _now(), "snapshot": dict(c)}
    _VERSIONS.setdefault(cid, []).append(v)
    _persist()
    return ok({"version_no": vno, "total": len(_VERSIONS[cid])})


@bp.post("/<cid>/freeze")
def freeze(cid):
    vs = _VERSIONS.get(cid, [])
    if vs:
        vs[-1]["frozen"] = 1
    _persist()
    return ok({"frozen": True, "total": len(vs)})

@bp.get("/<cid>/pack")
def pack(cid):
    c = _CHARS.get(cid, {})
    return ok({"pack": c, "markdown": f"# {c.get('name','')} 设定\n\n" + "\n".join(
        [f"- {k}: {c.get(k,'')}" for k in DIMS]),
        "prompts": [{"kind": k, "slot": s, "prompt": p}
            for (cc, k, s), p in _SLOT_PROMPTS.items() if cc == cid]})

def _uploads_file(name):
    """uploads 裸文件名 → 真路径。只认 basename，防目录穿越。"""
    from pathlib import Path
    name = str(name or "").strip()
    if not name or "/" in name or "\\" in name:
        return None
    path = Path(__file__).resolve().parents[2] / "data" / "uploads" / name
    return path if path.is_file() else None


def _vision_source(cid, body):
    """读图源：显式 image/path → avatar → 最新槽位图。返回 (path, name)。"""
    name = str(body.get("image") or body.get("path") or "").strip()
    if not name:
        name = str((_CHARS.get(cid) or {}).get("avatar_path") or "")
    if not name:
        rows = [a for a in _ASSETS.values()
                if a.get("character_id") == cid and a.get("path")]
        rows.sort(key=lambda a: (a.get("updated_at") or 0, a.get("id") or 0), reverse=True)
        name = str(rows[0].get("path") if rows else "")
    return _uploads_file(name), name


def _palette_from_file(path, limit=6):
    """主色：ffmpeg 缩到 12x12 取 rgb24，再按 32 级量化聚类。不依赖 Pillow。"""
    import collections
    import subprocess
    try:
        proc = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", str(path),
             "-vf", "scale=12:12:flags=area", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
            capture_output=True, timeout=20)
        raw = proc.stdout or b""
    except Exception:
        return []
    if len(raw) < 3:
        return []
    counts = collections.Counter()
    for i in range(0, len(raw) - 2, 3):
        counts[(raw[i] // 32, raw[i + 1] // 32, raw[i + 2] // 32)] += 1
    total = sum(counts.values()) or 1
    out, seen = [], set()
    for (qr, qg, qb), n in counts.most_common(limit * 3):
        rgb = (min(qr * 32 + 16, 255), min(qg * 32 + 16, 255), min(qb * 32 + 16, 255))
        hexv = "#%02X%02X%02X" % rgb
        if hexv in seen:
            continue
        seen.add(hexv)
        out.append({"hex": hexv, "pct": round(n / total * 100, 1)})
        if len(out) >= limit:
            break
    return out


def _data_url(path):
    """图 → data URL。超 1.5MB 先用 ffmpeg 缩到长边 1280 的 JPEG（设定图动辄几 MB，
    VLM 看 1280 足够，还省 token）；ffmpeg 失败且原图超 6MB 才报错。"""
    import base64
    import mimetypes
    import subprocess
    import tempfile
    raw = path.read_bytes()
    if len(raw) > 1_500_000:
        try:
            with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
                out = tmp.name
            proc = subprocess.run(
                ["ffmpeg", "-v", "error", "-y", "-i", str(path),
                 "-vf", "scale='min(1280,iw)':-2", "-q:v", "4", out],
                capture_output=True, timeout=30)
            from pathlib import Path
            small = Path(out)
            if proc.returncode == 0 and small.is_file() and small.stat().st_size:
                raw = small.read_bytes()
                small.unlink(missing_ok=True)
                return "data:image/jpeg;base64," + base64.b64encode(raw).decode()
            small.unlink(missing_ok=True)
        except Exception:
            pass
    if len(raw) > 6_000_000:
        raise ValueError("图超过 6MB 且压缩失败：先手动压缩再读图")
    mime = mimetypes.guess_type(str(path))[0] or "image/png"
    return "data:%s;base64,%s" % (mime, base64.b64encode(raw).decode())


_VISION_PROMPT = """看图分析这张原创角色设定图，只输出一个 JSON 对象，不要 markdown、不要解释：
{"silhouette": "剪影与体型轮廓", "hairstyle": "发型：长度/发色/刘海/发饰", "outfit": "服装：款式/主色/材质/配饰", "materials": "材质与做工线索", "composition": "构图与光位", "palette": ["#RRGGBB"], "suggestions": "三条可直接补进设定的建议"}
要求：中文；只写画面里看得到的，不编设定；palette 给 4-8 个主色 hex；suggestions 用分号分隔三条。"""


def _vision_json(txt):
    import json
    import re
    m = re.search(r"\{.*\}", txt or "", re.S)
    if not m:
        raise ValueError("VLM 没有返回 JSON")
    return json.loads(m.group(0))


@bp.post("/<cid>/vision")
def vision(cid):
    """读图分析：VLM 出剪影/发型/服装/材质/构图/建议，ffmpeg 同时取主色板。

    VLM 不可用（没配模型/key）时只回色板并带 warning，不假装分析成功。
    """
    if cid not in _CHARS:
        return jsonify({"code": 4004, "msg": "角色不存在"}), 404
    b = request.get_json(force=True, silent=True) or {}
    path, name = _vision_source(cid, b)
    if path is None:
        return jsonify({"code": 4001, "msg": "角色还没有设定图：先上传 avatar 或任一槽位图"}), 400
    result = {"image": name, "silhouette": "", "hairstyle": "", "outfit": "",
              "materials": "", "composition": "", "suggestions": "",
              "palette": _palette_from_file(path), "engine": "palette", "warning": ""}
    try:
        from ..services.llm_opencode import vlm_chat
        data = _vision_json(vlm_chat(_VISION_PROMPT, [_data_url(path)]))
        for key in ("silhouette", "hairstyle", "outfit", "materials", "composition", "suggestions"):
            result[key] = str(data.get(key) or "")[:400]
        hexes = [str(x).upper() for x in (data.get("palette") or [])
                 if isinstance(x, str) and x.startswith("#") and len(x) == 7]
        if hexes:
            known = {c["hex"].upper() for c in result["palette"]}
            for h in hexes[:8]:
                if h not in known:
                    result["palette"].append({"hex": h, "pct": 0.0})
                    known.add(h)
        result["engine"] = "vlm"
    except Exception as e:
        result["warning"] = str(e)[:220] or "VLM 未启用"
    result["at"] = _now()
    _CHARS[cid]["vision"] = result
    _persist()
    return ok(result)

@bp.post("/<cid>/avatar")
def upload_avatar(cid):
    from pathlib import Path
    import uuid as _uuid
    f = request.files.get("file")
    if not f:
        return jsonify({"code": 4001, "msg": "no file"}), 400
    root = Path(__file__).resolve().parents[2] / "data" / "uploads"
    root.mkdir(parents=True, exist_ok=True)
    name = _uuid.uuid4().hex + (Path(f.filename or "").suffix[:10] or ".png")
    f.save(root / name)
    if cid in _CHARS:
        _CHARS[cid]["avatar_path"] = name
        _persist()
    return ok({"path": name, "url": f"/api/images/{name}"})

def add_asset_from_upload(character_id, kind, slot, filename, note=""):
    """把 data/uploads 里的画布成图复制一份并登记成角色槽位资产。

    复制而不是共用文件：角色页清除资产时不会把画布节点正在显示的图一起删掉。
    画布“保存到资产”显式调用；生成动作不会走这里。
    """
    from pathlib import Path
    import shutil

    cid = str(character_id or "").strip()
    if cid not in _CHARS:
        raise KeyError(cid)
    name = str(filename or "").strip()
    if not name or "/" in name or "\\" in name:
        raise ValueError("bad filename")
    root = Path(__file__).resolve().parents[2] / "data" / "uploads"
    src = root / name
    if not src.is_file():
        raise ValueError("source missing")
    copy_name = uuid.uuid4().hex + (Path(name).suffix[:10] or ".png")
    shutil.copyfile(src, root / copy_name)
    aid = _SEQ["asset"]
    _SEQ["asset"] += 1
    row = {"id": aid, "character_id": cid, "kind": str(kind or "head_dressed"),
           "slot": str(slot or "front"), "path": copy_name,
           "url": f"/api/images/{copy_name}", "note": str(note or "")[:200],
           "created_at": _now(), "updated_at": _now()}
    _ASSETS[aid] = row
    _persist()
    return row


@bp.post("/<cid>/assets/file")
def upload_asset_file(cid):
    from pathlib import Path
    import uuid as _uuid
    f = request.files.get("file")
    kind = request.form.get("kind", "head_dressed")
    slot = request.form.get("slot", "front")
    if not f:
        return jsonify({"code": 4001, "msg": "no file"}), 400
    root = Path(__file__).resolve().parents[2] / "data" / "uploads"
    root.mkdir(parents=True, exist_ok=True)
    name = _uuid.uuid4().hex + (Path(f.filename or "").suffix[:10] or ".png")
    f.save(root / name)
    aid = _SEQ["asset"]; _SEQ["asset"] += 1
    row = {"id": aid, "character_id": cid, "kind": kind, "slot": slot,
           "path": name, "url": f"/api/images/{name}", "note": "",
           "created_at": _now(), "updated_at": _now()}
    _ASSETS[aid] = row
    _persist()
    return ok(row)
