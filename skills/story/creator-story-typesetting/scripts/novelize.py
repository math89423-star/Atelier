#!/usr/bin/env python3
"""中文小说阅读稿的确定性排版清洗。

只在显示稿上工作，不修改源剧本。默认从 stdin 读取，向 stdout 输出。

用法：
  python scripts/novelize.py --in draft.md --out draft.novel.md
  python scripts/novelize.py --in draft.md --mode clean
  python scripts/novelize.py --check draft.md
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

CJK_CLASS = r"\u3400-\u4dbf\u4e00-\u9fff"
CJK = rf"[{CJK_CLASS}“”‘’（）【】《》…—]"
CJK_BODY = rf"[{CJK_CLASS}]"

META_ACTION_RE = re.compile(r"(私设|服饰|服装|造型|妆造|设定|镜头|画面|分镜|特效|音效|BGM|配乐|字幕|备注|待定|占位)", re.I)
META_SPEAKER_RE = re.compile(r"^(时间|地点|场景|画面|镜头|字幕|备注|说明|标题|片名|音效|音乐|BGM|SFX|转场|连续性)$", re.I)
NARRATOR_RE = re.compile(r"^(旁白|画外音|内心独白)$")
SPEECH_VERB_RE = re.compile(r"[说问道喊答笑骂]$")
TERMINAL_RE = re.compile(r"[。！？…]$")
DIALOGUE_RE = re.compile(r"^([^：:（）\n]{1,30})(?:（([^）\n]*)）)?[：:]\s*(.+)$")
CUE_RE = re.compile(r"^\s*\[(SFX|音效|BGM|音乐|配乐|连续性|转场|画面|镜头|字幕|旁白)\]\s*(.*?)\s*$", re.I)
SCENE_BREAK_RE = re.compile(r"^(淡出|淡入|切|黑场|转场|画面切换|淡出画面|淡入画面)[。.]?$", re.I)
LIST_RE = re.compile(r"^((?:[-*+]|\d+[.、])\s+)(.+)$")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+)$")
CODE_FENCE_RE = re.compile(r"^\s*(```|~~~)")


def normalize_spaces_before_punctuation(text: str) -> str:
    text = re.sub(rf"({CJK})\s+([，。！？；：、])", r"\1\2", text)
    text = re.sub(rf"([，。！？；：、])\s+({CJK})", r"\1\2", text)
    text = re.sub(r"[ \t]*·[ \t]*", "·", text)
    return text


def normalize_punctuation(raw: str) -> str:
    text = str(raw or "")
    text = re.sub(r"[\u200b\u200c\u200d\ufeff]", "", text)
    text = text.replace("\u00a0", " ")

    # 英文直引号只在中文语境里转成中文引号。
    text = re.sub(rf'"([^"\n]*{CJK_BODY}[^"\n]*)"', r"“\1”", text)
    text = re.sub(rf"'([^'\n]*{CJK_BODY}[^'\n]*)'", r"‘\1’", text)

    text = re.sub(r"\.{3,}", "……", text)
    text = text.replace("。。。", "……")
    text = re.sub(r"…+", "……", text)
    text = re.sub(r"--+", "——", text)
    text = re.sub(r"—+", "——", text)

    text = re.sub(rf"({CJK})\s*,\s*", r"\1，", text)
    text = re.sub(rf"({CJK})\s*\.\s*", r"\1。", text)
    text = re.sub(rf"({CJK})\s*\?\s*", r"\1？", text)
    text = re.sub(rf"({CJK})\s*!\s*", r"\1！", text)
    text = re.sub(rf"({CJK})\s*;\s*", r"\1；", text)
    text = re.sub(rf"({CJK})\s*:\s*", r"\1：", text)
    text = re.sub(rf"\(([^()\n]*{CJK_BODY}[^()\n]*)\)", r"（\1）", text)
    return normalize_spaces_before_punctuation(text)


def finish_prose(raw: str) -> str:
    text = normalize_punctuation(raw).strip()
    if not text or TERMINAL_RE.search(text) or re.search(r"[”’]$", text):
        return text
    return text + "。"


def quote_dialogue(raw: str) -> str:
    body = normalize_punctuation(raw).strip()
    opening = body.count("“")
    if body.startswith("“") and body.endswith("”") and opening == 1:
        body = body[1:-1].strip()
    else:
        body = re.sub(r"“([^“”\n]+)”", r"‘\1’", body)
    if not body:
        return ""
    if not TERMINAL_RE.search(body) and not re.search(r"[”’]$", body):
        body += "。"
    return f"“{body}”"


def is_likely_speaker(speaker: str, has_action: bool) -> bool:
    if not speaker or META_SPEAKER_RE.search(speaker) or NARRATOR_RE.search(speaker):
        return False
    if re.search(r"[，。！？；：、]", speaker):
        return False
    if has_action:
        return True
    if SPEECH_VERB_RE.search(speaker):
        return True
    if re.fullmatch(r"(他|她|我|你|它|众人)", speaker):
        return True
    if re.search(r"[少男女人者师医警兵孩子先生小姐太太王爷公子姑娘]$", speaker):
        return True
    return len(speaker) <= 4


def format_dialogue_line(line: str) -> str | None:
    match = DIALOGUE_RE.match(line)
    if not match:
        return None

    speaker = normalize_punctuation(match.group(1)).strip()
    raw_action = (match.group(2) or "").strip()
    raw_line = (match.group(3) or "").strip()
    if not raw_line:
        return None

    if NARRATOR_RE.search(speaker):
        return finish_prose(raw_line)
    if not is_likely_speaker(speaker, bool(raw_action)):
        return None

    quote = quote_dialogue(raw_line)
    if not quote:
        return None

    action = normalize_punctuation(raw_action).strip() if raw_action and not META_ACTION_RE.search(raw_action) else ""
    speech_verb = bool(SPEECH_VERB_RE.search(speaker))

    if action:
        if len(action) <= 10 and not re.search(r"[，。！？；：、]", action):
            return f"{speaker}{action}{'' if speech_verb else '说'}：{quote}"
        end = "" if re.search(r"[，。！？；：]$", action) else "。"
        return f"{speaker}{action}{end}{quote}"

    return f"{speaker}{'' if speech_verb else '说'}：{quote}"


def format_cue_line(name: str, raw_text: str) -> str:
    text = raw_text.strip()
    if not text:
        return ""
    if re.search(r"转场", name, re.I) and SCENE_BREAK_RE.match(text):
        return "---"
    return finish_prose(text)


def normalize_only_line(line: str) -> str:
    """只清洗标点，不转换剧本结构。"""
    trimmed = line.strip()
    if not trimmed:
        return line
    if CODE_FENCE_RE.match(trimmed) or trimmed.startswith("![") or "](" in trimmed:
        return line
    if trimmed.startswith("|") or re.match(r"^<(?!br\b)", trimmed, re.I):
        return line

    heading = HEADING_RE.match(trimmed)
    if heading:
        return f"{heading.group(1)} {normalize_punctuation(heading.group(2))}"

    if trimmed == "---" or re.fullmatch(r"(\*{3,}|-{3,}|_{3,})", trimmed):
        return trimmed

    if trimmed.startswith(">"):
        return "> " + normalize_punctuation(re.sub(r"^\s*>\s?", "", trimmed))

    listed = LIST_RE.match(trimmed)
    if listed:
        return f"{listed.group(1)}{normalize_punctuation(listed.group(2))}"

    return normalize_punctuation(line)


def novelize_line(line: str) -> str:
    trimmed = line.strip()
    if not trimmed:
        return line
    if CODE_FENCE_RE.match(trimmed) or trimmed.startswith("![") or "](" in trimmed:
        return line
    if trimmed.startswith("|") or re.match(r"^<(?!br\b)", trimmed, re.I):
        return line

    cue = CUE_RE.match(trimmed)
    if cue:
        return format_cue_line(cue.group(1), cue.group(2))

    heading = HEADING_RE.match(trimmed)
    if heading:
        return f"{heading.group(1)} {normalize_punctuation(heading.group(2))}"

    if trimmed == "---" or re.fullmatch(r"(\*{3,}|-{3,}|_{3,})", trimmed):
        return trimmed

    if trimmed.startswith(">"):
        return "> " + normalize_punctuation(re.sub(r"^\s*>\s?", "", trimmed))

    listed = LIST_RE.match(trimmed)
    if listed:
        return f"{listed.group(1)}{normalize_punctuation(listed.group(2))}"

    dialogue = format_dialogue_line(trimmed)
    if dialogue:
        return dialogue

    return normalize_punctuation(line)


def transform_text(source: str, mode: str = "novel") -> str:
    lines = source.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    in_code = False
    output: list[str] = []
    for line in lines:
        if CODE_FENCE_RE.match(line):
            in_code = not in_code
            output.append(line)
            continue
        if in_code:
            output.append(line)
            continue
        output.append(normalize_only_line(line) if mode == "clean" else novelize_line(line))
    return "\n".join(output)


def audit(source: str) -> list[str]:
    issues: list[str] = []
    for number, line in enumerate(source.replace("\r\n", "\n").split("\n"), 1):
        if not line.strip():
            continue
        if line.strip() == "---":
            continue
        if re.search(r"\[(SFX|连续性|转场|画面|镜头|字幕)\]", line, re.I):
            issues.append(f"{number}: 生产标记留在正文 -> {line[:80]}")
        if re.search(r'"[^"\n]*"', line):
            issues.append(f"{number}: 英文直引号 -> {line[:80]}")
        if re.search(rf"({CJK})\s*[,\.\?\!;:]", line):
            issues.append(f"{number}: 汉字后接半角标点 -> {line[:80]}")
        if re.search(r"\.{3,}|--+", line):
            issues.append(f"{number}: 省略号/破折号写法不规范 -> {line[:80]}")
        match = DIALOGUE_RE.match(line.strip())
        if match:
            speaker = normalize_punctuation(match.group(1)).strip()
            if is_likely_speaker(speaker, bool(match.group(2))) and not match.group(3).strip().startswith("“"):
                issues.append(f"{number}: 角色提示语未转成小说对白 -> {line[:80]}")
    return issues


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="中文小说正文排版清洗")
    parser.add_argument("path", nargs="?", help="输入文件；也可用 --in")
    parser.add_argument("--in", dest="input", help="输入文件；省略时从 stdin 读取")
    parser.add_argument("--out", dest="output", help="输出文件；省略时写到 stdout")
    parser.add_argument("--mode", choices=("novel", "clean"), default="novel", help="novel=对白/剧本标记也转换；clean=只清洗标点")
    parser.add_argument("--check", action="store_true", help="只报告排版问题，不输出清洗结果")
    args = parser.parse_args(argv)

    input_path = args.input or args.path
    source = Path(input_path).read_text(encoding="utf-8") if input_path else sys.stdin.read()
    if args.check:
        issues = audit(source)
        if not issues:
            print("OK: 未发现排版问题")
            return 0
        print("\n".join(issues))
        return 1

    result = transform_text(source, args.mode)
    if args.output:
        Path(args.output).write_text(result, encoding="utf-8")
    else:
        sys.stdout.write(result)
        if result and not result.endswith("\n"):
            sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
