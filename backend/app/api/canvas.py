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
NODE_TYPES = {"text", "image"}
STATUS = {"idle", "queued", "running", "done", "error"}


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
        "asset": str(raw.get("asset") or "")[:200],
        "url": str(raw.get("url") or "")[:400],
        "error": str(raw.get("error") or "")[:500],
    }
    if ntype == "text":
        node["text"] = str(raw.get("text") or "")[:MAX_TEXT]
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
        if not node.get("url") and image_url:
            try:
                raw = lport_canvas.download(image_url)
                name = _save_image(raw, task_id)
                node["asset"] = name
                node["url"] = "/api/images/%s" % name
            except lport_canvas.LPortCanvasError as exc:
                node["status"], node["error"] = "error", "成图下载失败：%s" % str(exc)[:300]
                c["updated_at"] = _now()
                _save(db)
                return jsonify(
                    {"code": 0, "data": {"status": "error", "error": node["error"]}}
                )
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


@bp.get("/health")
def health():
    info = lport_canvas.template_info()
    return jsonify(
        {
            "code": 0,
            "data": {"lport": lport_canvas.health(), "template": info.get("name")},
        }
    )
