#!/usr/bin/env python3
"""Make a faceless vertical video from one brief.json.

  python make.py doctor                 check that this computer is ready
  python make.py new my-video           create projects/my-video from the template
  python make.py sheet projects/my-video     one picture of every scene (seconds)
  python make.py draft projects/my-video     small, fast preview video
  python make.py render projects/my-video    final 1080x1920 video, then the checks
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def doctor() -> int:
    ok = sys.version_info >= (3, 9)
    print(f"  Python {sys.version.split()[0]}: {'ok' if ok else 'needs 3.9 or newer'}")
    for mod in ("edge_tts", "PIL", "arabic_reshaper", "bidi", "imageio_ffmpeg"):
        try:
            __import__(mod)
            print(f"  {mod}: ok")
        except ImportError:
            ok = False
            print(f"  {mod}: missing. Run: pip install -r requirements.txt")
    if ok:
        from kit import ff

        ff.run(["-version"])
        print("  FFmpeg: ok")
    print("  Ready" if ok else "  Not ready")
    return 0 if ok else 1


def new(name: str) -> int:
    slug = re.sub(r"[^\w\-]+", "-", name).strip("-").lower()
    dst = ROOT / "projects" / slug
    if not slug or dst.exists():
        raise SystemExit(f"Pick another name: {dst} already exists" if slug else "Give the video a name")
    (dst / "media").mkdir(parents=True)
    brief = json.loads((ROOT / "templates" / "brief.json").read_text(encoding="utf-8"))
    brief["slug"] = slug
    (dst / "brief.json").write_text(json.dumps(brief, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"  Created projects/{slug}\n  1. Edit projects/{slug}/brief.json\n  2. Put recordings or images in projects/{slug}/media\n  3. python make.py sheet projects/{slug}")
    return 0


def main() -> int:
    for s in (sys.stdout, sys.stderr):  # Arabic text must not crash a Windows terminal
        s.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["doctor", "new", "sheet", "draft", "render"])
    ap.add_argument("project", nargs="?", default="")
    a = ap.parse_args()
    if a.command == "doctor":
        return doctor()
    if not a.project:
        ap.error(f"{a.command} needs a name or a folder")
    if a.command == "new":
        return new(a.project)

    from kit import brief as B, images, qa, sound, voice
    from kit.render import Renderer

    began = time.time()
    b, brand = B.load(Path(a.project).resolve()), B.brand()
    images.make(b, final=a.command == "render")
    meta = voice.make(b)
    times = voice.timeline(b, meta)
    draft = a.command == "draft"
    r = Renderer(b, brand, meta, times, width=540 if a.command != "render" else 1080, fps=15 if draft else 30)
    out = b["out"]
    if a.command == "sheet":
        r.sheet(out / "sheet.png")
        print(f"  Open {out / 'sheet.png'}")
        return 0
    audio = sound.mix(b, r.events(), r.duration)
    dst = out / ("draft.mp4" if draft else "final.mp4")
    r.video(audio, dst, draft)
    frozen = r.frozen
    ok = True
    if not draft:
        Renderer(b, brand, meta, times, width=540).sheet(out / "sheet.png")
        ok = qa.check(b, brand, times, frozen)
    print(f"  {dst}\n  Total {time.time() - began:.0f}s")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
