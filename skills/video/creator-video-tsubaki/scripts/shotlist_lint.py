#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validate a Tsubaki Video shot list and export a Markdown table.

Usage:
    python3 shotlist_lint.py shots.json
    python3 shotlist_lint.py shots.json --md shotlist.md

Exit code 0 = no errors, 1 = errors found, 2 = bad input.
"""

import argparse
import json
import re
import sys
from pathlib import Path

DURATIONS = {5, 10, 15}
MODELS = {"tsubaki-video", "tsubaki-video-flash"}
MODES = {"t2v", "i2v", "panel"}
ASPECTS = {"16:9", "9:16", "1:1", "4:3", "3:4"}
SHOT_SIZES = {"ELS", "LS", "FS", "MS", "MCU", "CU", "ECU"}
TRANSITIONS = {"cut", "match", "fade", "wipe", "none"}
AUDIO = {"none", "se", "voice"}

# One distinct move per shot. Each value is a regex.
CAMERA_MOVES = {
    "push": r"\b(push(es|ing)?[ -]in|dolly(ing)?[ -]in)\b",
    "pull": r"\b(pull(s|ing)?[ -](back|out)|dolly(ing)?[ -]out)\b",
    "pan": r"\b(pan(s|ning)?( left| right)?)\b",
    "tilt": r"\b(tilt(s|ing)?( up| down)?)\b",
    "track": r"\b(track(s|ing)?|follow(s|ing)?)\b",
    "orbit": r"\b(orbit(s|ing)?|arc shot)\b",
    "crane": r"\b(crane(s|ing)?|jib)\b",
    "handheld": r"\b(hand[- ]?held)\b",
    "zoom": r"\bzoom(s|ing)?\b",
    "rack_focus": r"\b(rack focus|focus pull)\b",
}


def load(path):
    try:
        with Path(path).open("r", encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        print(f"ERROR: file not found: {path}")
        raise SystemExit(2)
    except json.JSONDecodeError as exc:
        print(f"ERROR: invalid JSON: {exc}")
        raise SystemExit(2)


def count_moves(camera):
    text = (camera or "").lower()
    return [name for name, pattern in CAMERA_MOVES.items() if re.search(pattern, text)]


def count_beats(action):
    text = action or ""
    for sep in ("→", "->", "；", ";"):
        text = text.replace(sep, "|")
    beats = [b.strip() for b in text.split("|") if b.strip()]
    return max(1, len(beats))


def validate(data):
    errors, warnings = [], []

    def err(msg):
        errors.append(msg)

    def warn(msg):
        warnings.append(msg)

    if not isinstance(data, dict):
        err("root must be a JSON object")
        return errors, warnings

    model = str(data.get("model", "tsubaki-video")).lower()
    if model not in MODELS:
        err(f"model must be one of {sorted(MODELS)}, got {model!r}")

    mode = str(data.get("mode", "i2v")).lower()
    if mode not in MODES:
        err(f"mode must be one of {sorted(MODES)}, got {mode!r}")

    aspect = str(data.get("aspect", "16:9"))
    if aspect not in ASPECTS:
        err(f"aspect must be one of {sorted(ASPECTS)}, got {aspect!r}")

    fps = data.get("fps", 24)
    if not isinstance(fps, int) or fps not in (24, 30):
        warn(f"fps should be 24 or 30, got {fps!r}")

    audio = str(data.get("audio", "none")).lower()
    if audio not in AUDIO:
        warn(f"audio should be one of {sorted(AUDIO)}, got {audio!r}")

    shots = data.get("shots")
    if not isinstance(shots, list) or not shots:
        err("shots must be a non-empty list")
        return errors, warnings

    seen = set()
    total = 0
    for idx, shot in enumerate(shots, 1):
        where = f"shot #{idx}"
        if not isinstance(shot, dict):
            err(f"{where}: must be an object")
            continue

        no = shot.get("no", idx)
        if not isinstance(no, int) or no < 1:
            err(f"{where}: no must be a positive integer")
        elif no in seen:
            err(f"{where}: duplicate no {no}")
        else:
            seen.add(no)
            where = f"shot {no}"

        duration = shot.get("duration")
        if duration not in DURATIONS:
            err(f"{where}: duration must be 5, 10 or 15, got {duration!r}")
        else:
            total += duration

        size = str(shot.get("shot", "")).upper()
        if size not in SHOT_SIZES:
            err(f"{where}: shot must be one of {sorted(SHOT_SIZES)}, got {size!r}")

        action = str(shot.get("action", "")).strip()
        if not action:
            err(f"{where}: action is required")
        else:
            if any(w in action for w in ("然后", "接着", "最后", "then ")):
                warn(f"{where}: action reads like multiple beats; split the shot or use '→'")
            beats = count_beats(action)
            limit = {5: 2, 10: 3, 15: 4}.get(duration, 3)
            if beats > limit:
                warn(f"{where}: {beats} action beats for {duration}s (soft limit {limit})")

        camera = str(shot.get("camera", "")).strip()
        moves = count_moves(camera)
        if len(moves) > 1:
            err(f"{where}: {len(moves)} camera moves ({', '.join(moves)}); keep one per shot")
        if "static" in camera.lower() and moves:
            err(f"{where}: static camera conflicts with move(s) {', '.join(moves)}")

        if mode in {"i2v", "panel"} and not str(shot.get("start_frame", "")).strip():
            err(f"{where}: start_frame is required for mode={mode}")

        transition = str(shot.get("transition", "cut")).lower()
        if transition not in TRANSITIONS:
            err(f"{where}: transition must be one of {sorted(TRANSITIONS)}")

        handoff = str(shot.get("handoff", "")).strip()
        if not handoff:
            err(f"{where}: handoff is required (expected video-prompting/pixai)")
        elif "video-prompting" not in handoff:
            warn(f"{where}: handoff should point to video-prompting/pixai, got {handoff!r}")

        refs = shot.get("refs")
        if refs is not None and not isinstance(refs, list):
            warn(f"{where}: refs should be a list")

        for key in ("audio", "end_frame"):
            if key in shot and not isinstance(shot[key], str):
                warn(f"{where}: {key} should be a string")

    if total and total % 5 != 0:
        warn(f"total duration {total}s is not a multiple of 5")

    if mode in {"i2v", "panel"} and not data.get("character_tokens"):
        warn("character_tokens is empty; multi-shot identity consistency will drift")

    return errors, warnings


def render_md(data):
    lines = []
    title = data.get("title") or "Tsubaki Video Shot List"
    lines.append(f"# {title}")
    lines.append("")
    lines.append(
        f"- model: `{data.get('model', 'tsubaki-video')}`  "
        f"- mode: `{data.get('mode', 'i2v')}`  "
        f"- aspect: `{data.get('aspect', '16:9')}`  "
        f"- fps: `{data.get('fps', 24)}`  "
        f"- audio: `{data.get('audio', 'none')}`"
    )
    tokens = data.get("character_tokens") or {}
    if tokens:
        lines.append("- character tokens: " + "; ".join(f"`{k}` = {v}" for k, v in tokens.items()))
    lines.append("")
    lines.append("| # | Dur | Shot | Start frame | Action | Camera | End frame | Audio | Transition | Handoff |")
    lines.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")

    def cell(value):
        return str(value or "").replace("|", "\\|").replace("\n", " ")

    total = 0
    for shot in data.get("shots", []):
        total += shot.get("duration", 0)
        lines.append(
            "| {no} | {dur}s | {shot} | {start} | {action} | {camera} | {end} | {audio} | {trans} | {handoff} |".format(
                no=cell(shot.get("no")),
                dur=cell(shot.get("duration")),
                shot=cell(shot.get("shot")),
                start=cell(shot.get("start_frame")),
                action=cell(shot.get("action")),
                camera=cell(shot.get("camera")),
                end=cell(shot.get("end_frame")),
                audio=cell(shot.get("audio")),
                trans=cell(shot.get("transition", "cut")),
                handoff=cell(shot.get("handoff")),
            )
        )
    lines.append("")
    lines.append(f"**Total: {total}s**")
    lines.append("")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Validate a Tsubaki Video shot list.")
    parser.add_argument("shotlist", help="path to shots.json")
    parser.add_argument("--md", metavar="OUT", help="write a Markdown shot list")
    args = parser.parse_args()

    data = load(args.shotlist)
    errors, warnings = validate(data)

    for w in warnings:
        print(f"WARN  {w}")
    for e in errors:
        print(f"ERROR {e}")

    if args.md and not errors:
        Path(args.md).write_text(render_md(data), encoding="utf-8")
        print(f"Wrote {args.md}")

    if errors:
        print(f"\n{len(errors)} error(s), {len(warnings)} warning(s)")
        return 1
    print(f"\nOK: {len(data.get('shots', []))} shot(s), {len(warnings)} warning(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
