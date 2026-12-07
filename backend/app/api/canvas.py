# backend/app/api/canvas.py
"""自由画布：Atelier 的产品层，节点是素材，不是算子。生成交给 L-Port。"""
from __future__ import annotations

import os
import random
import time
import uuid
from pathlib import Path

from flask import Blueprint, jsonify, request

from ..services.disk_store import load, save
from ..services import lport_canvas

bp = Blueprint("canvas", __name__, url_prefix="/api/v1/canvas")

STORE = "canvases.json"
UPLOADS = Path(__file__).resolve().parents[2] / "data" / "uploads"
MAX_NODES = 300
MAX_TEXT = 20000
NODE_TYPES = {"text", "image", "page"}
STATUS = {"idle", "queued", "running", "done", "error"}
ASSET_KINDS = {
    "head_base", "head_dressed",
    "half_base", "half_dressed",
    "full_base", "full_dressed",
}
ASSET_SLOTS = {"front", "side", "back"}


def _now():
    return int(time.time() * 1000)


def _db():
    data = load(STORE, {"canvases": []})
    if not isinstance(data, dict) or not isinstance(data.get("canvases"), list):
        data = {"canvases": []}
    return data


def _save(db):
    save(STORE, db)


def _find(db, cid):
    return next((c for c in db["canvases"] if c.get("id") == cid), None)


def _new_canvas(name):
    now = _now()
    return {
        "id": "CV-" + uuid.uuid4().hex[:12],
        "name": str(name or "").strip()[:80] or "未命名画布",
        "nodes": [],
        "edges": [],
        "viewport": {"x": 40, "y": 40, "scale": 1},
        "created_at": now,
        "updated_at": now,
    }


def _clean_node(raw):
    if not isinstance(raw, dict):
        return None
    nid = str(raw.get("id") or "").strip()
    ntype = str(raw.get("type") or "").strip()
    if not nid or ntype not in NODE_TYPES:
        return None
    try:
        x = float(raw.get("x") or 0)
        y = float(raw.get("y") or 0)
        w = float(raw.get("w") or (300 if ntype == "text" else 360))
        h = float(raw.get("h") or (220 if ntype == "text" else 460))
    except (TypeError, ValueError):
        return None
    status = str(raw.get("status") or "idle")
    node = {
        "id": nid[:64],
        "type": ntype,
        "x": round(x, 2),
        "y": round(y, 2),
        "w": max(180.0, min(w, 900.0)),
        "h": max(120.0, min(h, 900.0)),
        "status": status if status in STATUS else "idle",
        "task_id": str(raw.get("task_id") or "")[:64],
        "result_task_id": str(raw.get("result_task_id") or "")[:64],
        "asset": str(raw.get("asset") or "")[:200],
        "url": str(raw.get("url") or "")[:400],
        "error": str(raw.get("error") or "")[:500],
        "saved": bool(raw.get("saved")),
    }
    saved_to = raw.get("saved_to") if isinstance(raw.get("saved_to"), dict) else {}
    if saved_to:
        try:
            asset_id = int(saved_to.get("asset_id") or 0)
        except (TypeError, ValueError):
            asset_id = 0
        node["saved_to"] = {
            "character_id": str(saved_to.get("character_id") or "")[:64],
            "character_name": str(saved_to.get("character_name") or "")[:80],
            "kind": str(saved_to.get("kind") or "")[:40],
            "slot": str(saved_to.get("slot") or "")[:40],
            "asset_id": asset_id,
        }
    if ntype == "text":
        node["text"] = str(raw.get("text") or "")[:MAX_TEXT]
    elif ntype == "page":
        # 版面页节点：内嵌一份整页版面（多边形分格），和漫画版面同一套结构。
        from .art import _norm_comic_layout
        layout = _norm_comic_layout(raw.get("layout"), "")
        layout.pop("project_id", None)
        layout.pop("updated_at", None)
        node["layout"] = layout
    else:
        node["prompt"] = str(raw.get("prompt") or "")[:MAX_TEXT]
        node["negative"] = str(raw.get("negative") or "")[:4000]
        params = raw.get("params") if isinstance(raw.get("params"), dict) else {}
        node["params"] = {
            "width": int(params.get("width") or 1024),
            "height": int(params.get("height") or 1024),
            "steps": int(params.get("steps") or 28),
            "cfg": float(params.get("cfg") or 6),
            "seed": int(params.get("seed") or -1),
        }
    return node


def _clean_edges(raw, nodes):
    ids = {n["id"] for n in nodes}
    out, seen = [], set()
    if not isinstance(raw, list):
        return out
    for e in raw[:600]:
        if not isinstance(e, dict):
            continue
        frm, to = str(e.get("from") or ""), str(e.get("to") or "")
        if frm not in ids or to not in ids or frm == to:
            continue
        key = (frm, to)
        if key in seen:
            continue
        seen.add(key)
        out.append(
            {
                "id": str(e.get("id") or ("E-" + uuid.uuid4().hex[:8]))[:64],
                "from": frm,
                "to": to,
            }
        )
    return out


def _summary(c):
    nodes = c.get("nodes") or []
    cover = next((n.get("url") for n in nodes if n.get("type") == "image" and n.get("url")), "")
    return {
        "id": c.get("id"),
        "name": c.get("name") or "未命名画布",
        "node_count": len(nodes),
        "cover": cover,
        "created_at": c.get("created_at") or 0,
        "updated_at": c.get("updated_at") or 0,
    }


@bp.get("")
@bp.get("/")
def list_canvases():
    db = _db()
    rows = [_summary(c) for c in db["canvases"]]
    rows.sort(key=lambda x: x.get("updated_at") or 0, reverse=True)
    return jsonify({"code": 0, "data": {"canvases": rows}})


@bp.post("")
@bp.post("/")
def create_canvas():
    body = request.get_json(force=True, silent=True) or {}
    db = _db()
    c = _new_canvas(body.get("name"))
    db["canvases"].append(c)
    _save(db)
    return jsonify({"code": 0, "data": {"canvas": c}})


@bp.get("/<cid>")
def get_canvas(cid):
    c = _find(_db(), cid)
    if not c:
        return jsonify({"code": 4040, "msg": "画布不存在"}), 404
    return jsonify({"code": 0, "data": {"canvas": c}})


@bp.put("/<cid>")
def save_canvas(cid):
    body = request.get_json(force=True, silent=True) or {}
    db = _db()
    c = _find(db, cid)
    if not c:
        return jsonify({"code": 4040, "msg": "画布不存在"}), 404
    if "name" in body:
        name = str(body.get("name") or "").strip()[:80]
        if name:
            c["name"] = name
    nodes = []
    for raw in (body.get("nodes") or [])[:MAX_NODES]:
        clean = _clean_node(raw)
        if clean:
            nodes.append(clean)
    c["nodes"] = nodes
    c["edges"] = _clean_edges(body.get("edges"), nodes)
    vp = body.get("viewport") if isinstance(body.get("viewport"), dict) else {}
    try:
        c["viewport"] = {
            "x": round(float(vp.get("x") or 0), 2),
            "y": round(float(vp.get("y") or 0), 2),
            "scale": max(0.2, min(float(vp.get("scale") or 1), 2.5)),
        }
    except (TypeError, ValueError):
        pass
    c["updated_at"] = _now()
    _save(db)
    return jsonify({"code": 0, "data": {"canvas": c, "saved_at": c["updated_at"]}})


@bp.delete("/<cid>")
def delete_canvas(cid):
    db = _db()
    before = len(db["canvases"])
    db["canvases"] = [c for c in db["canvases"] if c.get("id") != cid]
    if len(db["canvases"]) == before:
        return jsonify({"code": 4040, "msg": "画布不存在"}), 404
    _save(db)
    return jsonify({"code": 0, "data": {"deleted": True}})


@bp.post("/<cid>/generate")
def generate(cid):
    body = request.get_json(force=True, silent=True) or {}
    db = _db()
    c = _find(db, cid)
    if not c:
        return jsonify({"code": 4040, "msg": "画布不存在"}), 404
    nid = str(body.get("node_id") or "").strip()
    node = next((n for n in c.get("nodes") or [] if n.get("id") == nid), None)
    if not node or node.get("type") != "image":
        return jsonify({"code": 4001, "msg": "节点不存在或不是图片节点"}), 400
    prompt = str(body.get("prompt") or "").strip()
    if not prompt:
        return jsonify({"code": 4002, "msg": "提示词为空"}), 400
    node["prompt"] = prompt[:MAX_TEXT]
    node["negative"] = str(body.get("negative_prompt") or "")[:4000]
    params = body.get("params") if isinstance(body.get("params"), dict) else {}
    try:
        seed = int(params.get("seed", -1))
    except (TypeError, ValueError):
        seed = -1
    # ComfyUI 新版 KSampler 要求 seed >= 0；-1 表示每次随机，这里落地成真实种子，便于复现。
    if seed < 0:
        seed = random.randint(0, 2**31 - 1)
    node["params"] = {
        "width": int(params.get("width") or 1024),
        "height": int(params.get("height") or 1024),
        "steps": int(params.get("steps") or 28),
        "cfg": float(params.get("cfg") or 6),
        "seed": seed,
    }
    try:
        task = lport_canvas.submit(
            prompt=prompt,
            negative=node["negative"],
            width=node["params"]["width"],
            height=node["params"]["height"],
            steps=node["params"]["steps"],
            cfg=node["params"]["cfg"],
            seed=node["params"]["seed"],
        )
    except lport_canvas.LPortCanvasError as exc:
        node["status"], node["error"] = "error", str(exc)[:500]
        c["updated_at"] = _now()
        _save(db)
        return jsonify({"code": 5020, "msg": str(exc)[:500]}), 502
    node["task_id"] = task["task_id"]
    node["status"] = "queued"
    node["error"] = ""
    c["updated_at"] = _now()
    _save(db)
    return jsonify(
        {"code": 0, "data": {"task_id": task["task_id"], "status": node["status"]}}
    )


def _save_image(raw, task_id):
    suffix = ".png"
    if raw[:8] == b"\x89PNG\r\n\x1a\n":
        suffix = ".png"
    elif raw[:3] == b"\xff\xd8\xff":
        suffix = ".jpg"
    elif raw[:4] == b"RIFF":
        suffix = ".webp"
    name = "canvas_%s_%s%s" % (time.strftime("%Y%m%d%H%M%S"), str(task_id)[:8], suffix)
    UPLOADS.mkdir(parents=True, exist_ok=True)
    path = UPLOADS / name
    path.write_bytes(raw)
    try:
        os.chmod(path, 0o644)
    except OSError:
        pass
    return name


def _prune_candidate(db, name):
    """删掉上一张未保存的候选图；只碰 canvas_ 前缀，且确认没有别的节点/角色资产引用。"""
    if not name or not name.startswith("canvas_"):
        return
    for canvas in db["canvases"]:
        for n in canvas.get("nodes") or []:
            if n.get("asset") == name:
                return
    try:
        from . import character as character_api

        if any(a.get("path") == name for a in character_api._ASSETS.values()):
            return
    except Exception:
        return
    try:
        (UPLOADS / name).unlink(missing_ok=True)
    except OSError:
        pass


@bp.get("/<cid>/task/<task_id>")
def task_status(cid, task_id):
    db = _db()
    c = _find(db, cid)
    if not c:
        return jsonify({"code": 4040, "msg": "画布不存在"}), 404
    node = next((n for n in c.get("nodes") or [] if n.get("task_id") == task_id), None)
    if not node:
        return jsonify({"code": 4040, "msg": "任务不属于该画布"}), 404
    try:
        row = lport_canvas.status(task_id)
    except lport_canvas.LPortCanvasError as exc:
        return jsonify({"code": 5020, "msg": str(exc)[:300]}), 502
    state = str(row.get("status") or "").lower()
    if state in ("completed", "success", "done"):
        image_url = str(row.get("image_url") or "")
        if image_url and node.get("result_task_id") != task_id:
            old_asset = str(node.get("asset") or "")
            was_saved = bool(node.get("saved"))
            try:
                raw = lport_canvas.download(image_url)
                name = _save_image(raw, task_id)
                node["asset"] = name
                node["url"] = "/api/images/%s" % name
                node["result_task_id"] = task_id
                # 新候选图默认未入库；用户点“保存到资产”才写角色资产。
                node["saved"] = False
                node.pop("saved_to", None)
                if old_asset and old_asset != name and not was_saved:
                    _prune_candidate(db, old_asset)
            except lport_canvas.LPortCanvasError as exc:
                node["status"], node["error"] = "error", "成图下载失败：%s" % str(exc)[:300]
                c["updated_at"] = _now()
                _save(db)
                return jsonify(
                    {"code": 0, "data": {"status": "error", "error": node["error"]}}
                )
        if not node.get("url"):
            node["status"], node["error"] = "error", "任务完成但没有成图"
            c["updated_at"] = _now()
            _save(db)
            return jsonify({"code": 0, "data": {"status": "error", "error": node["error"]}})
        node["status"], node["error"] = "done", ""
        c["updated_at"] = _now()
        _save(db)
        return jsonify(
            {
                "code": 0,
                "data": {
                    "status": "done",
                    "asset": node.get("asset"),
                    "url": node.get("url"),
                    "saved": bool(node.get("saved")),
                },
            }
        )
    if state in ("failed", "error", "cancelled"):
        node["status"] = "error"
        node["error"] = str(row.get("error_message") or row.get("error") or "生成失败")[:500]
        c["updated_at"] = _now()
        _save(db)
        return jsonify({"code": 0, "data": {"status": "error", "error": node["error"]}})
    node["status"] = "running" if state in ("processing", "running") else "queued"
    node["error"] = ""
    c["updated_at"] = _now()
    _save(db)
    return jsonify(
        {
            "code": 0,
            "data": {"status": node["status"], "progress": row.get("progress") or {}},
        }
    )


@bp.post("/<cid>/nodes/<nid>/save-asset")
def save_node_asset(cid, nid):
    """显式保存：用户点“保存到资产”才把当前候选图登记为角色槽位资产。"""
    body = request.get_json(force=True, silent=True) or {}
    db = _db()
    c = _find(db, cid)
    if not c:
        return jsonify({"code": 4040, "msg": "画布不存在"}), 404
    node = next((n for n in c.get("nodes") or [] if n.get("id") == nid), None)
    if not node or node.get("type") != "image":
        return jsonify({"code": 4001, "msg": "节点不存在或不是图片节点"}), 400
    if node.get("status") != "done" or not node.get("asset") or not node.get("url"):
        return jsonify({"code": 4002, "msg": "当前没有可保存的成图"}), 400
    name = str(node.get("asset") or "")
    if "/" in name or "\\" in name or not (UPLOADS / name).is_file():
        return jsonify({"code": 4003, "msg": "成图文件不存在"}), 400
    character_id = str(body.get("character_id") or "").strip()
    kind = str(body.get("kind") or "head_dressed").strip()
    slot = str(body.get("slot") or "front").strip()
    if kind not in ASSET_KINDS:
        return jsonify({"code": 4004, "msg": "资产类型不合法"}), 400
    if slot not in ASSET_SLOTS:
        return jsonify({"code": 4005, "msg": "槽位不合法"}), 400

    from . import character as character_api

    ch = character_api._CHARS.get(character_id)
    if not ch:
        return jsonify({"code": 4041, "msg": "角色不存在"}), 404
    if not character_api._project_ok(character_api._project_of(ch)):
        return jsonify({"code": 4030, "msg": "没有该角色的权限"}), 403
    try:
        row = character_api.add_asset_from_upload(character_id, kind, slot, name, body.get("note") or "")
    except KeyError:
        return jsonify({"code": 4041, "msg": "角色不存在"}), 404
    except ValueError:
        return jsonify({"code": 4006, "msg": "成图文件名不合法"}), 400

    node["saved"] = True
    node["saved_to"] = {
        "character_id": character_id,
        "character_name": str(ch.get("name") or "")[:80],
        "kind": kind,
        "slot": slot,
        "asset_id": int(row.get("id") or 0),
    }
    c["updated_at"] = _now()
    _save(db)
    return jsonify({"code": 0, "data": {"asset": row, "saved_to": node["saved_to"]}})


@bp.get("/health")
def health():
    info = lport_canvas.template_info()
    return jsonify(
        {
            "code": 0,
            "data": {"lport": lport_canvas.health(), "template": info.get("name")},
        }
    )
