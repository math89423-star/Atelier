"""art 蓝图：美术工具页数据化。7个工具已原生化为前端组件（frontend/src/components/tools/），此处只给索引。
另含出图引擎画像（image-models）：四家生产引擎的提示词形态/质量标签/纪律，craft 归
skills/image/illustration-prompt/references/models/production-models.md（本文件只给机器可读真源，不重写规范）。
"""
from flask import Blueprint, Response, jsonify, request, send_file as _send_file
import json
import time
import hmac as _hmac
import os as _os

bp = Blueprint("art", __name__, url_prefix="/api/v1/art")

TOOLS = [
    {"id": "composition-camera", "name": "构图机位", "desc": "220卡30页：景别/机位/透视/构图，高级镜头+拆解"},
    {"id": "costume", "name": "服装穿搭", "desc": "18流派198单品+搭配台，S1-3b选型用"},
    {"id": "palette", "name": "配色", "desc": "15系764色+和色465，主辅点三层取色"},
    {"id": "flowers", "name": "花语", "desc": "101花三层花语+booru tag"},
    {"id": "naming", "name": "取名", "desc": "75招+91撞名自检"},
    {"id": "shot-grammar", "name": "镜头语法", "desc": "运镜31/机位21/景别7，拼prompt"},
]

# 出图引擎画像（真源）：form=提示词形态；quality_tags=模型自带质量标签（写了就重复，别手写）
IMAGE_MODELS = [
    {
        "key": "novelai", "label": "NovelAI Diffusion（V5 / V4.5 / V4 / Anime V3）",
        "form": "tags",
        "quality_tags": ", very aesthetic, masterpiece, no text",
        "weight_syntax": "{ } 强化 / [ ] 弱化（各 ×1.05）；数值 1.5::x :: 仅 V4+",
        "hint": "逗号 tag 为主，可夹短句；质量标签走开关不手写；一次只加 1-2 个关键权重",
        "negative_hint": "每镜现配、短、只点名真实风险：extra digits, cropped head, child, minor, underage, loli, shota, aged_down",
        "notes": "多角色用 Character Prompts（V4≤6 / V5≤22）；Precise Reference 分角色/风格且多张会融合；V4+ 约 512 T5 token",
        "ref": "skills/image/illustration-prompt/references/models/novelai.md",
    },
    {
        "key": "tsubaki3", "label": "PixAI Tsubaki.3",
        "form": "natural",
        "quality_tags": "",
        "weight_syntax": "无（用词的顺序与具体度控制权重）",
        "hint": "五槽顺序：主体 → 细节 → 构图机位 → 光 → 风格；介词动词比形容词值钱；禁 tag 堆",
        "negative_hint": "自然语言模型无负向栏；要排除的东西用正面写法或换参考图",
        "notes": "可中文/日文/韩文直写，专有名词与技术词留英文；参考图分 base image 与 reference slot 两通道；图上文字写内容+位置+职责",
        "ref": "skills/image/illustration-prompt/references/models/tsubaki3.md",
    },
    {
        "key": "seedream", "label": "Seedream（火山方舟 doubao-seedream 4.0/4.5/5.0）",
        "form": "natural",
        "quality_tags": "",
        "weight_syntax": "无",
        "hint": "一句用途开头 + 主体/行为/环境连贯短句 + 风格/色彩/光影/构图；避免碎片堆叠",
        "negative_hint": "无负向栏；用正向描述与参考图约束",
        "notes": "编辑用增加/删除/替换/修改 + 箭头线框涂鸦定位；参考图写“参考对象 + 生成画面”两部分；组图用“一系列/一套/组图”或给张数；限流约 500 IPM",
        "ref": "skills/image/illustration-prompt/references/models/seedream.md",
    },
    {
        "key": "mango3", "label": "Mango 3（mage 平台 mango-v3）",
        "form": "natural",
        "quality_tags": "",
        "weight_syntax": "无",
        "hint": "四件套顺序：主体 → 场景 → 光 → 取景（景别+镜头）；逗号串联的连贯短句，主体在最前；光与取景必写",
        "negative_hint": "Mango 无负向栏：不输出负向段；要排除元素用正向改写，或换有负向栏的引擎",
        "notes": "@handle 挂载角色/参考图（Mango 3/3S/2 支持，共享 10 张额度；一代不支持；凭空造的 handle 会被拒）；无 LoRA/ControlNet；分辨率 1K·2K（3S 3K / v2 4K）；比例 9 档（默认 4:5）；seed 可复现",
        "ref": "skills/image/illustration-prompt/references/models/mango3.md",
    },
]


def ok(data):
    return jsonify({"code": 0, "data": data})


@bp.get("/tools")
def tools():
    return ok(TOOLS)


@bp.get("/image-models")
def image_models():
    return ok(IMAGE_MODELS)


# ─────────────────────────────────────────────────────────────────────────────
# 单图创作（art plan）：方案 → 直投 L-Port → L-Port 发散/翻译/精修 → 提示词回传
#
# 与剧本创作同构：Atelier 起草方案（意图文本 + 目标引擎 + 参考图），直投 L-Port 收件箱
# suli_packages/<pkg_id>/（包型 art_plan）；L-Port 侧跑 intent_divergence →
# intent_blueprint → blueprint_to_<engine> 后调 push-art-prompts-to-suli 回传，
# 本文件 /prompts/import 收口逐引擎落进方案 prompts（语义：重传整条覆盖）。
# 数据：backend/data/art_db.json。
# ─────────────────────────────────────────────────────────────────────────────

from pathlib import Path as _Path
from io import BytesIO as _BytesIO
import json as _json
import time as _time
import datetime as _dt
import random as _random
import zipfile as _zipfile
import urllib.parse as _urlparse
import re as _re

from ..services.disk_store import load as _load_store, save as _save_store
from ..auth.authz import can_access_project
from ..auth import is_admin

_ART_DB = _load_store("art_db.json", {"plans": []})
_ENGINE_CAP = 20000  # 单引擎提示词字段上限（防超长灌库）
_ENGINES = ("novelai", "tsubaki3", "seedream", "mango3", "anima", "gpt_image", "flux", "sdxl", "pony", "cloud")
_UPLOADS = _Path(__file__).resolve().parents[2] / "data" / "uploads"
_SCRIPT_PANEL_CAP = 2000   # 单格剧本正文上限
_SCRIPT_MAX_PANELS = 200   # 单本剧本格数上限
_LAYOUT_MAX_PAGES = 60     # 单本版面页数上限
_LAYOUT_MAX_PANELS = 12    # 单页格数上限


@bp.get("/assets/<name>")
def art_asset(name):
    """方案素材直出：L-Port 按任务单里的地址来取图。

    只认服务凭据 + uploads 下的纯文件名，挡目录穿越。
    """
    sent = str(request.headers.get("X-A2A-Token", ""))
    expected = str(_os.getenv("A2A_SERVICE_TOKEN", "")).strip()
    if not expected or not sent or not _hmac.compare_digest(sent, expected):
        return jsonify({"code": 4010, "msg": "服务凭据无效"}), 401
    safe = str(name or "")
    if not safe or safe != _os.path.basename(safe) or safe.startswith("."):
        return jsonify({"code": 4001, "msg": "素材名不合法"}), 400
    target = _UPLOADS / safe
    if not target.is_file():
        return jsonify({"code": 4040, "msg": "素材不存在"}), 404
    return _send_file(str(target), conditional=True, max_age=0)


def _apersist():
    _save_store("art_db.json", _ART_DB)


def _anow():
    """带时区偏移的 ISO 时间（容器跑 UTC，不带偏移的话前端会当本地时间解析，差 8 小时）。"""
    return _dt.datetime.now().astimezone().isoformat(timespec="seconds")


def _plan(pid):
    for p in _ART_DB.get("plans") or []:
        if p.get("id") == pid:
            return p
    return None


def _episode_pid(eid):
    try:
        from .projects import project_id_for_episode_raw
        return project_id_for_episode_raw(eid)
    except Exception:
        return ""


def _deny_episode(eid):
    if can_access_project(_episode_pid(eid)):
        return None
    return jsonify({"code": 4040, "msg": "项目不存在"}), 404


def _plan_pid(p):
    pid = str((p or {}).get("project_id") or "").strip()
    if pid:
        return pid
    page = (p or {}).get("page") if isinstance((p or {}).get("page"), dict) else {}
    return _episode_pid(str(page.get("episode_id") or ""))


def _order_origin(p):
    """任务单来源快照：L-Port 侧也只有这份信息，不回头查 Atelier。"""
    pid = _plan_pid(p)
    project_name = ""
    if pid:
        try:
            from . import projects
            project_name = str((projects.get_project(pid) or {}).get("name") or "")
        except Exception:
            project_name = ""
    return {
        "app": "atelier",
        "project_id": pid,
        "project_name": project_name,
        "plan_id": str((p or {}).get("id") or ""),
        "plan_title": str((p or {}).get("title") or "")[:200],
    }


def _order_media(order):
    """成图走 Atelier 同源：artifact.url 已经是 /api/images/xxx，不再代理 L-Port。"""
    artifact = order.get("artifact") or {}
    url = str(artifact.get("url") or "").strip()
    if url:
        order["image_url"] = url
        task = order.get("task")
        if isinstance(task, dict) and not task.get("image_url"):
            task["image_url"] = url
    return order


def _plan_visible(p):
    pid = _plan_pid(p)
    if not pid:
        return bool(is_admin())
    return bool(can_access_project(pid))


def _norm_engines(raw):
    out = []
    for x in (raw if isinstance(raw, (list, tuple)) else []):
        k = str(x or "").strip().lower()
        if k in _ENGINES and k not in out:
            out.append(k)
    return out


# 公开版只保留普通（SFW）内容；历史受限档位值统一折成空串。
_TIERS = ("sfw",)
_TIER_CN = {"sfw": "普通"}


def _norm_tier(raw):
    """档位归一：空串（常规）或 sfw。历史受限值折成空串。"""
    k = str(raw or "").strip().lower()
    return "sfw" if k in ("sfw", "普通") else ""


def _tier_line(tier):
    """档位 → 意图文本里的内容级别说明（公开版只有普通档）。"""
    return "【内容级别】普通（非露骨）" if tier == "sfw" else ""


def _norm_refs(raw):
    """参考图归一：[{name, path, url}]，最多 6 张（对齐 L-Port ref_images 上限）。

    path 统一成相对 backend 的 uploads 路径（直投打包按它找文件）；url 缺省按 basename
    补 /api/images/<name>，前端缩略图直接用——只给 path 的写法也能看图。
    """
    out = []
    for it in (raw if isinstance(raw, (list, tuple)) else []):
        if not isinstance(it, dict):
            continue
        name = str(it.get("name") or "").strip()[:200]
        path = str(it.get("path") or "").strip()[:500]
        url = str(it.get("url") or "").strip()[:500]
        if not (name or path):
            continue
        base = (path or name).replace("\\", "/").split("/")[-1]
        if not name:
            name = base
        if not path or "/" not in path:
            path = "data/uploads/%s" % base
        if not url:
            url = "/api/images/%s" % _urlparse.quote(base)
        out.append({"name": name, "path": path, "url": url})
    return out[:6]


def _ref_file(r):
    """参考图落盘位置：path 原样 → data/uploads/<basename> 兜底。"""
    base = _Path(str(r.get("path") or r.get("name") or "")).name
    for cand in (str(r.get("path") or ""), str(_UPLOADS / base) if base else ""):
        if not cand:
            continue
        p = _Path(cand)
        if p.is_file():
            return p
    return None


def _migrate_refs():
    """数据兼容：只有 name/path、没有 url 的参考图，进内存时补齐（缩略图与直投打包都要用）。"""
    dirty = False
    for p in _ART_DB.get("plans") or []:
        raw = p.get("ref_images")
        if not isinstance(raw, list):
            continue
        fixed = _norm_refs(raw)
        if fixed != raw:
            p["ref_images"] = fixed
            dirty = True
    if dirty:
        _apersist()


_PAGE_OUTLINE_CAP = 12000  # 大纲快照上限（单页带整份大纲会撑爆提示词）


def _norm_page(raw):
    """漫画页上下文归一：集号 / 页序 / 页内格序 / 上一格方案 / 大纲快照 / 本格成图 / 版面比例。

    存在 plan.page 里。漫画一页由若干格组成，**一格 = 一个方案**（一次直投 = 一格出图）：
    - index：页序（第几页）
    - panel_index：页内格序（第几格）
    - prev_plan_id：上一格的方案（页内上一格；页内第一格则指上一页的末格）
    - outline_text：大纲快照（整页共享）
    - image：本格成图
    - aspect：整页版面临界后的本格宽高比；layout_panel_id：版面格 id
    下一格建页时把上一格的 image 自动带进参考图，格与格的连续性就靠它。
    """
    if not isinstance(raw, dict):
        return None
    eid = str(raw.get("episode_id") or "").strip()[:64]
    prev = str(raw.get("prev_plan_id") or "").strip()[:64]
    outline = str(raw.get("outline_text") or "")[:_PAGE_OUTLINE_CAP]
    layout_panel_id = str(raw.get("layout_panel_id") or "").strip()[:64]
    aspect = _layout_num(raw.get("aspect"), 0.0, 20.0, 0.0)
    poly = _norm_poly(raw.get("poly"))
    try:
        idx = int(raw.get("index") or 0)
    except (TypeError, ValueError):
        idx = 0
    try:
        pidx = int(raw.get("panel_index") or 0)
    except (TypeError, ValueError):
        pidx = 0
    img = None
    r = raw.get("image")
    if isinstance(r, dict):
        name = str(r.get("name") or "").strip()[:200]
        path = str(r.get("path") or "").strip()[:500]
        url = str(r.get("url") or "").strip()[:500]
        if name or path:
            base = (path or name).replace("\\", "/").split("/")[-1]
            if not name:
                name = base
            if not path or "/" not in path:
                path = "data/uploads/%s" % base
            if not url:
                url = "/api/images/%s" % _urlparse.quote(base)
            img = {"name": name, "path": path, "url": url}
    if not (eid or idx or pidx or prev or outline or img or layout_panel_id or aspect):
        return None
    return {"episode_id": eid, "index": idx if idx > 0 else 0, "panel_index": pidx if pidx > 0 else 0,
            "prev_plan_id": prev, "outline_text": outline, "image": img,
            "layout_panel_id": layout_panel_id,
            "aspect": round(aspect, 4) if aspect > 0 else 0,
            "poly": poly}


_migrate_refs()


def _trim(v):
    return str(v or "")[:_ENGINE_CAP]


def _norm_slot(v):
    """分镜槽位：""=整镜方案，first=首帧，last=尾帧，ref=参考图。"""
    s = str(v or "").strip().lower()
    return s if s in ("first", "last", "ref") else ""


def _plan_snapshot(p):
    """方案状态快照（变更 diff 的对照基准）：可改字段的归一化值。"""
    return {
        "title": p.get("title") or "",
        "intent_text": p.get("intent_text") or "",
        "engines": list(p.get("engines") or []),
        "ref_images": [
            {"name": r.get("name") or "", "path": r.get("path") or "", "url": r.get("url") or ""}
            for r in (p.get("ref_images") or [])
            if isinstance(r, dict)
        ],
        "note": p.get("note") or "",
        "tier": p.get("tier") or "",
        "page_mode": p.get("page_mode") or "panel",
        "slot": p.get("slot") or "",
    }


def _plan_projection(p):
    """列表/详情投影：列表不拉全量提示词正文（只给计数），详情才带 prompts。"""
    pr = p.get("prompts") or {}
    return {
        "id": p.get("id"), "title": p.get("title") or "",
        "intent_text": p.get("intent_text") or "",
        "engines": p.get("engines") or [],
        "ref_images": p.get("ref_images") or [],
        "note": p.get("note") or "",
        "tier": p.get("tier") or "",
        "page_mode": p.get("page_mode") or "panel",
        "shot_id": p.get("shot_id") or "",
        "slot": p.get("slot") or "",
        "status": p.get("status") or "draft",
        "push": p.get("push") or None,
        "page": p.get("page") or None,
        "prompt_engines": sorted(pr.keys()),
        "prompt_count": len(pr),
        "created_at": p.get("created_at"), "updated_at": p.get("updated_at"),
    }


@bp.get("/plans")
def list_plans():
    rows = sorted((_ART_DB.get("plans") or []), key=lambda p: p.get("updated_at") or "", reverse=True)
    return ok([_plan_projection(p) for p in rows if _plan_visible(p)])


@bp.get("/plans/by-shot")
def plans_by_shot():
    """按镜取图像提示词：{shot_id: {plan_id, title, engines, tier, prompts}}。

    关联优先用 plan.shot_id；没写的按 page.episode_id + panel_index 对到该集第 N 镜（按 ord）兜底。
    同一镜有多个方案时留最近更新的那个。
    """
    eid = (request.args.get("episode_id") or "").strip()
    if not eid:
        return jsonify({"code": 4001, "msg": "缺少 episode_id"}), 400
    if not can_access_project(_episode_pid(eid)):
        return jsonify({"code": 4040, "msg": "项目不存在"}), 404
    from .scriptboard import _SHOTS
    shots = [s for s in _SHOTS.values() if s.get("episode_id") == eid]
    ordered = sorted(shots, key=lambda x: (x.get("ord", 0), x.get("id", "")))
    by_id = {s.get("id"): s for s in shots}
    out = {}
    for p in (_ART_DB.get("plans") or []):
        sid = (p.get("shot_id") or "").strip()
        if sid:
            if sid not in by_id:
                continue
        else:
            pg = p.get("page") or {}
            if (pg.get("episode_id") or "") != eid:
                continue
            pi = pg.get("panel_index") or 0
            if not pi or pi > len(ordered):
                continue
            sid = ordered[pi - 1].get("id")
        if not sid:
            continue
        slot = _norm_slot(p.get("slot"))
        if slot:
            box = out.setdefault(sid, {"_u": "", "slots": {}})
            cur = (box.get("slots") or {}).get(slot) or {}
            if (p.get("updated_at") or "") > (cur.get("_u") or ""):
                pr = p.get("prompts") or {}
                box.setdefault("slots", {})[slot] = {
                    "plan_id": p.get("id"), "title": p.get("title") or "",
                    "slot": slot,
                    "engines": p.get("engines") or [], "tier": p.get("tier") or "",
                    "status": p.get("status") or "draft",
                    "prompts": {k: {"positive": (v or {}).get("positive") or "",
                                    "negative": (v or {}).get("negative") or "",
                                    "note": (v or {}).get("note") or ""}
                                for k, v in pr.items()},
                    "_u": p.get("updated_at") or "",
                }
                box["_u"] = max(box.get("_u") or "", p.get("updated_at") or "")
            continue
        if sid in out and (p.get("updated_at") or "") <= (out[sid].get("_u") or ""):
            continue
        pr = p.get("prompts") or {}
        keep_slots = (out.get(sid) or {}).get("slots") or {}
        out[sid] = {
            "slots": keep_slots,
            "plan_id": p.get("id"), "title": p.get("title") or "",
            "engines": p.get("engines") or [], "tier": p.get("tier") or "",
            "status": p.get("status") or "draft",
            "prompts": {k: {"positive": (v or {}).get("positive") or "",
                            "negative": (v or {}).get("negative") or "",
                            "note": (v or {}).get("note") or ""}
                        for k, v in pr.items()},
            "_u": p.get("updated_at") or "",
        }
    for v in out.values():
        v.pop("_u", None)
        for s in (v.get("slots") or {}).values():
            if isinstance(s, dict):
                s.pop("_u", None)
    return ok(out)


@bp.get("/plans/<plan_id>")
def get_plan(plan_id):
    p = _plan(plan_id)
    if p is None:
        return jsonify({"code": 4003, "msg": "方案不存在：%s" % plan_id}), 404
    d = _plan_projection(p)
    d["prompts"] = p.get("prompts") or {}
    d["blueprint"] = p.get("blueprint") or None
    d["prev"] = p.get("prev") or None
    d["prev_at"] = p.get("prev_at") or None
    return ok(d)


@bp.get("/plans/<plan_id>/status")
def plan_status(plan_id):
    """轻量状态（回传等待轮询用）：只给状态/引擎清单/投递信息，不带提示词正文。"""
    p = _plan(plan_id)
    if p is None:
        return jsonify({"code": 4003, "msg": "方案不存在：%s" % plan_id}), 404
    pr = p.get("prompts") or {}
    push = p.get("push") or {}
    return ok({
        "id": p.get("id"),
        "status": p.get("status") or "draft",
        "prompt_engines": sorted(pr.keys()),
        "prompt_count": len(pr),
        "prompt_at": max([str((v or {}).get("at") or "") for v in pr.values()] or [""]),
        "package_id": push.get("package_id") or "",
        "pushed_at": push.get("at") or "",
        "updated_at": p.get("updated_at"),
    })


@bp.get("/studio/box")
def get_studio_box():
    """创作页工作盒：GET ?project_id=PRJ-xxxx&kind=single|comic → {intent, ref_images, outline, engines}。"""
    from ..models import db, StudioBox
    pid = (request.args.get("project_id") or "").strip()
    kind = (request.args.get("kind") or "").strip().lower()
    if not pid or kind not in ("single", "comic"):
        return jsonify({"code": 4001, "msg": "缺少 project_id / kind(single|comic)"}), 400
    if not can_access_project(pid):
        return jsonify({"code": 4040, "msg": "项目不存在"}), 404
    row = db.session.get(StudioBox, (pid, kind))
    if row is None:
        return ok({"project_id": pid, "kind": kind, "intent": "", "ref_images": [], "outline": "", "engines": [], "exists": False})
    return ok({"project_id": pid, "kind": kind, "intent": row.intent or "", "ref_images": row.ref_images or [], "outline": row.outline or "", "engines": row.engines or [], "exists": True})


@bp.put("/studio/box")
def put_studio_box():
    """创作页工作盒整存：PUT {project_id, kind, intent?, ref_images?, outline?, engines?}。"""
    from ..models import db, StudioBox
    b = request.get_json(force=True, silent=True) or {}
    pid = str(b.get("project_id") or "").strip()
    kind = str(b.get("kind") or "").strip().lower()
    if not pid or kind not in ("single", "comic"):
        return jsonify({"code": 4001, "msg": "缺少 project_id / kind(single|comic)"}), 400
    if not can_access_project(pid):
        return jsonify({"code": 4040, "msg": "项目不存在"}), 404
    row = db.session.get(StudioBox, (pid, kind))
    if row is None:
        row = StudioBox(project_id=pid, kind=kind)
        db.session.add(row)
    if "intent" in b:
        row.intent = str(b.get("intent") or "")[:20000]
    if "ref_images" in b:
        row.ref_images = _norm_refs(b.get("ref_images"))
    if "outline" in b:
        row.outline = str(b.get("outline") or "")[:80000]
    if "engines" in b:
        allowed = {"novelai", "tsubaki3"}
        row.engines = [str(x) for x in (b.get("engines") or []) if str(x) in allowed][:2]
    db.session.commit()
    return ok({"project_id": pid, "kind": kind, "intent": row.intent or "", "ref_images": row.ref_images or [], "outline": row.outline or "", "engines": row.engines or []})


@bp.get("/studio/boxes")
def list_studio_boxes():
    """创作页已存盒列表（项目卡覆盖图用）：GET ?kind=single|comic。"""
    from ..models import db, StudioBox
    kind = (request.args.get("kind") or "").strip().lower()
    if kind not in ("single", "comic"):
        return jsonify({"code": 4001, "msg": "kind 只能是 single|comic"}), 400
    rows = db.session.query(StudioBox).filter_by(kind=kind).all()
    rows = [r for r in rows if can_access_project(r.project_id)]
    return ok([{"project_id": r.project_id, "kind": r.kind, "outline": r.outline or "", "ref_count": len(r.ref_images or [])} for r in rows])

@bp.post("/plans")
def upsert_plan():
    """建/改方案。agent 与主人讨论出的方案也调这里落库（brief 里点名本接口）。

    body: {id?, title?, intent_text?, engines?, ref_images?, note?, source?, page_mode?}
    source=ui 表示是页面上主人自己改的（不带待审快照）；其余来源（agent 写盘）留改前快照 prev。
    """
    b = request.get_json(force=True, silent=True) or {}
    pid = str(b.get("id") or "").strip()
    now = _anow()
    p = _plan(pid) if pid else None
    if p is not None and not _plan_visible(p):
        return jsonify({"code": 4040, "msg": "方案不存在"}), 404
    target_pid = str(b.get("project_id") or "").strip()
    if not target_pid:
        page = b.get("page") if isinstance(b.get("page"), dict) else {}
        target_pid = _episode_pid(str(page.get("episode_id") or ""))
    if not target_pid and b.get("shot_id"):
        try:
            from ..auth.authz import project_for_shot
            target_pid = project_for_shot(str(b.get("shot_id")))
        except Exception:
            target_pid = ""
    if target_pid and not can_access_project(target_pid):
        return jsonify({"code": 4030, "msg": "无权在该项目下保存方案"}), 403
    if not target_pid and not is_admin():
        return jsonify({"code": 4001, "msg": "缺少可归属的 project_id / episode_id / shot_id"}), 400
    if p is None:
        pid = pid or ("AP-%s-%04d" % (_time.strftime("%Y%m%d%H%M%S"), _random.randint(0, 9999)))
        p = {"id": pid, "created_at": now, "prompts": {}}
        _ART_DB.setdefault("plans", []).append(p)
    before = _plan_snapshot(p)
    if target_pid:
        p["project_id"] = target_pid
    if "title" in b:
        p["title"] = str(b.get("title") or "").strip()[:200]
    if "intent_text" in b:
        p["intent_text"] = _trim(b.get("intent_text"))
    if "engines" in b:
        p["engines"] = _norm_engines(b.get("engines"))
    if "ref_images" in b:
        p["ref_images"] = _norm_refs(b.get("ref_images"))
    if "note" in b:
        p["note"] = _trim(b.get("note"))
    if "tier" in b:
        p["tier"] = _norm_tier(b.get("tier"))
    if "page_mode" in b:
        p["page_mode"] = str(b.get("page_mode") or "panel").strip() or "panel"
    if "page" in b:
        p["page"] = _norm_page(b.get("page"))
    if "shot_id" in b:
        p["shot_id"] = str(b.get("shot_id") or "").strip()[:64]
    if "slot" in b:
        p["slot"] = _norm_slot(b.get("slot"))
    # 变更留痕：改盘方不是页面自己时留一份改前快照（前端据此出 diff 卡片）。
    # source=ui 是主人在页面上自己改的——人已经看过了，清掉待审快照。
    if str(b.get("source") or "").strip().lower() == "ui":
        p.pop("prev", None)
        p.pop("prev_at", None)
    elif _plan_snapshot(p) != before:
        p["prev"] = before
        p["prev_at"] = now
    p["updated_at"] = now
    p.setdefault("status", "draft")
    _apersist()
    return ok(_plan_projection(p))


@bp.delete("/plans/<plan_id>")
def delete_plan(plan_id):
    rows = _ART_DB.get("plans") or []
    keep = [p for p in rows if p.get("id") != plan_id]
    if len(keep) == len(rows):
        return jsonify({"code": 4003, "msg": "方案不存在：%s" % plan_id}), 404
    _ART_DB["plans"] = keep
    _apersist()
    return ok({"deleted": plan_id})


@bp.get("/comics")
def list_comics():
    """漫画格序列（页条/格条用）：带 page 上下文的方案，按页序+格序升序。

    query: episode_id（给了就只给这一集的格；不给则给全部漫画格）
    """
    eid = str(request.args.get("episode_id") or "").strip()
    if eid and not can_access_project(_episode_pid(eid)):
        return jsonify({"code": 4040, "msg": "项目不存在"}), 404
    rows = []
    for p in (_ART_DB.get("plans") or []):
        if not _plan_visible(p):
            continue
        pg = p.get("page") or {}
        if not pg:
            continue
        if eid and pg.get("episode_id") != eid:
            continue
        rows.append(_plan_projection(p))
    rows.sort(key=lambda r: (
        ((r.get("page") or {}).get("index") or 0),
        ((r.get("page") or {}).get("panel_index") or 0),
        r.get("updated_at") or "",
    ))
    return ok(rows)


@bp.get("/comic-layout")
def get_comic_layout():
    """读项目整页版面：{exists, layout}。未存过时 layout 为空，由前端起默认模板。"""
    pid = str(request.args.get("project_id") or "").strip()
    if not pid or not can_access_project(pid):
        return jsonify({"code": 4040, "msg": "项目不存在"}), 404
    layout = _layout_of(pid)
    return ok({"project_id": pid, "exists": bool(layout), "layout": layout})


@bp.put("/comic-layout")
def save_comic_layout():
    """存项目整页版面（自动保存也走这里）。

    body: {project_id*, episode_id?, page_size{width,height}, margin, gutter,
           frame{width,color}, reading_order, pages[{index,panels[{id,x,y,w,h}]}], locked}
    """
    b = request.get_json(silent=True) or {}
    pid = str(b.get("project_id") or "").strip()
    if not pid or not can_access_project(pid):
        return jsonify({"code": 4040, "msg": "项目不存在"}), 404
    layout = _norm_comic_layout(b, pid)
    _ART_DB.setdefault("comic_layouts", {})[pid] = layout
    _apersist()
    return ok(layout)


@bp.post("/comic-layout/apply")
def apply_comic_layout():
    """锁定后的版面 → 本集漫画剧本：补齐页/格，写入 panel_id 与 aspect。

    只补不删：剧本里已有的文字/台词/备注保留，版面外的旧格也不动。
    """
    b = request.get_json(silent=True) or {}
    pid = str(b.get("project_id") or "").strip()
    if not pid or not can_access_project(pid):
        return jsonify({"code": 4040, "msg": "项目不存在"}), 404
    layout = _layout_of(pid)
    if not layout:
        return jsonify({"code": 4004, "msg": "还没有版面：先排版并保存"}), 400
    if not layout.get("locked"):
        return jsonify({"code": 4005, "msg": "版面未锁定：锁定后才能应用到剧本"}), 400
    eid = str(b.get("episode_id") or layout.get("episode_id") or "").strip()
    if not eid:
        return jsonify({"code": 4001, "msg": "缺 episode_id：先给漫画项目建一集"}), 400
    from .projects import project_id_for_episode_raw, get_project
    if project_id_for_episode_raw(eid) != pid:
        return jsonify({"code": 4040, "msg": "该集不属于这个项目"}), 404

    sc = _script_of(eid) or {}
    panels = [dict(x) for x in (sc.get("panels") or []) if isinstance(x, dict)]
    index = {}
    for row in panels:
        try:
            index[(int(row.get("page") or 0), int(row.get("panel") or 0))] = row
        except (TypeError, ValueError):
            continue
    created = updated = 0
    for page in layout.get("pages") or []:
        pno = int(page.get("index") or 0)
        for i, lp in enumerate(page.get("panels") or [], start=1):
            key = (pno, i)
            row = index.get(key)
            if row is not None:
                changed = (row.get("panel_id") != lp.get("id")
                           or round(float(row.get("aspect") or 0), 4) != round(float(lp.get("aspect") or 0), 4)
                           or (row.get("poly") or []) != (lp.get("poly") or []))
                row["panel_id"] = lp.get("id") or ""
                row["aspect"] = lp.get("aspect") or 0
                row["poly"] = lp.get("poly") or []
                if changed:
                    updated += 1
                continue
            panels.append({
                "page": pno, "panel": i, "text": "", "dialogue": "",
                "camera": "", "note": "", "tier": _norm_tier(sc.get("tier")),
                "panel_id": lp.get("id") or "", "aspect": lp.get("aspect") or 0,
                "poly": lp.get("poly") or [],
            })
            created += 1
    panels.sort(key=lambda x: (int(x.get("page") or 0), int(x.get("panel") or 0)))
    pname = str((get_project(pid) or {}).get("name") or eid)
    title = sc.get("title") or ("%s 漫画剧本" % pname)
    _save_script(eid, title, panels, sc)
    layout["episode_id"] = eid
    layout["updated_at"] = _anow()
    _apersist()
    return ok({"episode_id": eid, "created": created, "updated": updated,
               "panel_count": len(panels)})


@bp.post("/plans/<plan_id>/image")
def upload_plan_image(plan_id):
    """挂本页成图（漫画页）：传图 → 落 uploads → 写进方案的 page.image。

    下一建页时前端把上一页这张图自动带进参考图，页与页之间人物/服装/画风才接得上。
    """
    p = _plan(plan_id)
    if p is None:
        return jsonify({"code": 4003, "msg": "方案不存在：%s" % plan_id}), 404
    f = request.files.get("file")
    if not f:
        return jsonify({"code": 4001, "msg": "缺文件: file"}), 400
    from .uploads import save_upload
    try:
        row = save_upload(f)
    except ValueError as e:
        return jsonify({"code": 4001, "msg": str(e)}), 400
    pg = _norm_page(p.get("page") or {}) or {"episode_id": "", "index": 0, "prev_plan_id": "",
                                           "outline_text": "", "image": None}
    pg["image"] = {"name": row["path"], "path": "data/uploads/%s" % row["path"], "url": row["url"]}
    p["page"] = pg
    p["updated_at"] = _anow()
    _apersist()
    return ok({"plan_id": plan_id, "image": pg["image"], "bytes": row.get("bytes")})


@bp.delete("/plans/<plan_id>/image")
def delete_plan_image(plan_id):
    """撤掉本页成图（漫画页）：只清 page.image，文件仍留在 uploads。"""
    p = _plan(plan_id)
    if p is None:
        return jsonify({"code": 4003, "msg": "方案不存在：%s" % plan_id}), 404
    pg = p.get("page") or {}
    pg["image"] = None
    p["page"] = pg
    p["updated_at"] = _anow()
    _apersist()
    return ok({"plan_id": plan_id, "image": None})


# ─────────────────────────────────────────────────────────────────────────────
# 漫画剧本：一本剧本 → 拆格 → 每格一个方案 → 直投 L-Port → 回传提示词
#
# 流程是这个顺序，不是"直接写方案意图"：
#   剧本（页/格分条） → 拆格（一格 = 一个方案，带页序/格序/上一格链）
#   → 每格直投 L-Port → L-Port 发散/翻译/精修 → 提示词回传进方案。
# 剧本存 art_db.json 的 comics 段（按集号一份）：{episode_id, title, panels[], updated_at}
# ─────────────────────────────────────────────────────────────────────────────


def _norm_script_panel(raw):
    """一格剧本条目归一：{page, panel, text, dialogue, camera, note, tier, panel_id, aspect}。"""
    if not isinstance(raw, dict):
        return None
    try:
        page = int(raw.get("page") or 0)
    except (TypeError, ValueError):
        page = 0
    try:
        panel = int(raw.get("panel") or 0)
    except (TypeError, ValueError):
        panel = 0
    text = str(raw.get("text") or "").strip()[:_SCRIPT_PANEL_CAP]
    dialogue = str(raw.get("dialogue") or "").strip()[:_SCRIPT_PANEL_CAP]
    camera = str(raw.get("camera") or "").strip()[:200]
    note = str(raw.get("note") or "").strip()[:2000]
    tier = _norm_tier(raw.get("tier"))
    panel_id = str(raw.get("panel_id") or "").strip()[:64]
    aspect = _layout_num(raw.get("aspect"), 0.0, 20.0, 0.0)
    poly = _norm_poly(raw.get("poly"))
    if page <= 0:
        page = 1
    if panel <= 0:
        panel = 1
    if not (text or dialogue or camera or note or tier or panel_id):
        return None
    return {"page": page, "panel": panel, "text": text, "dialogue": dialogue,
            "camera": camera, "note": note, "tier": tier,
            "panel_id": panel_id, "aspect": round(aspect, 4) if aspect > 0 else 0,
            "poly": poly}


def _script_of(eid):
    return (_ART_DB.get("comics") or {}).get(eid)


def _save_script(eid, title, panels, meta=None):
    """存一本漫画剧本（按集号一份）。

    meta：本本元信息 —— premise（前提）/ characters（角色设定）/ style_hint（画风）/ tier（默认内容级别）。
    """
    meta = meta if isinstance(meta, dict) else {}
    comics = _ART_DB.setdefault("comics", {})
    comics[eid] = {
        "episode_id": eid,
        "title": (title or "").strip()[:200] or ("%s 漫画剧本" % eid),
        "premise": str(meta.get("premise") or "").strip()[:2000],
        "characters": str(meta.get("characters") or "").strip()[:4000],
        "style_hint": str(meta.get("style_hint") or "").strip()[:1000],
        "tier": _norm_tier(meta.get("tier")),
        "panels": panels,
        "updated_at": _anow(),
    }
    _apersist()
    return comics[eid]


# ─────────────────────────────────────────────────────────────────────────────
# 漫画整页版面（P0）：生成前定死页尺寸 / 框线 / 隔间留白 / 每格矩形
#
# 坐标约定：x/y/w/h 归一化到「扣掉 margin 后的内容区」，0..1。
# 格间留白由全局 gutter 在渲染时向每格内缩一半实现，和 lport paginate 对齐。
# 版面锁死之后才能应用到剧本；每格的 aspect 会随剧本格进入方案，供出图取景。
# ─────────────────────────────────────────────────────────────────────────────

def _layout_num(v, lo, hi, default, integer=False):
    try:
        n = int(v) if integer else float(v)
    except (TypeError, ValueError):
        n = default
    return max(lo, min(hi, n))


def _norm_poly(pts):
    """一格的多边形顶点（归一化到内容区，0..1）；脏数据/退化多边形返回 []。"""
    if not isinstance(pts, list):
        return []
    out = []
    for p in pts[:24]:
        if not isinstance(p, (list, tuple)) or len(p) != 2:
            continue
        try:
            px = float(p[0])
            py = float(p[1])
        except (TypeError, ValueError):
            continue
        px = max(0.0, min(1.0, px))
        py = max(0.0, min(1.0, py))
        if out and abs(out[-1][0] - px) < 1e-4 and abs(out[-1][1] - py) < 1e-4:
            continue
        out.append([round(px, 4), round(py, 4)])
    while len(out) > 1 and abs(out[0][0] - out[-1][0]) < 1e-4 and abs(out[0][1] - out[-1][1]) < 1e-4:
        out.pop()
    if len(out) < 3 or _poly_area(out) < 1e-4:
        return []
    return out


def _poly_area(pts):
    s = 0.0
    n = len(pts)
    for i in range(n):
        a = pts[i]
        b = pts[(i + 1) % n]
        s += a[0] * b[1] - b[0] * a[1]
    return abs(s) / 2


def _poly_slanted(poly):
    """非轴对齐矩形的格子都算斜切格（出图要按外接矩形 + 蒙版裁剪）。"""
    if not poly or len(poly) < 3:
        return False
    n = len(poly)
    if n != 4:
        return True
    for i in range(n):
        a = poly[i]
        b = poly[(i + 1) % n]
        if abs(a[0] - b[0]) > 1e-6 and abs(a[1] - b[1]) > 1e-6:
            return True
    return False


def _layout_panel(raw, cw, ch, gutter, used):
    if not isinstance(raw, dict):
        return None
    pid = str(raw.get("id") or "").strip()[:48]
    if not pid or pid in used:
        pid = "pn-%08x" % _random.getrandbits(32)
        while pid in used:
            pid = "pn-%08x" % _random.getrandbits(32)
    used.add(pid)
    poly = _norm_poly(raw.get("poly"))
    if poly:
        xs = [p[0] for p in poly]
        ys = [p[1] for p in poly]
        x, y = min(xs), min(ys)
        w, h = max(xs) - x, max(ys) - y
        if w < 0.02 or h < 0.02:
            return None
    else:
        x = _layout_num(raw.get("x"), 0.0, 0.999, 0.0)
        y = _layout_num(raw.get("y"), 0.0, 0.999, 0.0)
        w = _layout_num(raw.get("w"), 0.02, 1.0, 0.5)
        h = _layout_num(raw.get("h"), 0.02, 1.0, 0.5)
        w = min(w, 1.0 - x)
        h = min(h, 1.0 - y)
        if w < 0.02 or h < 0.02:
            return None
    pw = max(1.0, w * cw - gutter)
    ph = max(1.0, h * ch - gutter)
    panel = {"id": pid, "x": round(x, 4), "y": round(y, 4),
             "w": round(w, 4), "h": round(h, 4),
             "aspect": round(pw / ph, 4)}
    if poly:
        panel["poly"] = poly
    return panel


def _norm_comic_layout(raw, pid):
    raw = raw if isinstance(raw, dict) else {}
    ps = raw.get("page_size") if isinstance(raw.get("page_size"), dict) else {}
    pw = _layout_num(ps.get("width"), 600, 4000, 1200, True)
    ph = _layout_num(ps.get("height"), 600, 4000, 1700, True)
    margin = _layout_num(raw.get("margin"), 0, 300, 40, True)
    margin = min(margin, max(0, min(pw, ph) // 4))
    cw = max(1, pw - 2 * margin)
    ch = max(1, ph - 2 * margin)
    gutter = _layout_num(raw.get("gutter"), 0, 100, 12, True)
    gutter = min(gutter, max(0, min(cw, ch) // 4))
    frame = raw.get("frame") if isinstance(raw.get("frame"), dict) else {}
    fw = _layout_num(frame.get("width"), 0, 20, 4, True)
    fcolor = str(frame.get("color") or "#111111")[:7]
    if not _re.match(r"^#[0-9a-fA-F]{6}$", fcolor):
        fcolor = "#111111"
    reading = "ltr" if str(raw.get("reading_order") or "").lower() == "ltr" else "rtl"

    pages = []
    raw_pages = raw.get("pages") if isinstance(raw.get("pages"), list) else []
    for i, page in enumerate(raw_pages[:_LAYOUT_MAX_PAGES], start=1):
        page = page if isinstance(page, dict) else {}
        used = set()
        panels = []
        for rp in (page.get("panels") or [])[:_LAYOUT_MAX_PANELS]:
            p = _layout_panel(rp, cw, ch, gutter, used)
            if p:
                panels.append(p)
        pages.append({"index": i, "panels": panels})
    if not pages:
        pages = [{"index": 1, "panels": []}]
    return {
        "project_id": pid,
        "episode_id": str(raw.get("episode_id") or "").strip()[:64],
        "page_size": {"width": pw, "height": ph},
        "margin": margin,
        "gutter": gutter,
        "frame": {"width": fw, "color": fcolor},
        "reading_order": reading,
        "pages": pages,
        "locked": bool(raw.get("locked")),
        "updated_at": _anow(),
    }


def _layout_of(pid):
    return (_ART_DB.get("comic_layouts") or {}).get(pid)


def _panel_intent(p):
    """一格剧本 → 方案意图文本（画面/台词/景别/版面画幅/内容级别，页序由直投时统一补）。"""
    bits = []
    if p.get("text"):
        bits.append("画面：%s" % p["text"])
    if p.get("dialogue"):
        bits.append("台词：%s" % p["dialogue"])
    if p.get("camera"):
        bits.append("景别/运镜：%s" % p["camera"])
    if p.get("aspect"):
        line = "画幅：按整页版面第 %s 页第 %s 格，宽高比 %.4f（宽:高）" % \
               (p.get("page") or 1, p.get("panel") or 1, float(p["aspect"]))
        if _poly_slanted(p.get("poly")):
            line += "；斜切格：按外接矩形出图后用多边形蒙版裁剪"
        bits.append(line)
    if p.get("tier"):
        line = _tier_line(p.get("tier"))
        if line:
            bits.append(line)
    if p.get("note"):
        bits.append("备注：%s" % p["note"])
    return "\n".join(bits)[:_ENGINE_CAP]


def _outline_of(eid):
    """读本集大纲（从 scriptboard 的落盘里取，不跨蓝图直接读文件）。"""
    try:
        from .scriptboard import _EPS
        return (_EPS.get(eid) or {}).get("outline_md") or ""
    except Exception:
        return ""


def _outline_premise(md):
    """从大纲取「方向一句话」（没有就空）。"""
    lines = (md or "").splitlines()
    for i, ln in enumerate(lines):
        s = ln.strip()
        if s.startswith("#") and "方向" in s:
            for nx in lines[i + 1:]:
                t = nx.strip()
                if t:
                    return t[:2000]
            return ""
    return ""


def _outline_to_panels(md, per_page=4):
    """从大纲拆成漫画格：优先取大纲里的分镜表（一行 = 一格），取不到就整篇兜成一格。

    分镜表列：镜号 | 内容 | 时长 | 运镜 | 备注 → 格：内容 / 运镜 / 备注。
    """
    rows = []
    for ln in (md or "").splitlines():
        s = ln.strip()
        if not s.startswith("|"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if len(cells) < 2:
            continue
        if any("镜号" in c or set(c) <= set("-: ") for c in cells):
            continue
        content = cells[1] if len(cells) > 1 else ""
        if not content:
            continue
        camera = cells[3] if len(cells) > 3 else ""
        note = cells[4] if len(cells) > 4 else ""
        rows.append({"text": content, "camera": camera, "note": note})
    if not rows:
        body = (md or "").strip()
        if not body:
            return []
        rows = [{"text": body[:_SCRIPT_PANEL_CAP], "camera": "", "note": ""}]
    per_page = max(1, min(8, int(per_page or 4)))
    out = []
    for i, r in enumerate(rows):
        out.append({
            "page": i // per_page + 1,
            "panel": i % per_page + 1,
            "text": r["text"],
            "dialogue": "",
            "camera": r["camera"],
            "note": r["note"],
            "tier": "",
        })
    return out[:_SCRIPT_MAX_PANELS]


@bp.get("/comic-script")
def get_comic_script():
    """读本集的漫画剧本（页/格分条 + 本本元信息）。"""
    eid = str(request.args.get("episode_id") or "").strip()
    if not eid:
        return jsonify({"code": 4001, "msg": "缺字段: episode_id"}), 400
    denied = _deny_episode(eid)
    if denied:
        return denied
    sc = _script_of(eid)
    if sc is None:
        return ok({"episode_id": eid, "title": "", "premise": "", "characters": "",
                   "style_hint": "", "tier": "", "panels": [], "updated_at": "", "exists": False})
    d = dict(sc)
    d["exists"] = True
    return ok(d)


@bp.delete("/comic-script")
def delete_comic_script():
    """删掉本集的漫画剧本（含元信息与格条目）。"""
    eid = str(request.args.get("episode_id") or "").strip()
    if not eid:
        return jsonify({"code": 4001, "msg": "缺字段: episode_id"}), 400
    denied = _deny_episode(eid)
    if denied:
        return denied
    comics = _ART_DB.get("comics") or {}
    existed = comics.pop(eid, None) is not None
    if existed:
        _apersist()
    return ok({"episode_id": eid, "deleted": existed})


@bp.post("/comic-script")
def save_comic_script():
    """存本集的漫画剧本（整体覆盖）。

    body: {episode_id*, title?, premise?, characters?, style_hint?, tier?,
           panels*: [{page, panel, text, dialogue, camera, note, tier}]}
    """
    b = request.get_json(force=True, silent=True) or {}
    eid = str(b.get("episode_id") or "").strip()
    if not eid:
        return jsonify({"code": 4001, "msg": "缺字段: episode_id"}), 400
    denied = _deny_episode(eid)
    if denied:
        return denied
    raw = b.get("panels")
    if not isinstance(raw, list):
        return jsonify({"code": 4001, "msg": "panels 须为数组"}), 400
    panels = []
    for it in raw[:_SCRIPT_MAX_PANELS]:
        p = _norm_script_panel(it)
        if p:
            panels.append(p)
    panels.sort(key=lambda x: (x["page"], x["panel"]))
    d = _save_script(eid, b.get("title"), panels, b)
    return ok({"episode_id": eid, "title": d["title"], "panel_count": len(panels),
               "tier": d["tier"], "updated_at": d["updated_at"]})


@bp.post("/comic-script/from-outline")
def comic_script_from_outline():
    """从本集大纲转成漫画剧本（冷启动用；转完再手工改）。

    body: {episode_id*, per_page?} → {panel_count, panels}
    """
    b = request.get_json(force=True, silent=True) or {}
    eid = str(b.get("episode_id") or "").strip()
    if not eid:
        return jsonify({"code": 4001, "msg": "缺字段: episode_id"}), 400
    denied = _deny_episode(eid)
    if denied:
        return denied
    md = _outline_of(eid)
    if not md.strip():
        return jsonify({"code": 4004, "msg": "本集没有大纲：先在剧本分镜页出大纲"}), 400
    panels = _outline_to_panels(md, b.get("per_page") or 4)
    if not panels:
        return jsonify({"code": 4004, "msg": "大纲里没解析出分镜"}), 400
    old = _script_of(eid) or {}
    meta = {
        "premise": b.get("premise") if b.get("premise") is not None else (_outline_premise(md) or old.get("premise") or ""),
        "characters": b.get("characters") if b.get("characters") is not None else (old.get("characters") or ""),
        "style_hint": b.get("style_hint") if b.get("style_hint") is not None else (old.get("style_hint") or ""),
        "tier": b.get("tier") if b.get("tier") is not None else (old.get("tier") or ""),
    }
    d = _save_script(eid, b.get("title"), panels, meta)
    return ok({"episode_id": eid, "title": d["title"], "panel_count": len(panels),
               "premise": d["premise"], "tier": d["tier"], "updated_at": d["updated_at"]})


@bp.post("/comic-script/split")
def comic_script_split():
    """拆格：按剧本一条 = 一个方案（页序/格序/上一格链自动排好）。

    幂等：同一 (页,格) 已有方案就跳过（只补上下文，不重建）。
    body: {episode_id*, engines?} → {created, skipped, plan_ids, panels}
    """
    b = request.get_json(force=True, silent=True) or {}
    eid = str(b.get("episode_id") or "").strip()
    if not eid:
        return jsonify({"code": 4001, "msg": "缺字段: episode_id"}), 400
    denied = _deny_episode(eid)
    if denied:
        return denied
    sc = _script_of(eid)
    if not sc or not sc.get("panels"):
        return jsonify({"code": 4004, "msg": "本集没有漫画剧本：先写剧本或从大纲转"}), 400
    engines = _norm_engines(b.get("engines")) or ["novelai", "tsubaki3", "seedream"]
    panels = sorted(sc.get("panels") or [], key=lambda x: (x.get("page") or 0, x.get("panel") or 0))
    outline = _outline_of(eid)

    existing = {}
    for p in (_ART_DB.get("plans") or []):
        pg = p.get("page") or {}
        if pg.get("episode_id") == eid:
            existing[(int(pg.get("index") or 0), int(pg.get("panel_index") or 0))] = p

    now = _anow()
    created, skipped, refreshed, plan_ids = [], [], [], []
    prev_plan_id = ""
    book_tier = _norm_tier(sc.get("tier"))
    for it in panels:
        key = (int(it.get("page") or 1), int(it.get("panel") or 1))
        tier = _norm_tier(it.get("tier")) or book_tier
        old = existing.get(key)
        if old is not None:
            skipped.append(old.get("id"))
            plan_ids.append(old.get("id"))
            prev_plan_id = old.get("id") or prev_plan_id
            # 已存在的格：未投递的按剧本刷新（剧本改了要跟得上）；已投递/已回传的不动
            if (old.get("status") or "draft") == "draft":
                old["intent_text"] = _panel_intent(it)
                old["tier"] = tier
                page = old.get("page") if isinstance(old.get("page"), dict) else {}
                page["aspect"] = round(float(it.get("aspect") or 0), 4) if it.get("aspect") else 0
                page["layout_panel_id"] = str(it.get("panel_id") or "")[:64]
                page["poly"] = it.get("poly") or []
                old["page"] = page
                old["updated_at"] = now
                refreshed.append(old.get("id"))
            continue
        pid = "AP-%s-%04d" % (_time.strftime("%Y%m%d%H%M%S"), _random.randint(0, 9999))
        p = {
            "id": pid, "created_at": now, "updated_at": now,
            "title": "%s 第%d页 第%d格" % (eid, key[0], key[1]),
            "intent_text": _panel_intent(it),
            "engines": list(engines),
            "ref_images": [],
            "note": "",
            "tier": tier,
            "status": "draft",
            "prompts": {},
            "page": {
                "episode_id": eid, "index": key[0], "panel_index": key[1],
                "prev_plan_id": prev_plan_id, "outline_text": outline[:_PAGE_OUTLINE_CAP],
                "image": None,
                "layout_panel_id": str(it.get("panel_id") or "")[:64],
                "aspect": round(float(it.get("aspect") or 0), 4) if it.get("aspect") else 0,
                "poly": it.get("poly") or [],
            },
        }
        _ART_DB.setdefault("plans", []).append(p)
        created.append(pid)
        plan_ids.append(pid)
        prev_plan_id = pid
    _apersist()
    return ok({"episode_id": eid, "created": len(created), "skipped": len(skipped),
               "refreshed": len(refreshed),
               "created_ids": created, "plan_ids": plan_ids, "panel_count": len(panels)})


def _comic_plan_to_panels(plan):
    """L-Port comic_page_diverge 的 panel_plan → 本仓剧本格条目。

    字段映射：narrative→画面、dialogue→台词、shot+camera→景别机位、
    action/sfx/continuity/props/light→备注、tier→内容级别。
    """
    out = []
    for pg in ((plan or {}).get("pages") or []):
        try:
            pno = int(pg.get("page") or 0)
        except (TypeError, ValueError):
            pno = 0
        if pno <= 0:
            pno = 1
        for i, pn in enumerate(pg.get("panels") or []):
            if not isinstance(pn, dict):
                continue
            try:
                idx = int(pn.get("index") or 0)
            except (TypeError, ValueError):
                idx = 0
            if idx <= 0:
                idx = i + 1
            cam = " / ".join(x for x in (str(pn.get("shot") or "").strip(),
                                         str(pn.get("camera") or "").strip()) if x)
            note_bits = []
            for label, key in (("动作", "action"), ("拟声", "sfx"), ("连续", "continuity"),
                               ("道具", "props"), ("光", "light"), ("格型", "panel_type")):
                v = str(pn.get(key) or "").strip()
                if v:
                    note_bits.append("%s：%s" % (label, v))
            item = {
                "page": pno,
                "panel": idx,
                "text": str(pn.get("narrative") or "").strip()[:_SCRIPT_PANEL_CAP],
                "dialogue": str(pn.get("dialogue") or "").strip()[:_SCRIPT_PANEL_CAP],
                "camera": cam[:200],
                "note": "｜".join(note_bits)[:2000],
                "tier": _norm_tier(pn.get("tier")),
            }
            if not (item["text"] or item["dialogue"] or item["camera"] or item["note"]):
                continue
            out.append(item)
    out.sort(key=lambda x: (x["page"], x["panel"]))
    return out[:_SCRIPT_MAX_PANELS]


@bp.post("/comic-plan/import")
def comic_plan_import():
    """收 L-Port 整页分镜回传（comic_page_diverge 的 panel_plan）→ 落成本集漫画剧本。

    body: {episode_id*, panel_plan? | output?, title?, premise?, characters?, style_hint?, tier?}
    → {panel_count, panels, tier}
    """
    b = request.get_json(force=True, silent=True) or {}
    eid = str(b.get("episode_id") or "").strip()
    if not eid:
        return jsonify({"code": 4001, "msg": "缺字段: episode_id"}), 400
    denied = _deny_episode(eid)
    if denied:
        return denied
    plan = b.get("panel_plan")
    if not isinstance(plan, dict):
        out = b.get("output")
        plan = out.get("panel_plan") if isinstance(out, dict) else None
    if not isinstance(plan, dict):
        plan = {}
    panels = _comic_plan_to_panels(plan)
    if not panels:
        return jsonify({"code": 4004, "msg": "panel_plan 里没有格：检查 L-Port 回传的是 comic_page_diverge 输出"}), 400
    old = _script_of(eid) or {}

    def _pick(key, fallback=""):
        v = b.get(key)
        return v if v is not None else fallback

    chars = b.get("characters")
    if chars is None:
        arr = plan.get("characters") or []
        if isinstance(arr, list):
            chars = "；".join(
                " ".join(str(x.get(k) or "") for k in ("id", "desc", "anchor") if x.get(k)).strip()
                for x in arr if isinstance(x, dict)
            )
        else:
            chars = old.get("characters") or ""
    d = _save_script(eid, _pick("title", plan.get("title") or old.get("title")), panels, {
        "premise": _pick("premise", old.get("premise") or ""),
        "characters": chars or "",
        "style_hint": _pick("style_hint", plan.get("style_base") or old.get("style_hint") or ""),
        "tier": _pick("tier", old.get("tier") or ""),
    })
    return ok({"episode_id": eid, "title": d["title"], "panel_count": len(panels),
               "tier": d["tier"], "updated_at": d["updated_at"]})


def _inbox_root():
    """L-Port 收件箱根：使用共享挂载（容器 /lport-lib）。"""
    from ..services.lport import lport_lib_root
    return lport_lib_root()


_TOK_REF_RE = _re.compile(r"@参考([1-6])")


def _tokens_to_refs(text):
    """意图里的内联 @参考N → L-Port 发散节点的「参考图N」编号形式。

    L-Port 发散节点把参考图逐张编号成【参考图 N 的视觉描述】段；约束文本里
    写 @参考N，打包时替换成 参考图N，模型才能把指代对到对应那张图。
    """
    return _TOK_REF_RE.sub(r"参考图\1", text or "")


@bp.post("/push-lport")
def push_lport():
    """单图方案直投 L-Port：写收件箱 suli_packages/<pkg_id>/（包型 art_plan）+ 投后自动跑链。

    body: {plan_id*} → {package_id, pkg_dir, engines, ref_count, hint}
    """
    b = request.get_json(force=True, silent=True) or {}
    pid = str(b.get("plan_id") or "").strip()
    if not pid:
        return jsonify({"code": 4001, "msg": "缺字段: plan_id"}), 400
    p = _plan(pid)
    if p is None:
        return jsonify({"code": 4003, "msg": "方案不存在：%s" % pid}), 404
    if not _plan_visible(p):
        return jsonify({"code": 4040, "msg": "方案不存在"}), 404
    if not (p.get("intent_text") or "").strip():
        return jsonify({"code": 4002, "msg": "方案还没有意图文本（intent_text）：先与 agent 讨论出方案再直投"}), 400
    engines = p.get("engines") or []
    if not engines:
        return jsonify({"code": 4002, "msg": "方案没有选目标引擎（engines）"}), 400

    root = _inbox_root()
    if root is None:
        return jsonify({"code": 4004,
                        "msg": "L-Port 素材库未挂载（/lport-lib 缺失）：先起 L-Port"}), 400

    t0 = _time.perf_counter()
    pkg_id = "PKG-ART-%s-%04d" % (_time.strftime("%Y%m%d%H%M%S"), _random.randint(0, 9999))
    # 漫画页：把页上下文（集号/页序/大纲）拼进 intent_text —— L-Port 只认 intent_text，
    # 页面上下文不进它眼里就等于没给。原始意图仍留在方案的 intent_text 里。
    pg = p.get("page") or {}
    intent = (p.get("intent_text") or "").strip()
    tier = _norm_tier(p.get("tier"))
    # 漫画剧本的本本元信息（前提/角色/画风/默认内容级别）——直投包要给 L-Port 整页分格用
    sc = _script_of(pg.get("episode_id")) if pg.get("episode_id") else None
    sc = sc or {}
    if not tier:
        tier = _norm_tier(sc.get("tier"))
    ctx_bits = []
    if pg.get("episode_id"):
        ctx_bits.append("本集集号：%s" % pg["episode_id"])
    if pg.get("index"):
        pos = "第 %s 页" % pg["index"]
        if pg.get("panel_index"):
            pos += " 第 %s 格" % pg["panel_index"]
        ctx_bits.append("本格是漫画%s：只画这一格画面，人物/服装/场景/画风与前一格保持一致" % pos)
    if tier:
        ctx_bits.append("本格内容级别：%s（%s）——按普通内容画"
                        % (tier, _TIER_CN.get(tier, tier)))
    if pg.get("outline_text"):
        ctx_bits.append("本集大纲（作画面依据，不要把文字画进画面）：\n%s" % pg["outline_text"][:6000])
    if ctx_bits:
        intent = (intent + "\n\n【漫画页上下文】\n" + "\n".join(ctx_bits)).strip()[:40000]
    elif tier:
        # 单图方案：内容级别写进意图文本（模型只读文本）
        intent = (intent + "\n\n" + _tier_line(tier)).strip()[:40000]
    # 参考图：优先用方案自带的；漫画格自带为空时，接上链上上一格的成图。
    # 拆格时上一格还没出图，成图是后来挂的 —— 衔接只能发生在直投这一刻。
    refs = list(p.get("ref_images") or [])
    ref_from = "plan"
    if not refs and pg.get("prev_plan_id"):
        prev = _plan(pg["prev_plan_id"]) or {}
        pimg = (prev.get("page") or {}).get("image")
        if isinstance(pimg, dict) and pimg.get("name"):
            refs = [pimg]
            ref_from = "prev_panel"
    # 意图里的内联引用（@参考N）：打包时换成 L-Port 发散节点的「参考图N」编号，
    # 方案库里仍存用户的 @参考N 原文。note（备注）同样处理：右栏 agent 还会照旧写它。
    intent = _tokens_to_refs(intent)
    note_out = _tokens_to_refs(p.get("note") or "")
    # 漫画段：L-Port 侧可用 comic_page_diverge 走「整页分格」链路时吃这段
    comic = None
    if pg.get("episode_id"):
        comic = {
            "episode_id": pg.get("episode_id"),
            "index": pg.get("index"),
            "panel_index": pg.get("panel_index"),
            "premise": sc.get("premise") or "",
            "characters": sc.get("characters") or "",
            "style_hint": sc.get("style_hint") or "",
            "tier": tier,
            "page_count": 1,
            "panels_per_page": 0,
        }
    art_plan = {
        "package_id": pkg_id, "kind": "art_plan",
        "plan_id": pid, "title": p.get("title") or "",
        "shot_id": p.get("shot_id") or "",
        "slot": p.get("slot") or "",
        "intent_text": intent,
        "engines": engines,
        "reference_images": [r.get("name") for r in refs],
        "user_image_instruction": note_out,
        "note": note_out,
        "tier": tier,
        "page_mode": p.get("page_mode") or "panel",
        "comic_context": pg or None,
        "comic": comic,
        "created_at": _anow(),
    }
    manifest = {
        "package_id": pkg_id, "kind": "art_plan", "version": 1,
        "source": "Atelier", "plan_id": pid,
        "engines": engines,
        "files": ["art_plan.json", "manifest.json", "refs.json"],
        "direction": "单图创作方案：意图发散 → 15 维蓝图 → 各引擎提示词（方向/引擎由 Atelier 定，L-Port 只管发散翻译精修）",
        "hint": "L-Port 侧载入 art_plan.json 跑 intent_divergence → intent_blueprint → blueprint_to_<engine>，"
                "完成后 POST /api/pipeline/push-art-prompts-to-suli 回传（plan_id=%s）" % pid,
    }
    buf = _BytesIO()
    with _zipfile.ZipFile(buf, "w", _zipfile.ZIP_DEFLATED) as z:
        z.writestr("art_plan.json", _json.dumps(art_plan, ensure_ascii=False, indent=2))
        z.writestr("manifest.json", _json.dumps(manifest, ensure_ascii=False, indent=2))
        z.writestr("refs.json", _json.dumps(refs, ensure_ascii=False, indent=2))
        for r in refs:
            src = _ref_file(r)
            if src is None:
                continue
            try:
                z.write(str(src), "ref_images/%s" % (r.get("name") or src.name))
            except OSError:
                continue

    pkgdir = root / "suli_packages" / pkg_id
    try:
        pkgdir.mkdir(parents=True, exist_ok=True)
        (pkgdir / ("%s.zip" % pkg_id)).write_bytes(buf.getvalue())
        (pkgdir / "manifest.json").write_text(
            _json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        (pkgdir / "art_plan.json").write_text(
            _json.dumps(art_plan, ensure_ascii=False, indent=2), encoding="utf-8")
        # manifest.files 声明了 refs.json：散包也落一份，别只塞在 zip 里（谁改成读目录就断）
        (pkgdir / "refs.json").write_text(
            _json.dumps(refs, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError as e:
        return jsonify({"code": 4005, "msg": "写 L-Port 收件箱失败：%s" % e}), 500

    p["push"] = {"package_id": pkg_id, "at": _anow(), "pkg_dir": str(pkgdir), "engines": engines}
    p["status"] = "pushed"
    p["updated_at"] = _anow()
    _apersist()
    return ok({
        "package_id": pkg_id, "plan_id": pid, "pkg_dir": str(pkgdir),
        "engines": engines, "ref_count": len(refs), "ref_from": ref_from,
        "zip_bytes": len(buf.getvalue()), "elapsed_ms": int((_time.perf_counter() - t0) * 1000),
        "hint": "已落 L-Port 收件箱 suli_packages/%s（art_plan.json）。",
    })


def _auto_run_lport_chain(pkg_id, pid, intent, note_out, engines):
    """投后自动跑链（对标 L-Port 前端 ArtPlanView 的编排）：发散 → 结构化 → 各引擎翻译 → 回传。

    子进程打到 L-Port 内部的 pipeline/execute 单节点口，轮询到终态再交下一节点。
    失败只打日志，不阻断已投递的包（手动点跑链仍可重跑）。
    """
    import json as _json
    import urllib.request as _urlreq
    import urllib.error as _urlerr
    import time as _ytime
    import os as _yos
    base = _yos.environ.get("LPORT_API_BASE", "http://host.docker.internal:8080").rstrip("/")

    def call(path, body=None, timeout=30):
        url = base + path
        data = _json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
        req = _urlreq.Request(url, data=data, method="POST" if data is not None else "GET",
                              headers={"Content-Type": "application/json"} if data is not None else {})
        with _urlreq.urlopen(req, timeout=timeout) as r:
            return _json.loads(r.read().decode("utf-8"))

    try:
        llm_configs = (call("/api/settings/llm/") or {}).get("data") or []
    except Exception:
        llm_configs = []
    llm_id = str(next((c.get("id") for c in llm_configs if c.get("enabled")), "") or "")
    try:
        vlm_configs = (call("/api/settings/vlm/") or {}).get("data") or []
    except Exception:
        vlm_configs = []
    vlm_id = str(next((c.get("id") for c in vlm_configs if c.get("enabled")), "") or "")

    ref_paths = []
    try:
        plans = (call("/api/pipeline/art-plans") or {}).get("data", {}).get("plans") or []
        for pl in plans:
            if pl.get("package_id") == pkg_id:
                ref_paths = pl.get("ref_paths") or []
                break
    except Exception:
        pass

    plug_by_engine = {
        "anima": "blueprint_to_anima", "novelai": "blueprint_to_novelai",
        "seedream": "blueprint_to_seedream", "gpt_image": "blueprint_to_gpt_image",
        "flux": "blueprint_to_flux", "sdxl": "blueprint_to_sdxl",
        "pony": "blueprint_to_pony", "cloud": "blueprint_to_cloud",
        "mango3": "blueprint_to_mango3",
    }

    def run_node(ntype, data, context=None):
        node_id = "n_" + ntype[:24]
        payload = {"nodes": [{"id": node_id, "type": ntype, "data": data}], "edges": [], "validate": False}
        payload["context"] = {"session_id": "suli-art-bridge", **(context or {})}
        resp = call("/api/pipeline/execute", payload, timeout=30)
        run_id = (resp or {}).get("data", {}).get("run_id") or (resp or {}).get("run_id")
        if not run_id:
            raise RuntimeError("no run_id for %s" % ntype)
        t0 = _ytime.time()
        while True:
            if _ytime.time() - t0 > 12 * 60:
                raise RuntimeError("timeout %s" % ntype)
            try:
                polled = call("/api/workflow-runs/%s/nodes" % run_id, timeout=15)
            except Exception:
                _ytime.sleep(2)
                continue
            rows = (polled or {}).get("data") or []
            nr = next((x for x in rows if str(x.get("node_id")) == node_id), None)
            if nr:
                st = str(nr.get("status") or "")
                if st == "completed":
                    out = nr.get("output_snapshot")
                    if isinstance(out, str):
                        try:
                            out = _json.loads(out)
                        except Exception:
                            pass
                    if isinstance(out, dict) and out.get("errors"):
                        raise RuntimeError("%s errors: %s" % (ntype, out.get("errors")))
                    return out
                if st in ("failed", "skipped", "cancelled"):
                    raise RuntimeError("%s %s: %s" % (ntype, st, nr.get("failure_reason") or ""))
            _ytime.sleep(2)

    out_div = None
    last_err = ""
    for attempt in range(2):
        try:
            out_div = run_node("intent_divergence", {
                "user_intent_text": intent,
                "reference_images": ref_paths,
                "user_image_instruction": note_out,
                "llm_config_id": llm_id,
                "vlm_config_id": vlm_id,
            })
            narrative = str((out_div or {}).get("narrative_text") or "").strip()
            if narrative:
                break
        except Exception as e:
            last_err = str(e)
            out_div = None
        if attempt == 0:
            import time as _tt
            _tt.sleep(8)
    narrative = str((out_div or {}).get("narrative_text") or "").strip() if out_div else ""
    if not narrative:
        narrative = (intent or "")[:2000]
    try:
        out_bp = run_node("intent_blueprint", {
            "narrative_text": narrative,
            "llm_config_id": llm_id,
        })
        bp = (out_bp or {}).get("visual_blueprint")
        if not isinstance(bp, dict):
            raise RuntimeError("blueprint empty")
        results = {}
        for eng in engines:
            plug = plug_by_engine.get(eng)
            if not plug:
                continue
            try:
                out_tr = run_node(plug, {
                    "visual_blueprint": bp,
                    "task_type": "txt2img",
                    "llm_config_id": llm_id,
                }, {"narrative_text": narrative})
                positive = str((out_tr or {}).get("prompt") or (out_tr or {}).get("positive_text_g") or "").strip()
                negative = str((out_tr or {}).get("negative_text_g") or "").strip()
                if not positive and not negative:
                    continue
                params = {}
                base_prompt = str((out_tr or {}).get("base_prompt") or "").strip()
                char_prompts = [c for c in ((out_tr or {}).get("character_prompts") or []) if c and str(c.get("prompt") or "").strip()]
                if base_prompt and char_prompts:
                    params = {"base_prompt": base_prompt, "character_prompts": char_prompts}
                if (out_tr or {}).get("quality_mode"):
                    params["quality_mode"] = (out_tr or {}).get("quality_mode")
                if (out_tr or {}).get("negative_mode"):
                    params["negative_mode"] = (out_tr or {}).get("negative_mode")
                results[eng] = {"positive": positive, "negative": negative, "params": params, "note": ""}
            except Exception:
                continue
        try:
            _p2 = _plan(pid)
            if _p2 is not None:
                _p2["push"]["auto_status"] = "done"
                _apersist()
        except Exception:
            pass
        if results:
            call("/api/pipeline/push-art-prompts-to-suli", {
                "plan_id": pid, "package_id": pkg_id, "engines": results,
                "blueprint": bp, "source": "lport:intent_chain",
            }, timeout=60)
    except Exception as e:
        import traceback as _tb
        _tb.print_exc()
        try:
            _p = _plan(pid)
            if _p is not None:
                _p["push"]["auto_status"] = "failed"
                _p["push"]["auto_err"] = str(e)[:500]
                _apersist()
        except Exception:
            pass


@bp.post("/prompts/import")
def prompts_import():
    """单图提示词回传收口（L-Port 发散/翻译/精修产物回流；语义：重传整条覆盖）。

    body: {plan_id? | package_id?, source?, engines: {<engine>: {positive*, negative?,
           params?, note?}}, blueprint?}
    → {plan_id, updated: [...], skipped: n, source, package_id}
    """
    b = request.get_json(force=True, silent=True) or {}
    pid = str(b.get("plan_id") or "").strip()
    pkg = str(b.get("package_id") or "").strip()
    p = _plan(pid) if pid else None
    if p is None and pkg:
        for row in (_ART_DB.get("plans") or []):
            if ((row.get("push") or {}).get("package_id")) == pkg:
                p = row
                break
    if p is None:
        return jsonify({"code": 4003,
                        "msg": "未找到方案：plan_id/package_id 都对不上（不新建方案，防假回执）"}), 404
    if not _plan_visible(p):
        return jsonify({"code": 4040, "msg": "方案不存在"}), 404

    raw = b.get("engines")
    if not isinstance(raw, dict) or not raw:
        return jsonify({"code": 4001, "msg": "缺字段: engines（{<engine>: {positive...}}）"}), 400

    source = (str(b.get("source") or "lport").strip()[:80]) or "lport"
    now = _anow()
    slot = _norm_slot(b.get("slot"))
    if slot and not p.get("slot"):
        p["slot"] = slot
    if slot and p.get("slot") and p.get("slot") != slot:
        return jsonify({"code": 4009,
                        "msg": "槽位不匹配：方案 %s 是 %s，回传是 %s" % (p.get("id"), p.get("slot"), slot)}), 409
    updated, skipped = [], []
    prompts = p.setdefault("prompts", {})
    for eng, val in raw.items():
        key = str(eng or "").strip().lower()
        item = val if isinstance(val, dict) else {}
        positive = _trim(item.get("positive") or item.get("prompt") or "")
        negative = _trim(item.get("negative") or "")
        if not (positive or negative):
            skipped.append(key or "(空引擎名)")
            continue  # 空正文不落，防假回执
        prompts[key] = {
            "positive": positive, "negative": negative,
            "params": item.get("params") if isinstance(item.get("params"), dict) else {},
            "note": _trim(item.get("note") or "")[:2000],
            "source": source,
            "package_id": pkg or (p.get("push") or {}).get("package_id") or "",
            "at": now,
        }
        updated.append(key)
    if isinstance(b.get("blueprint"), dict):
        p["blueprint"] = b.get("blueprint")
    if updated:
        p["status"] = "returned"
    p["updated_at"] = now
    _apersist()
    return ok({
        "plan_id": p.get("id"), "updated": updated, "skipped": len(skipped),
        "skipped_engines": skipped, "source": source,
        "package_id": pkg or (p.get("push") or {}).get("package_id") or "",
    })


# ---- A2A 生产协作（Atelier 只提议；用户点击后才签发批文）----

def _production_error(exc):
    payload = {"code": exc.code, "msg": exc.message}
    if exc.data:
        payload["data"] = exc.data
    return jsonify(payload), exc.http_status


def _mark_plan_production(plan, job):
    if not isinstance(job, dict):
        return
    plan["production"] = {
        "task_id": job.get("task_id") or job.get("job_id"),
        "job_id": job.get("job_id"),
        "status": job.get("status"),
        "feasibility": job.get("feasibility"),
        "capacity": job.get("capacity") or {},
        "artifact": job.get("artifact"),
        "receipt": job.get("receipt") or {},
        "updated_at": _anow(),
    }
    _apersist()


@bp.post("/plans/<plan_id>/production/submit")
def production_submit(plan_id):
    """提交任务单。能不能执行、什么时候执行由 L-Port 判断，这里只交单。"""
    from ..services import production_service
    p = _plan(plan_id)
    if p is None:
        return jsonify({"code": 4040, "msg": "方案不存在"}), 404
    body = request.get_json(force=True, silent=True) or {}
    body["origin"] = _order_origin(p)
    try:
        job = production_service.submit(p, body)
    except production_service.ProductionError as exc:
        return _production_error(exc)
    _mark_plan_production(p, job)
    return ok(job)


@bp.get("/plans/<plan_id>/production")
def production_status(plan_id):
    from ..services import production_service
    p = _plan(plan_id)
    if p is None:
        return jsonify({"code": 4040, "msg": "方案不存在"}), 404
    try:
        job = production_service.status(plan_id=plan_id)
    except production_service.ProductionError as exc:
        if exc.http_status == 404:
            return ok({"plan_id": plan_id, "status": "none", "job_id": ""})
        return _production_error(exc)
    _mark_plan_production(p, job)
    return ok(job)


@bp.get("/production/orders")
def production_orders():
    """任务单列表：只读 Atelier 自己的账本，全按 Task_ID 一套算。"""
    from ..services import production_orders

    raw = production_orders.local_snapshot()
    items = []
    for source in raw.get("items") or []:
        order = dict(source)
        plan = _plan(str(order.get("plan_id") or ""))
        if plan is None or not _plan_visible(plan):
            continue
        origin = _order_origin(plan)
        order.update({
            "title": origin.get("plan_title") or origin.get("project_name")
                     or order.get("plan_id") or order.get("job_id"),
            "project_id": origin.get("project_id") or "",
            "project_name": origin.get("project_name") or "",
            "plan_title": origin.get("plan_title") or "",
            "origin": origin,
        })
        _order_media(order)
        items.append(order)

    data = production_orders.view(
        items,
        status=request.args.get("status") or "",
        project_id=request.args.get("project_id") or "",
        q=request.args.get("q") or "",
        limit=request.args.get("limit") or 50,
        offset=request.args.get("offset") or 0,
    )
    return ok(data)


@bp.get("/production/orders/<job_id>/image")
def production_order_image(job_id):
    """成图：本地账本里有直接同源出，没有就 404。"""
    from flask import redirect
    from ..services import production_service

    job = production_service.get_job(job_id)
    if not job:
        return jsonify({"code": 4040, "msg": "任务单不存在"}), 404
    plan = _plan(str(job.get("plan_id") or ""))
    if plan is None or not _plan_visible(plan):
        return jsonify({"code": 4040, "msg": "任务单不存在"}), 404
    artifact = (job.get("result") or {}).get("artifact") or {}
    url = str(artifact.get("url") or "").strip()
    if not url:
        return jsonify({"code": 4041, "msg": "该任务单还没有成图"}), 404
    return redirect(url)


@bp.get("/production/orders/<job_id>")
def production_order_detail(job_id):
    from ..services import production_service

    job = production_service.get_job(job_id)
    if not job:
        return jsonify({"code": 4040, "msg": "任务单不存在"}), 404
    plan = _plan(str(job.get("plan_id") or ""))
    if plan is None or not _plan_visible(plan):
        return jsonify({"code": 4040, "msg": "任务单不存在"}), 404
    order = production_service.project(job)
    origin = _order_origin(plan)
    order.update({
        "title": origin.get("plan_title") or origin.get("project_name")
                 or order.get("plan_id") or order.get("job_id"),
        "project_id": origin.get("project_id") or "",
        "project_name": origin.get("project_name") or "",
        "plan_title": origin.get("plan_title") or "",
        "origin": origin,
    })
    _order_media(order)
    return ok(order)


@bp.get("/production/jobs")
def production_jobs():
    """制作单历史列表；只读账本，不轮询 L-Port。"""
    from ..services import production_service
    plan_id = str(request.args.get("plan_id") or "").strip()
    if not plan_id:
        return jsonify({"code": 4001, "msg": "缺 query: plan_id"}), 400
    jobs = production_service.list_for_plan(plan_id, request.args.get("limit") or 10)
    return ok({"plan_id": plan_id, "jobs": jobs})


@bp.post("/production/events")
def production_events():
    """L-Port 任务终态回调：服务签名，不代表用户授权。

    L-Port 只负责发“任务已到终态”的信号；Atelier 收到后回查一次 L-Port
    状态，完成成图下载与回执登记。回调失败时 UI 轮询仍能兜底。
    """
    from ..services import lport_a2a, production_service
    raw = request.get_data(cache=True)
    token = str(request.headers.get("X-A2A-Token") or "")
    if token != lport_a2a.SERVICE_TOKEN:
        return jsonify({"code": 4010, "msg": "A2A 服务 token 无效"}), 401
    signature = str(request.headers.get("X-A2A-Signature") or "")
    if not lport_a2a.verify_callback(raw, signature):
        return jsonify({"code": 4030, "msg": "回调签名无效"}), 403
    try:
        body = json.loads(raw.decode("utf-8") or "{}")
    except Exception:
        return jsonify({"code": 4001, "msg": "回调 body 不是 JSON"}), 400
    job_id = str((body or {}).get("job_id") or "").strip()
    if not job_id:
        return jsonify({"code": 4001, "msg": "缺字段: job_id"}), 400
    try:
        sent_at = int((body or {}).get("sent_at") or 0)
    except Exception:
        sent_at = 0
    if abs(time.time() - sent_at) > 600:
        return jsonify({"code": 4031, "msg": "回调时间戳过期"}), 403
    try:
        job = production_service.status(None, job_id)
    except production_service.ProductionError as exc:
        return _production_error(exc)
    plan = _plan(str(job.get("plan_id") or ""))
    if plan is not None:
        _mark_plan_production(plan, job)
    return ok({"job_id": job_id, "status": job.get("status"), "receipt": job.get("receipt") or {}})


@bp.get("/production/pending")
def production_pending():
    """Agent 聊天页的待确认制作卡：只读账本，不轮询 L-Port。

    `?plan_id=` 只看该方案，避免并行讨论时弹别的方案的卡；
    不带时按全局最近一张，且只认 max_age_hours 内的报价。
    只返回确认卡需要的字段，不把 brief / prompt 等创作内容暴露给列表接口。
    """
    from ..services import production_service
    job = production_service.latest_pending(request.args.get("plan_id") or "")
    if not job:
        return ok({"job": None, "plan": None})
    plan = _plan(str(job.get("plan_id") or "")) or {}
    card = {
        key: job.get(key)
        for key in (
            "task_id", "task_ref", "job_id", "plan_id", "status", "task_order",
            "error", "created_at", "updated_at",
        )
    }
    card["task_id"] = job.get("task_id") or job.get("job_id")
    return ok({
        "job": card,
        "plan": {
            "id": plan.get("id") or job.get("plan_id"),
            "title": plan.get("title") or "",
        },
    })


@bp.get("/production/<job_id>")
def production_job_status(job_id):
    from ..services import production_service
    try:
        return ok(production_service.status(task_id=job_id))
    except production_service.ProductionError as exc:
        return _production_error(exc)


def _task_operation(task_id, action):
    """任务单操作只认 Task_ID：取消 / 暂停 / 继续 / 重试是同一套东西。"""
    from ..services import production_service
    try:
        job = getattr(production_service, action)(task_id)
    except production_service.ProductionError as exc:
        return _production_error(exc)
    return ok(job)


@bp.post("/production/tasks/<task_id>/cancel")
def production_task_cancel(task_id):
    return _task_operation(task_id, "cancel")


@bp.post("/production/tasks/<task_id>/pause")
def production_task_pause(task_id):
    return _task_operation(task_id, "pause")


@bp.post("/production/tasks/<task_id>/resume")
def production_task_resume(task_id):
    return _task_operation(task_id, "resume")


@bp.post("/production/tasks/<task_id>/retry")
def production_task_retry(task_id):
    return _task_operation(task_id, "retry")


@bp.post("/production/tasks/<task_id>/reply")
def production_task_reply(task_id):
    """回答 L-Port 的提问；单子在 blocked 时才有话可回。"""
    from ..services import production_service
    body = request.get_json(silent=True) or {}
    try:
        job = production_service.reply(task_id, body.get("text"))
    except production_service.ProductionError as exc:
        return _production_error(exc)
    return ok(job)

