"""Load brief.json and stop early, with a clear message, when something is wrong."""
from __future__ import annotations

import json
from pathlib import Path

from .text import TASHKEEL, is_rtl

ROOT = Path(__file__).resolve().parent.parent
NEEDS = {
    "hook_split": ["headline", "bad", "good"],
    "hook_message": ["headline", "sender", "message"],
    "hook_strike": ["headline", "line"],
    "hook_image": ["headline"],
    "clip": ["src"],
    "image": [],
    "before_after": ["before", "after"],
    "list": ["items"],
    "text": ["text"],
    "cta": ["text"],
}


def brand() -> dict:
    return json.loads((ROOT / "config" / "brand.json").read_text(encoding="utf-8"))


def load(project: Path) -> dict:
    f = project / "brief.json"
    if not f.exists():
        raise SystemExit(f"No brief.json in {project}. Create one with: python make.py new my-video")
    try:
        b = json.loads(f.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as e:
        raise SystemExit(f"brief.json is not valid JSON: line {e.lineno}, {e.msg}")
    problems, silent = [], False
    scenes = b.get("scenes") or []
    if not scenes:
        problems.append('"scenes" is empty')
    for n, s in enumerate(scenes, 1):
        kind = s.get("type")
        if kind not in NEEDS:
            problems.append(f"scene {n}: unknown type {kind!r}. Use one of: {', '.join(NEEDS)}")
            continue
        problems += [f"scene {n} ({kind}): missing {k!r}" for k in NEEDS[kind] if not s.get(k)]
        if kind in ("image", "hook_image") and not (s.get("src") or s.get("prompt")):
            problems.append(f'scene {n} ({kind}): needs "prompt" (AI makes the picture) or "src" (your own picture)')
        if kind in ("clip", "image", "hook_image") and s.get("src") and not (project / s["src"]).exists():
            problems.append(f"scene {n} ({kind}): file not found: {s['src']}")
        if s.get("say"):
            if silent:
                problems.append(f"scene {n}: speaks after a silent scene. Silent scenes can only come last")
        else:
            silent = True
            if not s.get("seconds"):
                problems.append(f'scene {n} ({kind}): needs "say" (spoken) or "seconds" (silent)')
    if problems:
        raise SystemExit("Fix brief.json:\n  - " + "\n  - ".join(problems))
    spoken = " ".join(s.get("say", "") for s in scenes)
    b.setdefault("lang", "ar" if is_rtl(spoken) else "en")
    b["project"] = project
    b["out"] = project / "out"
    b["out"].mkdir(exist_ok=True)
    return b


def spoken_words(b: dict) -> list[tuple[str, int]]:
    """Every spoken word as shown on screen, with its scene number."""
    return [(w, n) for n, s in enumerate(b["scenes"]) for w in TASHKEEL.sub("", s.get("say", "")).split()]
