"""任务单本体：把方案翻译成「资源 + 需求」。

纯函数：不读 DB、不发网络、不依赖 Flask，单独 import 就能打印检查。
资源只描述本体（url / name / mime / note），**不写用途**——哪张当底图、
哪份当设定、能不能当风格参考，是接收方读完 intent 后自己的判断。
"""
import os
from urllib.parse import quote as _urlquote

ASSET_BASE = os.getenv("ATELIER_ASSET_BASE", "http://suli-anime-backend:5001").rstrip("/")
MAX_RESOURCES = 8

_KIND_MIME = {
    "image": "image/*", "video": "video/*", "audio": "audio/*",
    "text": "text/*", "doc": "text/*", "pdf": "application/pdf",
}


def asset_url(raw):
    """方案里的资源引用 → 可被对方取到的地址。

    uploads 路径按文件名转服务地址，**不按扩展名筛**：设定图、文风文档、
    参考短片都是资源。已是 http(s) 的原样透传。
    """
    value = str(raw or "").strip()
    if not value:
        return ""
    if value.startswith(("http://", "https://")):
        return value
    name = os.path.basename(value)
    if not name or name.startswith("."):
        return ""
    return "%s/api/v1/art/assets/%s" % (ASSET_BASE, _urlquote(name))


def collect_resources(plan, body=None):
    """方案里能拿出来的资源：上一版成图 + 方案挂的素材。

    `include_last_artifact` 只决定要不要把上一版带过去，不决定它干什么用。
    同名资源按地址去重，顺序即优先级。
    """
    body = body or {}
    plan = plan or {}
    resources = []
    seen = set()

    artifact = (plan.get("production") or {}).get("artifact") or {}
    if body.get("include_last_artifact", True) and artifact.get("url"):
        url = asset_url(artifact.get("url"))
        if url:
            seen.add(url)
            resources.append({"url": url, "name": "上一版成图", "mime": "image/*"})

    for item in list(plan.get("resources") or []) + list(plan.get("ref_images") or []):
        if isinstance(item, dict):
            url = asset_url(item.get("url") or item.get("path"))
            name = str(item.get("name") or "")
            note = str(item.get("note") or "")
            mime = str(item.get("mime") or "")
            if not mime:
                mime = _KIND_MIME.get(str(item.get("kind") or "").strip().lower(), "")
        else:
            url, name, note, mime = asset_url(item), "", "", ""
        if not url or url in seen:
            continue
        seen.add(url)
        res = {"url": url}
        if name:
            res["name"] = name
        if mime:
            res["mime"] = mime
        if note:
            res["note"] = note
        resources.append(res)
    return resources[:MAX_RESOURCES]


def _batch(raw):
    try:
        return max(1, int(raw))
    except (TypeError, ValueError):
        return 1


def build_job_request(plan, body=None):
    """方案 → 任务单（1.2 形态）：intent + resources + constraints。

    意图取方案原文；body 里的显式提示词优先，方便 agent 在报价前微调。
    """
    body = body or {}
    plan = plan or {}
    text = str(plan.get("intent_text") or "").strip()
    intent = {
        "text": text,
        "positive": str(body.get("positive_prompt") or plan.get("positive_prompt") or text).strip(),
        "negative": str(body.get("negative_prompt") or plan.get("negative_prompt") or "").strip(),
        "aspect": str(body.get("aspect") or plan.get("aspect") or "3:4").strip(),
        "must_keep": [str(x).strip() for x in (plan.get("must_keep") or []) if str(x).strip()],
        "must_avoid": [str(x).strip() for x in (plan.get("must_avoid") or []) if str(x).strip()],
    }
    constraints_in = body.get("constraints") if isinstance(body.get("constraints"), dict) else {}
    constraints = {
        "batch": _batch(constraints_in.get("batch")),
        "max_cost": constraints_in.get("max_cost", 0),
        "deadline_sec": constraints_in.get("deadline_sec", 1800),
        "quality_floor": str(constraints_in.get("quality_floor") or "draft"),
        "allow_cloud": bool(constraints_in.get("allow_cloud")),
    }
    request = {"intent": intent, "resources": collect_resources(plan, body),
               "constraints": constraints}
    template_id = str(body.get("template_id") or plan.get("template_id") or "").strip()
    if template_id:
        request["template_id"] = template_id
    return request
