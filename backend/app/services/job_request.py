"""任务单本体：四个字段，不多不少。

    Task_ID          任务单标识
    Task_Description 一句话任务描述
    Task_Doc         详细说明，markdown 文本，内容不固定，由下单 agent 自由填写
    Task_Sources     文件类资源列表

纯函数：不读 DB、不发网络、不依赖 Flask，单独 import 就能打印检查。
资源只描述本体（url / name / mime / note），**不写用途**——哪张当底图、
哪份当设定，由接收方读完 Task_Doc 后自己判断。
"""
import os
from urllib.parse import quote as _urlquote

ASSET_BASE = os.getenv("ATELIER_ASSET_BASE", "http://suli-anime-backend:5001").rstrip("/")
MAX_SOURCES = 8
DESCRIPTION_LIMIT = 60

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


def collect_sources(plan, body=None):
    """Task_Sources：上一版成图 + 方案挂的素材。

    `include_last_artifact` 只决定要不要把上一版带过去，不决定它干什么用。
    按地址去重，顺序即优先级。
    """
    body = body or {}
    plan = plan or {}
    sources = []
    seen = set()

    artifact = (plan.get("production") or {}).get("artifact") or {}
    if body.get("include_last_artifact", True) and artifact.get("url"):
        url = asset_url(artifact.get("url"))
        if url:
            seen.add(url)
            sources.append({"url": url, "name": "上一版成图", "mime": "image/*"})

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
        entry = {"url": url}
        if name:
            entry["name"] = name
        if mime:
            entry["mime"] = mime
        if note:
            entry["note"] = note
        sources.append(entry)
    return sources[:MAX_SOURCES]


def compose_description(plan, body=None):
    """Task_Description：一句话。显式给的优先，其次方案标题，最后截意图首句。"""
    body = body or {}
    raw = " ".join(str(body.get("task_description") or "").split())
    if raw:
        return raw[:DESCRIPTION_LIMIT]
    title = " ".join(str((plan or {}).get("title") or "").split())
    if title:
        return title[:DESCRIPTION_LIMIT]
    text = " ".join(str((plan or {}).get("intent_text") or "").split())
    if not text:
        return ""
    head = text.split("。")[0].split("，")[0]
    return head[:DESCRIPTION_LIMIT]


def compose_doc(plan, body=None):
    """Task_Doc：markdown 详细说明。

    下单 agent 写了就原样用；没写就用方案里的意图 / 约束拼一份底稿，
    保证任务单永远有可读的详细说明，而不是空字段。
    """
    body = body or {}
    raw = str(body.get("task_doc") or "").strip()
    if raw:
        return raw

    plan = plan or {}
    lines = ["# %s" % (plan.get("title") or "任务单"), ""]
    text = str(plan.get("intent_text") or "").strip()
    if text:
        lines += ["## 画面意图", "", text, ""]
    # 点了名的角色单列一段：接收方靠这段对 LoRA，不靠猜。
    chars = [item for item in (plan.get("characters") or [])
             if isinstance(item, dict) and str(item.get("name") or "").strip()]
    if chars:
        lines += ["## 角色", ""]
        for item in chars:
            name = str(item.get("name") or "").strip()
            ip = str(item.get("ip") or "").strip()
            lines.append("- %s（%s）" % (name, ip) if ip else "- %s" % name)
        lines.append("")
    keep = [str(x).strip() for x in (plan.get("must_keep") or []) if str(x).strip()]
    if keep:
        lines += ["## 必须保留", *["- %s" % x for x in keep], ""]
    avoid = [str(x).strip() for x in (plan.get("must_avoid") or []) if str(x).strip()]
    if avoid:
        lines += ["## 必须避免", *["- %s" % x for x in avoid], ""]
    aspect = str(body.get("aspect") or plan.get("aspect") or "3:4").strip()
    lines += ["## 画幅", "", aspect, ""]
    note = str(body.get("note") or "").strip()
    if note:
        lines += ["## 补充", "", note, ""]
    return "\n".join(lines).strip()


def build_task(plan, body=None, task_id=""):
    """方案 → 任务单四字段。"""
    return {
        "Task_ID": str(task_id or ""),
        "Task_Description": compose_description(plan, body),
        "Task_Doc": compose_doc(plan, body),
        "Task_Sources": collect_sources(plan, body),
    }
