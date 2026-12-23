"""The gate before posting. FAIL means do not post; WARN means look at it."""
from __future__ import annotations

import json
import re

from . import ff
from .text import TASHKEEL


def _strings(v):
    if isinstance(v, str):
        yield v
    elif isinstance(v, dict):
        for x in v.values():
            yield from _strings(x)
    elif isinstance(v, list):
        for x in v:
            yield from _strings(x)


def check(b: dict, brand: dict, times: list, frozen: list) -> bool:
    rows = []

    def add(level, name, note=""):
        rows.append((level, name, note))

    def rule(ok, name, note="", level="FAIL"):
        add("PASS" if ok else level, name, note)

    f = b["out"] / "final.mp4"
    if not f.exists():
        raise SystemExit("No final.mp4 yet. Run: python make.py render <project>")
    i = ff.probe(f)
    rule((i["width"], i["height"]) == (1080, 1920), "Vertical 1080x1920", f"{i['width']}x{i['height']}", "WARN")
    rule(abs(i["duration"] - times[-1][1]) < 0.3, "Length matches the timeline", f"{i['duration']:.1f}s")
    rule(12 <= i["duration"] <= 35, "Short enough to finish (15-25s is the target)", f"{i['duration']:.1f}s", "WARN")
    log = ff.run(["-i", str(f), "-vf", "blackdetect=d=0.1:pix_th=0.05", "-af", "ebur128=peak=true", "-f", "null", "-"])
    rule("black_start" not in log, "No black frames")
    tail = log[log.rfind("Summary:"):]
    lufs, peak = re.search(r"I:\s+(-?[\d.]+|-?inf) LUFS", tail), re.search(r"Peak:\s+(-?[\d.]+|-?inf) dBFS", tail)
    lufs, peak = float(lufs[1]) if lufs else -99.0, float(peak[1]) if peak else 0.0
    voiced = any(s.get("say") for s in b["scenes"])
    rule(abs(lufs + 14) <= 1.5, "Loudness near -14 LUFS", f"{lufs:.1f}", "FAIL" if voiced else "WARN")
    rule(peak <= -0.5, "No clipping", f"peak {peak:.1f} dB")

    s0 = b["scenes"][0]
    rule(s0["type"].startswith("hook"), "Opens on a hook scene", s0["type"], "WARN")
    head = s0.get("headline") or s0.get("text") or ""
    limit = brand.get("max_hook_words", 8)
    rule(0 < len(head.split()) <= limit, f"Hook is {limit} words or fewer", f"{len(head.split())} words", "WARN")
    rule(head.strip(" .!?؟") != s0.get("say", "").strip(" .!?؟"), "Voice does not just read the headline", "", "WARN")
    texts = {k: v for k, v in b.items() if k not in ("project", "out", "voice", "pronounce")}
    shown = [t for t in _strings(texts)]
    on_screen = [t for s in b["scenes"] for t in _strings({k: v for k, v in s.items() if k != "say"})]
    rule(not any(TASHKEEL.search(t) for t in on_screen), "No Arabic diacritics on screen")
    for r in brand.get("banned", []):
        hit = [t for t in shown if re.search(r["pattern"], t, re.I)]
        if hit:
            add("FAIL", f"Banned wording: {r['pattern']}", r["why"])
    for n, at, dur in frozen:
        add("WARN", f"Scene {n + 1}: the clip ends early and freezes", f"clip {at:.1f}s, scene {dur:.1f}s. Lower \"speed\" or record longer")
    for n, (s, (a, z)) in enumerate(zip(b["scenes"], times), 1):
        if z - a > 7 and s["type"] not in ("clip", "list"):
            add("WARN", f"Scene {n} holds for {z - a:.1f}s", "split it: change the picture every 2-4s")
    if any(s.get("prompt") for s in b["scenes"]):
        add("NOTE", "This video has AI images", "turn on the AI-generated label when you post")
    for level, name, note in rows:
        print(f"  {level}  {name}" + (f"  ({note})" if note else ""))
    (b["out"] / "qa.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    bad = sum(r[0] == "FAIL" for r in rows)
    warn = sum(r[0] == "WARN" for r in rows)
    print(f"  {'NOT READY' if bad else 'READY TO REVIEW'}: {bad} fail, {warn} warn")
    return not bad
