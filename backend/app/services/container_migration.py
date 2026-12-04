"""项目容器的一次性数据迁移。

旧数据里角色是全局库，项目只是顶栏上的一个过滤器；项目本身也没有封面/题记。
这个迁移做三件事，并且只在还缺少归属字段时执行：

1. 给每个角色补 `project_id`，优先按角色身份里出现的项目名匹配，匹配不到落到最早的项目；
2. 第一次迁移时，如果项目没有封面，用所属角色已有的头像补一张项目封面；
3. 如果项目还没有题记，且所属角色的身份里明确提到了项目名，就把这段身份作为题记。

迁移直接操作两个 JSON 真源，并把结果同步回蓝图的模块级缓存，避免启动后内存里还是旧数据。
"""
from __future__ import annotations

import re

from .disk_store import load, save


def _clean(value):
    return str(value or "").strip()


def _project_tokens(name):
    parts = re.split(r"[·•・/|—\-\s]+", _clean(name))
    return [p for p in parts if len(p) >= 2 and p.lower() not in {"概念片", "演示", "项目"}]


def _match_project(character, projects):
    text = f"{_clean(character.get('name'))} {_clean(character.get('identity'))}"
    best = None
    best_len = 0
    for project in projects:
        for token in _project_tokens(project.get("name")):
            if token in text and len(token) > best_len:
                best = project
                best_len = len(token)
    if best:
        return best
    return min(projects, key=lambda p: (int(p.get("created_at") or 0), _clean(p.get("id"))))


def _identity_mentions_project(character, project):
    text = _clean(character.get("identity"))
    if not text:
        return False
    return any(token in text for token in _project_tokens(project.get("name")))


def run_container_migrations():
    projects_doc = load("projects_db.json", {"items": []})
    chars_doc = load("character_db.json", {})
    projects = projects_doc.get("items") if isinstance(projects_doc, dict) else []
    chars = chars_doc.get("chars") if isinstance(chars_doc, dict) else {}
    if not isinstance(projects, list) or not isinstance(chars, dict) or not projects:
        return

    valid_ids = {_clean(p.get("id")) for p in projects if isinstance(p, dict) and _clean(p.get("id"))}
    assigned_any = False
    for character in chars.values():
        if not isinstance(character, dict):
            continue
        current = _clean(character.get("project_id"))
        if current and current in valid_ids:
            continue
        target = _match_project(character, [p for p in projects if isinstance(p, dict)])
        character["project_id"] = _clean(target.get("id")) if target else ""
        assigned_any = True

    project_changed = False
    if assigned_any:
        for project in projects:
            if not isinstance(project, dict):
                continue
            pid = _clean(project.get("id"))
            owned = [c for c in chars.values() if isinstance(c, dict) and _clean(c.get("project_id")) == pid]
            owned.sort(key=lambda c: int(c.get("updated_at") or 0), reverse=True)
            if not _clean(project.get("cover_url")):
                for character in owned:
                    avatar = _clean(character.get("avatar_path"))
                    if avatar:
                        project["cover_url"] = f"/api/images/{avatar}"
                        project_changed = True
                        break
            if not _clean(project.get("logline")):
                for character in owned:
                    if _identity_mentions_project(character, project):
                        project["logline"] = _clean(character.get("identity"))[:240]
                        project_changed = True
                        break

    if assigned_any:
        save("character_db.json", chars_doc)
    if project_changed:
        save("projects_db.json", projects_doc)

    # 同步蓝图模块缓存；角色子表没有变，只换 chars 主表引用即可。
    try:
        from ..api import projects as projects_api
        projects_api._STORE = projects_doc
    except Exception:
        pass
    try:
        from ..api import character as character_api
        character_api._CHARS = chars
    except Exception:
        pass
