"""AI pictures from a `prompt`, without heavy work on the laptop.

By hand (default): the kit writes the prompts. You paste them into any AI chat app and
save each result as media/scene-1.png, media/scene-2.png and so on.
Automatic: set CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN, and the kit makes them itself.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import time
import urllib.error
import urllib.request

from PIL import Image, ImageDraw

from .text import fit

MODEL = "@cf/black-forest-labs/flux-1-schnell"
TYPES = (".png", ".jpg", ".jpeg", ".webp")


def _cloudflare(prompt: str, seed: int) -> Image.Image:
    base = os.environ.get("CLOUDFLARE_API_BASE", "https://api.cloudflare.com/client/v4")
    problem = ""
    for wait in (5, 20, 0):
        req = urllib.request.Request(
            f"{base}/accounts/{os.environ['CLOUDFLARE_ACCOUNT_ID']}/ai/run/{MODEL}",
            data=json.dumps({"prompt": prompt[:2048], "seed": seed, "steps": 6}).encode(),
            headers={"Authorization": f"Bearer {os.environ['CLOUDFLARE_API_TOKEN']}", "Content-Type": "application/json", "User-Agent": "faceless-video-kit"},
        )
        try:
            data = json.loads(urllib.request.urlopen(req, timeout=120).read())
            return Image.open(io.BytesIO(base64.b64decode(data["result"]["image"]))).convert("RGB")
        except urllib.error.HTTPError as e:
            problem = f"error {e.code}: {e.read().decode('utf-8', 'replace')[:200]}"
            if e.code in (400, 401, 403, 404):
                break  # waiting will not fix these
        except (OSError, ValueError, KeyError) as e:
            problem = f"{type(e).__name__}: {e}"
        time.sleep(wait)
    raise SystemExit(f"Cloudflare could not make the picture ({problem}).\nCheck the account id, the token and today's free allowance, or make the pictures by hand.")


def _placeholder(path, n: int, prompt: str, size: tuple) -> None:
    img = Image.new("RGB", size, "#334155")
    d = ImageDraw.Draw(img)
    top = fit(f"Picture {n}", 90, size[0] * 0.8, 1)
    body = fit(prompt, 46, size[0] * 0.8, 7, weight="SemiBold")
    y = (size[1] - top.h - body.h) / 2
    top.draw(d, (size[0] - top.w) / 2, y, "white")
    body.draw(d, (size[0] - body.w) / 2, y + top.h, "#CBD5E1")
    img.save(path)


def make(b: dict, final: bool) -> None:
    """Fill in `src` for every scene with a `prompt`. A final render needs every picture; a preview does not."""
    media, missing = b["project"] / "media", []
    auto = bool(os.environ.get("CLOUDFLARE_ACCOUNT_ID") and os.environ.get("CLOUDFLARE_API_TOKEN"))
    for n, s in enumerate(b["scenes"], 1):
        if not s.get("prompt") or s.get("src"):
            continue
        mine = next((media / f"scene-{n}{t}" for t in TYPES if (media / f"scene-{n}{t}").exists()), None)
        if mine:
            s["src"] = f"media/{mine.name}"
            continue
        tall = s["type"] == "hook_image" or s.get("full", False)
        prompt = " ".join(x.strip() for x in (s["prompt"], b.get("image_style", ""), "No text or logos.") if x.strip())
        if auto:
            seed = int(s.get("seed", 1))
            name = f"ai-{hashlib.sha256(f'{prompt}|{seed}'.encode()).hexdigest()[:10]}.jpg"
            if not (media / name).exists():
                print(f"  Making the picture for scene {n}", flush=True)
                media.mkdir(exist_ok=True)
                _cloudflare(prompt, seed).save(media / name, quality=93)
            s["src"] = f"media/{name}"
            continue
        missing.append((n, prompt, tall))
        size = (1080, 1920) if tall else (1200, 1088)
        _placeholder(b["out"] / f"placeholder-{n}.png", n, s["prompt"], size)
        s["src"] = f"out/placeholder-{n}.png"
    guide = b["out"] / "pictures.md"
    if not missing:
        guide.unlink(missing_ok=True)
        return
    text = "# Pictures to make\n\nPaste each prompt into any AI chat app that makes pictures, such as Gemini or ChatGPT.\nSave the result in this project's `media` folder with the name shown (.png, .jpg and .webp all work).\n"
    for n, prompt, tall in missing:
        text += f"\n## media/scene-{n}.png\n\n> Create an image, {'vertical 9:16' if tall else 'square 1:1'}. {prompt}\n"
    guide.write_text(text, encoding="utf-8")
    note = f"{len(missing)} picture(s) still to make: " + ", ".join(f"media/scene-{n}.png" for n, _, _ in missing) + f"\n  The prompts are in {guide}"
    if final:
        raise SystemExit(f"  {note}\n  Add them, then render again. Use sheet or draft to preview without them.")
    print(f"  {note}\n  The preview shows grey placeholders for now")
