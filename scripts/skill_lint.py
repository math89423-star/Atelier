#!/usr/bin/env python3
"""Read-only structural lint for Atelier skills.

Usage:
  python3 scripts/skill_lint.py
  python3 scripts/skill_lint.py --strict
  python3 scripts/skill_lint.py --json

The lint checks the standards in skills/README.md. It never rewrites files.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "skills"
REQUIRED_SECTIONS = [
    "激活条件",
    "硬规则（IF → THEN）",
    "执行流程",
    "输出格式",
    "自检",
    "反模式",
]
STATUS_RE = re.compile(r"(?m)^\s*>?\s*(状态|版本)\s*[:：]|^(最后更新|更新日期)")
PLACEHOLDER_RE = re.compile(r"待补|占位")
REF_LINK_RE = re.compile(r"references/[^\s`\"'\)]+\.md")


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---\n", 4)
    if end == -1:
        return {}, text
    block = text[4:end]
    fields: dict[str, str] = {}
    for line in block.splitlines():
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*):\s*(.*)$", line)
        if m:
            fields[m.group(1)] = m.group(2).strip()
    return fields, text[end + 5 :]


def section_positions(body: str) -> dict[str, int]:
    positions: dict[str, int] = {}
    for line_no, line in enumerate(body.splitlines(), 1):
        if line.startswith("## "):
            title = line[3:].strip()
            if title not in positions:
                positions[title] = line_no
    return positions


def section_line(positions: dict[str, int], required: str) -> int | None:
    for title, line_no in positions.items():
        if title == required or title.startswith(required):
            return line_no
    return None


def read_lines(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8", errors="replace").splitlines()


def check_skill(path: Path) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    fm, body = parse_frontmatter(text)
    skill_dir = path.parent
    rel = path.relative_to(ROOT.parent).as_posix()

    # Frontmatter and naming.
    if set(fm) != {"name", "description"}:
        issues.append(("ERROR", f"{rel}: frontmatter fields must be exactly name/description, got {sorted(fm)}"))
    name = fm.get("name", "")
    if name != skill_dir.name:
        issues.append(("ERROR", f"{rel}: name={name!r} != directory={skill_dir.name!r}"))
    h1 = next((line[2:].strip() for line in body.splitlines() if line.startswith("# ")), "")
    normalized = re.sub(r"[^a-z0-9]", "", (name + h1).lower())
    if name and re.sub(r"[^a-z0-9]", "", name.lower()) not in normalized:
        issues.append(("WARN", f"{rel}: H1 does not contain the skill name"))
    desc = fm.get("description", "")
    if "当" not in desc or "使用" not in desc:
        issues.append(("ERROR", f"{rel}: description must state when to use (需要“当…使用”)"))

    # Required sections and order.
    positions = section_positions(body)
    missing = [s for s in REQUIRED_SECTIONS if section_line(positions, s) is None]
    if missing:
        issues.append(("ERROR", f"{rel}: missing sections: {', '.join(missing)}"))
    else:
        order = [section_line(positions, s) for s in REQUIRED_SECTIONS]
        if order != sorted(order):
            issues.append(("ERROR", f"{rel}: required sections are out of order"))

    # Version/status and placeholder discipline.
    for line_no, line in enumerate(lines, 1):
        if STATUS_RE.search(line):
            issues.append(("ERROR", f"{rel}:{line_no}: status/version line is not allowed"))
    if path.name != "TODO.md":
        for line_no, line in enumerate(body.splitlines(), 1):
            if PLACEHOLDER_RE.search(line):
                issues.append(("WARN", f"{rel}:{line_no}: placeholder marker in SKILL.md"))

    # Code fence balance.
    fence_count = sum(1 for line in lines if line.startswith("```"))
    if fence_count % 2:
        issues.append(("ERROR", f"{rel}: unbalanced code fences ({fence_count})"))

    # Line budget.
    if len(lines) > 500:
        issues.append(("ERROR", f"{rel}: {len(lines)} lines > 500 hard limit"))
    elif len(lines) > 300:
        issues.append(("WARN", f"{rel}: {len(lines)} lines > 300 target; split or justify"))

    # Reference existence and read triggers.
    refs_dir = skill_dir / "references"
    if refs_dir.is_dir():
        ref_files = [p for p in refs_dir.rglob("*.md") if p.is_file()]
        for ref in ref_files:
            ref_rel = ref.relative_to(skill_dir).as_posix()
            ref_lines = read_lines(ref)
            if len(ref_lines) > 500:
                issues.append(("ERROR", f"{ref_rel}: {len(ref_lines)} lines > 500 hard limit"))
            if ref_rel not in text and ref.name not in text:
                issues.append(("WARN", f"{rel}: reference not linked from SKILL.md: {ref_rel}"))
            for line_no, line in enumerate(ref_lines, 1):
                if STATUS_RE.search(line):
                    issues.append(("ERROR", f"{ref_rel}:{line_no}: status/version line is not allowed"))

    for linked in REF_LINK_RE.findall(text):
        if "<" in linked or ">" in linked:
            continue
        if not (skill_dir / linked).exists() and not list(ROOT.rglob(Path(linked).name)):
            issues.append(("WARN", f"{rel}: linked reference does not exist: {linked}"))

    return issues


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--strict", action="store_true", help="exit 1 if any ERROR")
    parser.add_argument("--json", action="store_true", help="emit JSON")
    args = parser.parse_args()

    skills = sorted(ROOT.glob("*/*/SKILL.md"))
    if not skills:
        print(f"No SKILL.md found under {ROOT}", file=sys.stderr)
        return 2

    all_issues: list[tuple[str, str]] = []
    for skill in skills:
        all_issues.extend(check_skill(skill))

    errors = [i for i in all_issues if i[0] == "ERROR"]
    warnings = [i for i in all_issues if i[0] == "WARN"]

    if args.json:
        print(json.dumps({
            "skills": len(skills),
            "errors": len(errors),
            "warnings": len(warnings),
            "issues": [{"level": level, "message": msg} for level, msg in all_issues],
        }, ensure_ascii=False, indent=2))
    else:
        for level, message in all_issues:
            print(f"[{level}] {message}")
        print(f"\nSummary: skills={len(skills)} errors={len(errors)} warnings={len(warnings)}")

    if args.strict and errors:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
