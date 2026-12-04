"""产物索引：从各业务真源派生只读产物卡。

产物不是新真源：故事、集、剧本、镜、角色、美术方案、漫画剧本仍由各域
`_persist()` / `disk_store` 持有；本模块只做索引与摘要，丢失可重建。
"""
from __future__ import annotations

import hashlib
import json
import re
import time
from datetime import datetime, timezone

from .disk_store import load, save

INDEX_FILE = "artifact_index.json"
_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")

_TYPE_PREFIX = {
    "story_draft": "DRAFT",
    "story_confirmed": "STORY",
    "episode": "EP",
    "screenplay": "SCR",
    "shot": "SHOT",
    "character": "CHAR",
    "art_plan": "PLAN",
    "comic_page": "COMIC",
    "receipt": "RCPT",
}

_STAGE_LABELS = {
    "draft": "草案",
    "approved": "方向敲定",
    "delivered": "已交付",
    "registered": "已登记",
}

_TYPE_LABELS = {
    "story_draft": "故事草稿",
    "story_confirmed": "已确认方向",
    "episode": "集",
    "screenplay": "剧本",
    "shot": "分镜",
    "character": "角色",
    "art_plan": "美术方案",
    "comic_page": "漫画剧本",
    "receipt": "历史回执",
}


def _now_ms():
    return int(time.time() * 1000)


def _hash8(value):
    return hashlib.sha256(str(value or "").encode("utf-8")).hexdigest()[:8]


def _safe_source(value):
    text = str(value or "").strip()
    if text and _ID_RE.match(text):
        return text
    return "H-" + _hash8(text)


def _artifact_id(kind, value):
    prefix = _TYPE_PREFIX.get(kind, "ART")
    body = "ART-%s-%s" % (prefix, _safe_source(value))
    if len(body) <= 64:
        return body
    return "ART-%s-%s" % (prefix, _hash8(value))


def _ms(value):
    if isinstance(value, bool) or value in (None, ""):
        return 0
    if isinstance(value, (int, float)):
        return int(value)
    text = str(value).strip()
    try:
        return int(float(text))
    except (ValueError, TypeError):
        pass
    try:
        dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return int(dt.timestamp() * 1000)
    except (ValueError, TypeError):
        return 0


def _text(value, limit=240):
    return str(value or "").strip()[:limit]


def _dict(value):
    return value if isinstance(value, dict) else {}


def _projects():
    doc = load("projects_db.json", {"items": []})
    return [x for x in (doc.get("items") or []) if isinstance(x, dict)]


def _project_index():
    by_episode = {}
    by_id = {}
    for p in _projects():
        pid = _text(p.get("id"), 64)
        if not pid:
            continue
        by_id[pid] = p
        for eid in p.get("episode_ids") or []:
            if eid:
                by_episode[str(eid)] = pid
    return by_episode, by_id


def _episode_title(eid, ep, project):
    title = _text(ep.get("title"), 200)
    if title:
        return title
    if project:
        titles = _dict(project.get("episode_titles"))
        if titles.get(eid):
            return _text(titles[eid], 200)
    return eid


def _stage(ep):
    raw = str(ep.get("stage") or "").strip()
    if raw in _STAGE_LABELS:
        return raw
    return "approved" if str(ep.get("verdict") or "") == "PASS" else "draft"


def _base(kind, source_id, title, summary, *, project_id="", episode_id="",
          status="", updated_at=0, branch_label="", refine_url="", payload=None,
          source=None):
    item = {
        "id": _artifact_id(kind, source_id),
        "type": kind,
        "type_label": _TYPE_LABELS.get(kind, kind),
        "title": _text(title, 240),
        "summary": _text(summary, 400),
        "project_id": _text(project_id, 64),
        "episode_id": _text(episode_id, 64),
        "status": _text(status, 32),
        "updated_at": int(updated_at or 0),
        "branch_label": _text(branch_label, 8),
        "refine_url": _text(refine_url, 300),
        "source": source or {"kind": kind, "id": str(source_id)},
        "payload": payload or {},
    }
    return item


def _episode_artifacts(project_by_episode, projects_by_id, shots_by_episode):
    from .repo import episodes_map
    from ..api.scriptboard import stage_of

    rows = []
    episodes = episodes_map()
    for eid, ep in episodes.items():
        if not isinstance(ep, dict):
            continue
        pid = _text(ep.get("project_id"), 64) or project_by_episode.get(eid, "")
        project = projects_by_id.get(pid) or {}
        title = _episode_title(eid, ep, project)
        stage = stage_of(eid, ep)
        shots = shots_by_episode.get(eid, [])
        rows.append(_base(
            "episode", eid, title,
            "%s · %d 镜" % (_STAGE_LABELS.get(stage, stage), len(shots)),
            project_id=pid, episode_id=eid, status=stage,
            updated_at=_ms(ep.get("updated_at") or ep.get("stage_at")),
            refine_url="/script/director" if pid else "/script/board",
            payload={
                "episode_id": eid, "project_id": pid, "title": title,
                "stage": stage, "stage_label": _STAGE_LABELS.get(stage, stage),
                "shot_count": len(shots),
                "has_outline": bool(_text(ep.get("outline_md"), 1)),
                "has_screenplay": bool(_text(ep.get("screenplay_md"), 1)),
            },
            source={"kind": "episode", "id": eid},
        ))
        screenplay = str(ep.get("screenplay_md") or "")
        if screenplay.strip():
            rows.append(_base(
                "screenplay", eid, "剧本 · " + title,
                "%d 字" % len(screenplay),
                project_id=pid, episode_id=eid, status=stage,
                updated_at=_ms(ep.get("updated_at") or ep.get("stage_at")),
                refine_url="/script/board",
                payload={
                    "episode_id": eid, "project_id": pid,
                    "excerpt": screenplay[:2000], "chars": len(screenplay),
                },
                source={"kind": "screenplay", "id": eid},
            ))
    return rows


def _shot_artifacts(project_by_episode):
    from .repo import shots_map
    rows = []
    for sid, shot in shots_map().items():
        if not isinstance(shot, dict):
            continue
        eid = _text(shot.get("episode_id"), 64)
        pid = project_by_episode.get(eid, "")
        duty = _text(shot.get("duty"), 240)
        duration = shot.get("duration_s")
        crop = _text(shot.get("crop") or shot.get("shot_size"), 32)
        summary = " · ".join(x for x in [
            ("%ss" % duration) if duration not in (None, "") else "",
            crop,
        ] if x)
        rows.append(_base(
            "shot", sid, duty or sid, summary or "分镜",
            project_id=pid, episode_id=eid, status="shot",
            updated_at=_ms(shot.get("updated_at") or shot.get("created_at")),
            refine_url="/script/board",
            payload={k: shot.get(k) for k in (
                "id", "episode_id", "ord", "duty", "duty_en", "duration_s",
                "crop", "camera", "sound", "gen_mode", "key_text_en",
            ) if k in shot},
            source={"kind": "shot", "id": sid},
        ))
    return rows


def _story_artifacts():
    doc = load("story_db.json", {"drafts": [], "confirmed": []})
    rows = []
    for idx, draft in enumerate(doc.get("drafts") or []):
        if not isinstance(draft, dict):
            continue
        direction = _text(draft.get("dir"), 40)
        code = chr(65 + idx)
        logline = _text(draft.get("logline"), 240)
        beats = draft.get("beats") if isinstance(draft.get("beats"), list) else []
        source_id = "|".join([code, direction, logline, json.dumps(beats, ensure_ascii=False, sort_keys=True)]) or str(idx)
        rows.append(_base(
            "story_draft", source_id, "方向 " + (direction or code), logline or "故事草稿",
            status="draft", branch_label=code, refine_url="/script/story",
            payload={"dir": direction, "logline": logline, "beats": beats[:8]},
            source={"kind": "story_draft", "id": source_id},
        ))
    for pick in doc.get("confirmed") or []:
        if not isinstance(pick, dict):
            continue
        pid = _text(pick.get("project_id"), 64)
        logline = _text(pick.get("logline") or pick.get("title"), 240)
        source_id = pick.get("id") or logline or "confirmed"
        rows.append(_base(
            "story_confirmed", source_id, logline or "已确认方向",
            _text(pick.get("angle") or pick.get("dir"), 80) or "confirmed",
            project_id=pid, status="confirmed", refine_url="/script/story",
            payload={k: pick.get(k) for k in (
                "id", "logline", "angle", "dir", "beats", "cast",
            ) if k in pick},
            source={"kind": "story_confirmed", "id": source_id},
        ))
    return rows


def _character_artifacts():
    from .repo import chars_map
    from .repo import slot_prompts_map
    rows = []
    for cid, c in chars_map().items():
        if not isinstance(c, dict):
            continue
        slots = sum(1 for k in slot_prompts_map() if k and k[0] == cid)
        rows.append(_base(
            "character", cid, c.get("name") or cid,
            _text(c.get("identity") or c.get("face"), 200) or "角色设定",
            project_id=_text(c.get("project_id"), 64),
            status="character",
            updated_at=_ms(c.get("updated_at") or c.get("created_at")),
            refine_url="/character",
            payload={
                "id": cid, "name": c.get("name"), "project_id": c.get("project_id"),
                "identity": c.get("identity"), "hairstyle": c.get("hairstyle"),
                "face": c.get("face"), "physique": c.get("physique"),
                "anchor_en": c.get("anchor_en"), "slot_count": slots,
            },
            source={"kind": "character", "id": cid},
        ))
    return rows


def _art_artifacts(project_by_episode, shot_to_episode):
    art = load("art_db.json", {"plans": [], "comics": {}})
    rows = []
    for plan in art.get("plans") or []:
        if not isinstance(plan, dict):
            continue
        pid = _text(plan.get("project_id"), 64)
        eid = _text(plan.get("episode_id"), 64)
        shot_id = _text(plan.get("shot_id"), 64)
        page = _dict(plan.get("page"))
        if not eid:
            eid = _text(page.get("episode_id"), 64) or shot_to_episode.get(shot_id, "")
        if not pid and eid:
            pid = project_by_episode.get(eid, "")
        prompts = _dict(plan.get("prompts"))
        rows.append(_base(
            "art_plan", plan.get("id") or _hash8(plan.get("title")),
            plan.get("title") or "美术方案",
            _text(plan.get("intent_text") or plan.get("note"), 240) or "单图 / 漫画方案",
            project_id=pid, episode_id=eid, status=plan.get("status") or "draft",
            updated_at=_ms(plan.get("updated_at") or plan.get("created_at")),
            refine_url="/art",
            payload={
                "id": plan.get("id"), "title": plan.get("title"),
                "project_id": pid, "episode_id": eid, "shot_id": shot_id,
                "tier": plan.get("tier"),
                "page_mode": plan.get("page_mode"), "prompt_engines": sorted(prompts.keys()),
                "prompt_count": len(prompts), "status": plan.get("status"),
            },
            source={"kind": "art_plan", "id": plan.get("id") or ""},
        ))
    for eid, comic in (art.get("comics") or {}).items():
        if not isinstance(comic, dict):
            continue
        panels = comic.get("panels") if isinstance(comic.get("panels"), list) else []
        rows.append(_base(
            "comic_page", eid, comic.get("title") or ("%s 漫画剧本" % eid),
            "%d 格" % len(panels),
            project_id=project_by_episode.get(eid, ""), episode_id=eid,
            status="comic", updated_at=_ms(comic.get("updated_at")),
            refine_url="/studio?tab=comic",
            payload={
                "episode_id": eid, "title": comic.get("title"),
                "premise": _text(comic.get("premise"), 1000),
                "style_hint": _text(comic.get("style_hint"), 500),
                "panel_count": len(panels),
            },
            source={"kind": "comic_page", "id": eid},
        ))
    return rows


def _receipt_artifacts(project_by_episode):
    doc = load("receipts_db.json", {"items": []})
    rows = []
    for idx, item in enumerate(doc.get("items") or []):
        if not isinstance(item, dict):
            continue
        eid = _text(item.get("episode_id"), 64)
        pid = _text(item.get("project_id"), 64) or project_by_episode.get(eid, "")
        package = _text(item.get("package_id"), 80)
        shot = _text(item.get("shot_id"), 80)
        created = _ms(item.get("created_at"))
        source_id = "%s|%s|%s|%s|%s" % (package, shot, item.get("status", ""), created, idx)
        rows.append(_base(
            "receipt", source_id, "回执 · " + (shot or package or "历史"),
            _text(item.get("status"), 80) or "历史回执",
            project_id=pid, episode_id=eid, status=item.get("status") or "receipt",
            updated_at=created, refine_url="",
            payload={k: item.get(k) for k in (
                "package_id", "shot_id", "task_id", "engine", "provider",
                "status", "deviations", "form", "created_at",
            ) if k in item},
            source={"kind": "receipt", "id": source_id},
        ))
    return rows


def build_index(persist=True):
    """从当前真源重建索引；返回完整 items。"""
    from .repo import shots_map

    project_by_episode, projects_by_id = _project_index()
    shots = shots_map()
    shots_by_episode = {}
    shot_to_episode = {}
    for sid, shot in shots.items():
        if not isinstance(shot, dict):
            continue
        eid = _text(shot.get("episode_id"), 64)
        if eid:
            shots_by_episode.setdefault(eid, []).append(shot)
            shot_to_episode[str(sid)] = eid
    for rows in shots_by_episode.values():
        rows.sort(key=lambda s: (s.get("ord", 0), s.get("id", "")))

    items = []
    items.extend(_story_artifacts())
    items.extend(_episode_artifacts(project_by_episode, projects_by_id, shots_by_episode))
    items.extend(_shot_artifacts(project_by_episode))
    items.extend(_character_artifacts())
    items.extend(_art_artifacts(project_by_episode, shot_to_episode))
    items.extend(_receipt_artifacts(project_by_episode))

    # 同一真源若被不同路径重复派生，保留先出现的条目。
    unique = {}
    for item in items:
        unique.setdefault(item["id"], item)
    items = list(unique.values())
    items.sort(key=lambda x: (x.get("updated_at") or 0, x.get("type", ""), x.get("title", "")))
    items.reverse()

    if persist:
        save(INDEX_FILE, {"version": 1, "built_at": _now_ms(), "items": items})
    return items


def _projection(item):
    return {k: item.get(k) for k in (
        "id", "type", "type_label", "title", "summary", "project_id",
        "episode_id", "status", "updated_at", "branch_label", "refine_url",
    ) if k in item}


def list_artifacts(project_id="", episode_id="", artifact_type="", limit=80,
                   include_unscoped=False):
    project_id = str(project_id or "").strip()
    episode_id = str(episode_id or "").strip()
    artifact_type = str(artifact_type or "").strip()
    try:
        limit = max(1, min(int(limit or 80), 200))
    except (TypeError, ValueError):
        limit = 80
    items = build_index(persist=True)
    if project_id:
        items = [x for x in items if x.get("project_id") == project_id
                 or (include_unscoped and not x.get("project_id")
                     and x.get("type") in ("story_draft", "story_confirmed"))]
    if episode_id:
        items = [x for x in items if x.get("episode_id") == episode_id]
    if artifact_type:
        items = [x for x in items if x.get("type") == artifact_type]
    return [_projection(x) for x in items[:limit]]


def get_artifact(artifact_id):
    artifact_id = str(artifact_id or "").strip()
    if not artifact_id:
        return None
    for item in build_index(persist=True):
        if item.get("id") == artifact_id:
            return item
    return None
