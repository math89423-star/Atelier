"""小说生成服务：大纲与章节正文走文本模型，失败回本地模板。

只产出文本，不写库：
- 项目 / 集号由前端调 projects 路由建立；
- 章节由前端确认后调 scriptboard 路由落库。

这样“会话 Agent 真实创作”的写操作仍留在用户确认与现有领域接口，
生成服务本身可重试、可换模型，不持有第二套存储。
"""
from __future__ import annotations

import json
import re

CHAPTER_MIN = 1200
CHAPTER_MAX = 6000
CHAPTERS_MIN = 5
CHAPTERS_MAX = 20


def _clean(value, limit):
    return str(value or "").strip()[:limit]


def _cjk_count(text):
    return len(re.findall(r"[\u3400-\u9fff]", str(text or "")))


def _chat(prompt, timeout=180):
    """调当前文本模型；返回 (text, engine)。失败抛异常，由调用方回退。"""
    from .llm_opencode import llm_cfg, _post

    cfg = llm_cfg()
    if cfg.get("provider") == "llamacpp":
        if not cfg.get("model"):
            raise ValueError("LLM 未启用：llama.cpp 模型名为空")
        from .llm_opencode import _post_openai
        return _post_openai(cfg["base"], cfg["key"], cfg["model"],
                            [{"role": "user", "content": prompt}], timeout=timeout), "llamacpp"
    model = re.sub(r"^opencode-go/", "", (cfg.get("model") or "").strip())
    if not cfg.get("key") or not model:
        raise ValueError("LLM 未启用：缺 key 或模型")
    return _post(cfg["base"], cfg["key"], model, prompt,
                 timeout=timeout, effort=cfg.get("effort", "")), model


def _outline_template(idea, title, chapters, target_chars):
    """无模型时的可运行骨架：每章仍有独立 event / turn / hook，不是空占位。"""
    base = (idea or "一封没有寄出的信").strip()
    if title:
        name = title
    elif "信" in base:
        name = "潮汐邮局"
    elif "雨" in base:
        name = "雨停之前"
    else:
        name = "未寄出的夏天"

    beats = [
        ("来信", "主角在日常里收到一件不该出现的东西，第一次看见旧事的裂缝。", "把日常推到门口", "东西上有失踪者的痕迹"),
        ("门", "主角循线找到一处只在一定时刻出现的地方，遇见引路人。", "跨过第一道门槛", "引路人知道名字，却不肯说真相"),
        ("名单", "旧地方保存着许多无法投递的委托，每条都对应一个还记得的人。", "接受第一份委托", "名单末尾有主角自己的名字"),
        ("旧影", "第一份委托把主角带进失踪者留下的房间，发现被藏起的记录。", "旧物复原一晚", "记录指向七年前的台风夜"),
        ("海雾", "主角在雾里找到第一个收信人，听完另一个版本的往事。", "完成第一次投递", "收信人说当年看见过主角的亲人"),
        ("空白", "主角发现自己也有一封没写过的信，信上只有日期。", "面对自己的缺口", "日期是亲人失踪的那天"),
        ("熄灯", "旧地方遭遇危机，引路人的身份露出破绽。", "守住一夜的灯", "引路人可能就是当年被救下的孩子"),
        ("旧潮", "七年前的真相被潮水推回：失踪不是离开，而是一次交换。", "知道全部", "知道全部之后，反而更难投递"),
        ("重量", "主角决定不把亲人带回，而是把告别送到该到的人手里。", "做出选择", "选择让旧地方开始崩塌"),
        ("末班", "最后一次潮水，所有积压的委托一起出门，主角送走最重要的一封。", "完成告别", "收到一封来自未来的回信"),
        ("关门", "旧地方消失，引路人在防波堤上告别，小城开始重建。", "把门锁上", "门后留下新的邮戳"),
        ("雨停", "小城放晴，主角开了一间新邮局，第一封信写给还没遇见的人。", "重新开始", "信封上的收件人是主角自己"),
    ]
    rows = []
    for i in range(1, chapters + 1):
        b = beats[(i - 1) % len(beats)]
        rows.append({
            "no": i,
            "title": f"{b[0]}",
            "summary": f"{b[1]}",
            "beats": [b[2], b[3]],
        })
    return {
        "title": name,
        "logline": base[:240],
        "style": "潮湿、克制、电影感；第三人称限知；以物件和天气推进情绪。",
        "chapters": rows,
        "target_chars": target_chars,
        "engine": "template",
    }


def build_outline(idea, title="", chapters=12, target_chars=4200):
    """生成全书大纲。返回 {title, logline, style, chapters[], target_chars, engine}。"""
    idea = _clean(idea, 800)
    title = _clean(title, 60)
    chapters = max(CHAPTERS_MIN, min(CHAPTERS_MAX, int(chapters or 12)))
    target_chars = max(CHAPTER_MIN, min(CHAPTER_MAX, int(target_chars or 4200)))
    prompt = f"""你是中文长篇小说的策划编辑。为下面的创作意图搭一本可直接开写的大纲。

创作意图：{idea}
暂定书名：{title or "由你命名"}
章数：{chapters}
每章目标：约{target_chars}个汉字

只输出一个 JSON 对象，不要解释、不要 Markdown 代码围栏。结构：
{{
  "title": "书名，4-8字",
  "logline": "一句话故事核，80字以内",
  "style": "叙述风格与视角，60字以内",
  "chapters": [
    {{"no": 1, "title": "章名，4-8字", "summary": "本章发生什么，80-120字，必须包含具体物件、地点和转折", "beats": ["本章推进的关键动作", "章末留下的钩子"]}}
  ]
}}

硬规则：
- 恰好 {chapters} 章，编号 1..{chapters}；
- 每章 summary 必须能独立成章，并且前后有因果承接；
- 全书有一个明确的主谜题、两次以上认知反转、一个可被物件承载的结尾；
- 主角、引路人、失踪者三方关系必须贯穿，不能中途换人；
- 不要写“本章将……”这种提纲腔，直接写事件。"""
    try:
        text, engine = _chat(prompt, timeout=180)
        m = re.search(r"\{[\s\S]*\}", text or "")
        if not m:
            raise ValueError("大纲不是 JSON")
        data = json.loads(m.group(0))
        rows = data.get("chapters") or []
        if not isinstance(rows, list) or len(rows) < chapters:
            raise ValueError("章节数不足")
        fixed = []
        for i, row in enumerate(rows[:chapters], 1):
            if not isinstance(row, dict):
                raise ValueError("章节不是对象")
            fixed.append({
                "no": i,
                "title": _clean(row.get("title"), 40) or f"第{i}章",
                "summary": _clean(row.get("summary"), 200),
                "beats": [_clean(x, 120) for x in (row.get("beats") or []) if _clean(x, 120)][:3],
            })
        return {
            "title": _clean(data.get("title"), 60) or title or "未命名长篇",
            "logline": _clean(data.get("logline"), 240) or idea[:240],
            "style": _clean(data.get("style"), 200) or "克制、电影感、第三人称限知。",
            "chapters": fixed,
            "target_chars": target_chars,
            "engine": engine,
        }
    except Exception:
        return _outline_template(idea, title, chapters, target_chars)


def _strip_wrappers(text):
    text = str(text or "").strip()
    text = re.sub(r"^```[a-zA-Z]*\s*", "", text)
    text = re.sub(r"\s*```$", "", text).strip()
    text = re.sub(r"^(?:#\s*)?第[0-9一二三四五六七八九十百]+章[^\n]*\n+", "", text)
    text = re.sub(r"^(?:#\s*)?《[^》]+》\s*\n+", "", text)
    return text.strip()


def _ensure_scenes(text, chapter_title):
    """统一成 ## SCxxx 标题，阅读器按场景切 EP。模型常写 ## 一、/## 场景一。"""
    lines = text.splitlines()
    headings = []
    for i, line in enumerate(lines):
        m = re.match(r"^\s*#{2,4}\s*(.*)\s*$", line)
        if m:
            headings.append((i, m.group(1).strip()))
    if headings:
        out = []
        n = 0
        for i, line in enumerate(lines):
            m = re.match(r"^\s*#{2,4}\s*(.*)\s*$", line)
            if m:
                n += 1
                title = re.sub(r"^(?:场景|SCENE|SC)[\s\-_]*\d+[：:、.\s]*", "", m.group(1)).strip()
                title = title or f"{chapter_title} · {n}"
                out.append(f"## SC{n:03d} {title}")
            else:
                out.append(line)
        return "\n".join(out).strip(), n
    # 没标题：按空行切成三段，至少让阅读器有 3 个场景页
    paras = [p.strip() for p in re.split(r"\n{2,}", text) if p.strip()]
    if len(paras) >= 6:
        parts = [paras[:len(paras)//3], paras[len(paras)//3:2*len(paras)//3], paras[2*len(paras)//3:]]
        blocks = []
        for i, part in enumerate(parts, 1):
            blocks.append(f"## SC{i:03d} {chapter_title} · {i}\n\n" + "\n\n".join(part))
        return "\n\n".join(blocks), 3
    return f"## SC001 {chapter_title}\n\n{text}", 1


def write_chapter(series, chapter, prev_chapters=None, target_chars=4200, style=""):
    """写一章小说正文，返回 {markdown, chars, sections, engine}。"""
    target_chars = max(CHAPTER_MIN, min(CHAPTER_MAX, int(target_chars or 4200)))
    title = _clean(series.get("title"), 60) or "未命名长篇"
    logline = _clean(series.get("logline"), 240)
    style = _clean(style or series.get("style"), 200) or "克制、电影感、第三人称限知。"
    no = int(chapter.get("no") or 1)
    chapter_title = _clean(chapter.get("title"), 40) or f"第{no}章"
    summary = _clean(chapter.get("summary"), 240)
    prev = prev_chapters or []
    prev_lines = "\n".join(
        f"第{int(x.get('no') or i+1)}章 {_clean(x.get('title'),40)}：{_clean(x.get('summary'),180)}"
        for i, x in enumerate(prev[-4:])
    ) or "（这是第一章，无前情。）"
    prompt = f"""你是中文长篇小说作者。请写《{title}》第{no}章《{chapter_title}》。

全书故事核：{logline}
叙述风格：{style}
前情提要（最近四章）：
{prev_lines}

本章必须发生：{summary}
硬规则：
- 约{target_chars}个汉字，写成完整的一章，不要只写梗概；
- 用“## SC001 场景名”“## SC002 场景名”“## SC003 场景名”切成 3 个场景，每个场景有独立的地点与动作；
- 第三人称限知，贴着主角的感受写；对白用中文引号，不要剧本格式；
- 承接前情的人物关系、物件、天气和时间，不新增未铺垫的核心设定；
- 章末留一个具体的动作或物件作为钩子，不要总结主题；
- 只输出小说正文，不要章节大标题、不要作者说明、不要表格、不要“本章完”。"""
    try:
        text, engine = _chat(prompt, timeout=300)
        text = _strip_wrappers(text)
        if _cjk_count(text) < int(target_chars * 0.55):
            # 输出被截断时补写后半章；只补一次，避免无限拉长
            more, _ = _chat(
                prompt + f"\n\n你已经写到本章中段。请从下面这段正文之后继续写，补足到约{target_chars}字，"
                         f"不要重复已写内容，不要另起一章，只输出续写正文：\n\n{text[-900:]}",
                timeout=300,
            )
            more = _strip_wrappers(more)
            if more and not text.endswith(more[:40]):
                text = text.rstrip() + "\n\n" + more.lstrip()
        text, sections = _ensure_scenes(text, chapter_title)
        chars = _cjk_count(text)
        if chars < 500:
            raise ValueError("章节正文过短")
        return {"markdown": text, "chars": chars, "sections": sections, "engine": engine}
    except Exception:
        # 模板回退：保证页面与数据链路可验收，明确标记 template
        place = "海边小城"
        title = chapter.get("title") or "这一章"
        opening = [
            f"雨落在{place}的屋檐上，像有人在很远的地方翻动一沓旧信。",
            "她把手套摘下来，指尖被潮气泡得发白。街灯一盏一盏亮起来，海的方向传来退潮的声音。",
            "今天要送的信只有一封，信封上没有邮票，收信人的名字却被雨水洇得格外清楚。",
            "她沿着长街走了很久，水从鞋底挤上来，又顺着脚踝往下淌。铺子大多关着门，卷帘门后的收音机在播明天的天气。",
            "她在拐角停下来，确认自己没有走错。那扇门比她记忆里矮，门缝里透出的灯光却还是暖的。",
            "她把信抽出来，纸页带着一点咸味。上面的字迹很轻，像写信的人怕惊动谁。",
        ]
        middle = [
            f"{title}真正开始的时候，雨小了一阵。",
            f"{summary}",
            "对方没有立刻接话，只把桌上的灯往她这边推了推。灯芯爆了一下，影子在墙上晃。",
            "她注意到屋里有一只旧邮包，背带磨得发亮，和姐姐当年用过的那只一模一样。",
            "她问了一句，对方却把目光移开，说这里的人只负责把信送到，不负责解释来处。",
            "窗外有船鸣，低低地穿过雾。她把信放在桌上，手指却没有松开。",
        ]
        ending = [
            "她最后没有把信交出去。",
            "回程的潮水正在涨，礁石一块一块被淹没。她跑起来，邮包在身侧一下一下撞着胯骨。",
            "跑到防波堤尽头时，她停下来，回头看了一眼。那扇门已经不见了，只剩一截湿漉漉的木桩。",
            "她把那封信重新放回最里层，和另一封没有署名的信并排放着。",
            "雨又落下来。她站在雨里，第一次觉得这座小城的每一条街都通向同一片海。",
            "明天她还会来。她要知道，这封信到底是谁写给谁的。",
        ]
        md = (
            f"## SC001 {chapter_title}\n\n" + "\n\n".join(opening) +
            f"\n\n## SC002 雨里的地址\n\n" + "\n\n".join(middle) +
            f"\n\n## SC003 退潮之前\n\n" + "\n\n".join(ending)
        )
        return {"markdown": md, "chars": _cjk_count(md), "sections": 3, "engine": "template"}
