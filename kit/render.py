"""Draws every frame with Pillow and pipes it straight into FFmpeg. No browser, no GPU.

All sizes below are written for a 1080x1920 frame and scaled by `self.k`.
"""
from __future__ import annotations

import math
import subprocess
import tempfile
import time
from pathlib import Path

from PIL import Image, ImageColor, ImageDraw, ImageFilter

from . import ff
from .text import Block, fit, is_rtl

W, H = 1080, 1920
STAGE = (22, 200, 1036, 940)  # where recordings and images sit
CAPTION_Y = 1300  # clear of the app buttons at the bottom of TikTok and Reels
LABELS = {"en": ("BEFORE", "AFTER"), "ar": ("قبل", "بعد")}


# ---------- motion: nothing here is linear ----------
def ease(t: float) -> float:
    return 1 - (1 - min(1.0, max(0.0, t))) ** 5


def spring(t: float, stiffness=380.0, damping=31.0) -> float:
    """Fast arrival with a small overshoot, like a real object settling."""
    if t <= 0:
        return 0.0
    w0 = math.sqrt(stiffness)
    z = damping / (2 * w0)
    wd = w0 * math.sqrt(1 - z * z)
    return 1 - math.exp(-z * w0 * t) * (math.cos(wd * t) + z * w0 / wd * math.sin(wd * t))


def rgb(c: str) -> tuple:
    return ImageColor.getrgb(c)


def blend(a, b, p: float) -> tuple:
    return tuple(round(x + (y - x) * p) for x, y in zip(a, b))


class Media:
    """Frames from a video or an image, already scaled to cover a box."""

    def __init__(self, path: Path, box: tuple, zoom: float, start=0.0, speed=1.0, fps=30, still=False):
        info = ff.probe(path)
        self.still = still
        if still:
            img = Image.open(path).convert("RGB")
            info["width"], info["height"] = img.size
        cover = max(box[0] / info["width"], box[1] / info["height"]) * min(max(zoom, 1.0), 1.7)
        self.size = (max(2, round(info["width"] * cover / 2) * 2), max(2, round(info["height"] * cover / 2) * 2))
        self.n, self.last, self.ended_at, self.fps = -1, None, None, fps
        if still:
            self.last = img.resize(self.size, Image.LANCZOS)
            return
        self.p = subprocess.Popen(
            [ff.exe(), "-v", "error", "-nostdin", "-ss", str(start), "-i", str(path), "-an", "-vf",
             f"setpts=(PTS-STARTPTS)/{speed},fps={fps},scale={self.size[0]}:{self.size[1]}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        )

    def at(self, t: float) -> Image.Image:
        want = int(t * self.fps + 0.5)
        while not self.still and self.n < want and self.ended_at is None:
            data = self.p.stdout.read(self.size[0] * self.size[1] * 3)
            if len(data) < self.size[0] * self.size[1] * 3:
                self.ended_at = max(0, self.n) / self.fps
                break
            self.n += 1
            self.last = Image.frombytes("RGB", self.size, data)
        if self.last is None:
            raise SystemExit("A clip gave no frames. Check its path and its \"start\" value.")
        return self.last

    def close(self):
        if not self.still:
            self.p.kill()
            self.p.stdout.close()
            self.p.wait()


class Renderer:
    def __init__(self, brief: dict, brand: dict, meta: dict, times: list, width=1080, fps=30):
        self.b, self.brand, self.times, self.fps = brief, brand, times, fps
        self.k = width / W
        self.size = (width, round(width * H / W / 2) * 2)
        self.c = {n: rgb(v) for n, v in brand["colors"].items()}
        self.words = meta["words"]
        self.rtl = brief["lang"] == "ar"
        self.duration = times[-1][1]
        self.frozen: list = []
        self.cache: dict = {}
        self.media: dict = {}
        self.chunks = self._chunks()
        self.dark, self.light = self._gradient(self.c["ink"], self.c["ink2"]), self._gradient(blend(self.c["paper"], (255, 255, 255), 0.7), self.c["paper"])

    # ---------- building blocks ----------
    def s(self, v: float) -> int:
        return round(v * self.k)

    def _gradient(self, a, b) -> Image.Image:
        small = Image.new("RGB", (9, 16))
        small.putdata([blend(a, b, (x / 8 * 0.35 + y / 15 * 0.65) ** 1.4) for y in range(16) for x in range(9)])
        return small.resize(self.size, Image.BICUBIC)

    def _mask(self, w: int, h: int, r: int) -> Image.Image:
        key = ("mask", w, h, r)
        if key not in self.cache:
            big = Image.new("L", (w * 3, h * 3), 0)
            ImageDraw.Draw(big).rounded_rectangle((0, 0, w * 3 - 1, h * 3 - 1), r * 3, fill=255)
            self.cache[key] = big.resize((w, h), Image.LANCZOS)
        return self.cache[key]

    def card(self, w: float, h: float, fill, edge=None, r=28, shadow=70) -> tuple[Image.Image, int]:
        """A rounded card with a soft shadow. Returns the layer and its padding."""
        w, h, r, pad = round(w), round(h), self.s(r), self.s(44)
        layer = Image.new("RGBA", (w + pad * 2, h + pad * 2), (*self.c["ink"], 0))
        if shadow:
            sh = Image.new("L", layer.size, 0)
            sh.paste(self._mask(w, h, r).point(lambda v: v * shadow // 255), (pad, pad + self.s(14)))
            layer.putalpha(sh.filter(ImageFilter.GaussianBlur(self.s(16))))
        face = Image.new("RGBA", (w, h), (*fill, 255))
        if edge:
            bar = self.s(12)
            x = w - bar if self.rtl else 0
            ImageDraw.Draw(face).rectangle((x, 0, x + bar, h), fill=(*edge, 255))
        layer.paste(face, (pad, pad), self._mask(w, h, r))
        return layer, pad

    def put(self, img: Image.Image, layer: Image.Image, x: float, y: float, alpha=1.0, scale=1.0):
        if alpha <= 0.01:
            return
        if abs(scale - 1) > 0.004:
            w, h = layer.size
            layer = layer.resize((max(1, round(w * scale)), max(1, round(h * scale))), Image.BILINEAR)
            x, y = x + (w - layer.size[0]) / 2, y + (h - layer.size[1]) / 2
        mask = layer.getchannel("A")
        if alpha < 0.99:
            mask = mask.point(lambda v: int(v * alpha))
        img.paste(layer.convert("RGB"), (round(x), round(y)), mask)

    def cached(self, key, build):
        if key not in self.cache:
            self.cache[key] = build()
        return self.cache[key]

    def pill(self, text: str, fill, color, size=30) -> Image.Image:
        def build():
            t = Block(text, self.s(size), self.s(860))
            pw, ph = self.s(28), self.s(14)
            layer, pad = self.card(t.w + pw * 2, t.h + ph * 2, fill, r=(size * 1.32 + 28) / 2, shadow=40)
            t.draw(ImageDraw.Draw(layer), pad + pw, pad + ph - self.s(size * 0.05), color)
            return layer

        return self.cached(("pill", text, fill, color, size), build)

    def pill_at(self, img, layer, cx: float, cy: float, alpha=1.0, scale=1.0):
        self.put(img, layer, cx - layer.size[0] / 2, cy - layer.size[1] / 2, alpha, scale)

    def text_card(self, text: str, fill, color, edge, mark: str | None, label="", blur="", size=46, w=964) -> dict:
        """A card with a tick or a cross, an optional label, and optionally blurred words."""
        def build():
            inner = self.s(w - 96)
            t = fit(text, self.s(size), inner, 4, align="right" if is_rtl(text) else "left")
            top = self.s(96 if (mark or label) else 40)
            h = top + t.h + self.s(38)
            layer, pad = self.card(self.s(w), h, fill, edge)
            d = ImageDraw.Draw(layer)
            tx = pad + (self.s(w) - self.s(48) - t.w if t.rtl else self.s(48))
            hidden = set()
            if blur:
                words, want = text.split(), blur.split()
                for i in range(len(words) - len(want) + 1):
                    if words[i : i + len(want)] == want:
                        hidden = set(range(i, i + len(want)))
            t.draw(d, tx, pad + top, lambda i: None if i in hidden else (*color, 255))
            if hidden:
                soft = Image.new("RGBA", layer.size, (*color, 0))
                t.draw(ImageDraw.Draw(soft), tx, pad + top, (*color, 235), only=hidden)
                layer.alpha_composite(soft.filter(ImageFilter.GaussianBlur(self.s(9))))
            r = self.s(22)
            mx = pad + (self.s(w) - self.s(48) - r if self.rtl else self.s(48) + r)
            my = pad + self.s(56)
            if mark:
                d.ellipse((mx - r, my - r, mx + r, my + r), fill=(*edge, 255))
                q, lw = r * 0.42, max(2, self.s(6))
                if mark == "x":
                    d.line((mx - q, my - q, mx + q, my + q), fill="white", width=lw)
                    d.line((mx - q, my + q, mx + q, my - q), fill="white", width=lw)
                else:
                    d.line((mx - q * 1.1, my, mx - q * 0.2, my + q, mx + q * 1.2, my - q * 0.9), fill="white", width=lw, joint="curve")
            if label:
                lb = Block(label, self.s(28), inner)
                gap = r * 2 if mark else 0
                lx = mx - gap - lb.w + (0 if mark else r) if self.rtl else mx + gap - (0 if mark else r)
                lb.draw(d, lx, my - lb.h * 0.52, (*edge, 255))
            return {"layer": layer, "pad": pad, "h": h, "lines": [(tx + x, pad + top + y + t.line_h * 0.56, lw) for x, y, lw in t.lines], "rtl": t.rtl}

        return self.cached(("tcard", text, fill, mark, label, blur, size, w), build)

    def put_card(self, img, c: dict, y: float, t: float, strike=None, lift=60):
        """Springs a card in at time 0; `strike` draws the red marker through its text."""
        p = spring(t)
        x = (self.size[0] - c["layer"].size[0]) / 2
        yy = y - c["pad"] + (1 - p) * self.s(lift)
        self.put(img, c["layer"], x, yy, min(1, t / 0.12), 0.94 + 0.06 * p)
        if strike is not None and strike > 0:
            d, done = ImageDraw.Draw(img), 0.0
            total = sum(l[2] for l in c["lines"])
            for lx, ly, lw in c["lines"]:
                part = min(1, max(0, (ease(strike) * total - done) / max(1, lw)))
                done += lw
                if part <= 0:
                    break
                a, z = (lx + lw * (1 - part), lx + lw) if c["rtl"] else (lx, lx + lw * part)
                th = self.s(5)
                d.rounded_rectangle((x + a - th, yy + ly - th, x + z + th, yy + ly + th), th, fill=self.c["bad"])

    def headline(self, img, text: str, y: float, t: float, color, size=88, lines=3) -> float:
        """Big text that lands word by word in the first 0.3 seconds. Returns its bottom edge."""
        b = self.cached(("head", text, size), lambda: fit(text, self.s(size), self.s(950), lines, leading=1.22))
        n = max(1, len(text.split()))
        x = (self.size[0] - b.w) / 2
        behind = img.getpixel((round(self.size[0] / 2), round(min(self.size[1] - 1, y + b.h / 2))))
        d = ImageDraw.Draw(img)
        for i in range(n):
            p = ease((t - 0.22 * i / n) / 0.2)
            if p > 0:
                b.draw(d, x, y + (1 - p) * self.s(34), blend(behind, color, p), only={i})
        return y + b.h

    # ---------- captions ----------
    def _chunks(self) -> list:
        """At most 5 words at a time, split evenly so no word is left alone."""
        phrases, cur = [], []
        for i, w in enumerate(self.words):
            if cur and self.words[cur[-1]]["scene"] != w["scene"]:
                phrases.append(cur)
                cur = []
            cur.append(i)
            if w["word"][-1] in ".!?؟،,…" and len(cur) > 1:
                phrases.append(cur)
                cur = []
        if cur:
            phrases.append(cur)
        out = []
        for ph in phrases:
            if len(ph) == 1 and out and len(out[-1]) < 5 and self.words[out[-1][0]]["scene"] == self.words[ph[0]]["scene"]:
                out[-1].extend(ph)
                continue
            parts = math.ceil(len(ph) / 5)
            for k in range(parts):
                out.append(ph[len(ph) * k // parts : len(ph) * (k + 1) // parts])
        return out

    def caption(self, img, t: float):
        now = None
        for c in self.chunks:
            if self.words[c[0]]["start"] - 0.05 <= t:
                now = c
        if not now:
            return
        t0 = self.words[now[0]]["start"] - 0.05
        text = " ".join(self.words[i]["word"] for i in now)
        active = max((k for k, i in enumerate(now) if self.words[i]["start"] <= t + 0.03), default=0)

        def build():
            b = fit(text, self.s(58), self.s(830), 2, rtl=self.rtl)
            layer, pad = self.card(b.w + self.s(64), b.h + self.s(40), (255, 255, 255), r=26, shadow=60)
            b.draw(ImageDraw.Draw(layer), pad + self.s(32), pad + self.s(16), lambda i: self.c["accent"] if i == active else self.c["ink"])
            return layer

        self.pill_at(img, self.cached(("cap", now[0], active), build), self.size[0] * 0.48, self.s(CAPTION_Y), min(1, (t - t0) / 0.08 + 0.3), 0.92 + 0.08 * spring(t - t0))

    # ---------- scenes ----------
    def frame(self, t: float) -> Image.Image:
        n = next((i for i, (a, z) in enumerate(self.times) if a <= t < z), len(self.times) - 1)
        sc, (a, z) = self.b["scenes"][n], self.times[n]
        kind = sc["type"]
        img = (self.dark if kind.startswith("hook") or kind == "cta" else self.light).copy()
        getattr(self, "_" + kind)(img, sc, t - a, z - a, n)
        if kind != "cta" and sc.get("captions", True) and not (kind.startswith("hook") and t < 1.5):
            self.caption(img, t)
        return img

    def chips(self, img, sc: dict):
        y = self.s(130)
        if self.brand.get("handle"):
            h = self.pill(self.brand["handle"], self.c["ink"], (255, 255, 255))
            self.pill_at(img, h, self.s(30) + h.size[0] / 2 - self.s(20), y)
        label = sc.get("label") or self.b.get("label")
        if label:
            p = self.pill(label, blend(self.c["accent"], (255, 255, 255), 0.86), self.c["accent"])
            self.pill_at(img, p, self.size[0] - self.s(30) - p.size[0] / 2 + self.s(20), y)

    def _hook_split(self, img, sc, t, dur, n):
        y = self.headline(img, sc["headline"], self.s(330), t, (255, 255, 255)) + self.s(56)
        bad = self.text_card(sc["bad"], blend(self.c["ink"], (255, 255, 255), 0.10), (235, 238, 245), self.c["bad"], "x", "#1")
        good = self.text_card(sc["good"], (255, 255, 255), self.c["ink"], self.c["good"], "v", "#2", blur=sc.get("blur", ""))
        self.put_card(img, bad, y, t + 0.05, strike=(t - 0.35) / 0.4)
        self.put_card(img, good, y + bad["h"] + self.s(30), t - 0.12)

    def _hook_message(self, img, sc, t, dur, n):
        card = self.text_card(sc["message"], (255, 255, 255), self.c["ink"], self.c["accent"], None, sc["sender"], size=48)
        self.put_card(img, card, self.s(330), t, lift=-260)
        self.headline(img, sc["headline"], self.s(330) + card["h"] + self.s(70), t - 0.18, (255, 255, 255))

    def _hook_strike(self, img, sc, t, dur, n):
        y = self.headline(img, sc["headline"], self.s(360), t, (255, 255, 255)) + self.s(70)
        card = self.text_card(sc["line"], (255, 255, 255), self.c["ink"], self.c["bad"], None, size=66)
        self.put_card(img, card, y, t + 0.08, strike=(t - 0.3) / 0.45)

    def _hook_image(self, img, sc, t, dur, n):
        """A full-screen picture with the hook on top, darkened so the words stay readable."""
        self._media(img, {"zoom": 1.15, **sc, "full": True}, t, dur, n, True)
        img.paste(self.c["ink"], (0, 0), self.cached("scrim", self._scrim))
        self.headline(img, sc["headline"], self.s(330), t, (255, 255, 255), size=104)

    def _scrim(self) -> Image.Image:
        small = Image.new("L", (1, 32))
        small.putdata([round(205 * max(0.12, 1 - y / 17)) for y in range(32)])
        return small.resize(self.size, Image.BICUBIC)

    def _clip(self, img, sc, t, dur, n):
        self._media(img, sc, t, dur, n, False)

    def _image(self, img, sc, t, dur, n):
        self._media(img, sc, t, dur, n, True)

    def _media(self, img, sc, t, dur, n, still):
        full = sc.get("full", False)
        x, y, w, h = (0, 0, *self.size) if full else (self.s(v) for v in STAGE)
        zoom = float(sc.get("zoom", 1.12 if still else 1.0))
        spot = sc.get("spotlight")
        if n not in self.media:
            self.media[n] = Media(self.b["project"] / sc["src"], (w, h), zoom, sc.get("start", 0), sc.get("speed", 1), self.fps, still)
        m = self.media[n]
        src = m.at(t)
        if m.ended_at is not None and t - m.ended_at > 0.4 and n not in [f[0] for f in self.frozen]:
            self.frozen.append((n, m.ended_at, dur))
        # Camera: land on the target with a spring, then keep drifting so it never sits still.
        p = spring(t - float(sc.get("zoom_at", 0.25)), 120, 20)
        if spot:  # never zoom so far that the spotlight leaves the frame
            cover = max(w / src.size[0], h / src.size[1])
            zoom = max(1.0, min(zoom, 0.94 * w / (spot[2] * src.size[0] * cover), 0.94 * h / (spot[3] * src.size[1] * cover)))
        z = 1 + (zoom - 1) * p + 0.03 * ease(t / max(dur, 0.1)) * (1 if still else 0)
        base = max(w / src.size[0], h / src.size[1])
        cw, ch = w / (base * z), h / (base * z)
        fx, fy = sc.get("focus") or ([spot[0] + spot[2] / 2, spot[1] + spot[3] / 2] if spot else [0.5, 0.5])
        cx = min(max(fx * src.size[0], cw / 2), src.size[0] - cw / 2)
        cy = min(max(fy * src.size[1], ch / 2), src.size[1] - ch / 2)
        box = (cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2)
        view = src.resize((w, h), Image.BILINEAR, box=box)
        if spot and p > 0.02:
            r = [(spot[0] * src.size[0] - box[0]) * w / cw, (spot[1] * src.size[1] - box[1]) * h / ch]
            r += [r[0] + spot[2] * src.size[0] * w / cw, r[1] + spot[3] * src.size[1] * h / ch]
            shade = Image.new("L", (w, h), int(120 * min(1, p)))
            ImageDraw.Draw(shade).rounded_rectangle(r, self.s(16), fill=0)
            view.paste(self.c["ink"], (0, 0), shade)
            ImageDraw.Draw(view).rounded_rectangle(r, self.s(16), outline=self.c["accent"], width=max(2, self.s(5)))
        if full:
            img.paste(view, (0, 0))
            return
        rise = round((1 - spring(t)) * self.s(70)) if n else 0
        shadow = self.cached(("stage", w, h), lambda: self.card(w, h, (255, 255, 255)))
        self.put(img, shadow[0], x - shadow[1], y - shadow[1] + rise)
        img.paste(view, (x, y + rise), self._mask(w, h, self.s(28)))
        self.chips(img, sc)

    def _before_after(self, img, sc, t, dur, n):
        self.chips(img, sc)
        labels = LABELS.get(self.b["lang"], LABELS["en"])
        a = self.text_card(sc["before"], blend(self.c["bad"], (255, 255, 255), 0.90), self.c["ink"], self.c["bad"], "x", sc.get("before_label", labels[0]), size=50)
        z = self.text_card(sc["after"], (255, 255, 255), self.c["ink"], self.c["good"], "v", sc.get("after_label", labels[1]), size=54)
        y = self.s(STAGE[1] + STAGE[3] / 2) - (a["h"] + z["h"] + self.s(36)) / 2
        self.put_card(img, a, y, t + 0.05, strike=(t - 0.3) / 0.4)
        self.put_card(img, z, y + a["h"] + self.s(36), t - min(0.8, dur * 0.35))

    def _list(self, img, sc, t, dur, n):
        self.chips(img, sc)
        y = self.s(230)
        if sc.get("title"):
            y = self.headline(img, sc["title"], y, t, self.c["ink"], size=70, lines=2) + self.s(40)
        for i, item in enumerate(sc["items"]):
            bad = item.startswith("x ")
            c = self.text_card(item[2:] if bad else item, (255, 255, 255), self.c["ink"], self.c["bad" if bad else "good"], "x" if bad else "v", str(i + 1), size=44)
            self.put_card(img, c, y, t - self._item_at(i, len(sc["items"]), dur))
            y += c["h"] + self.s(22)

    @staticmethod
    def _item_at(i: int, count: int, dur: float) -> float:
        return 0.15 + i * (dur * 0.75) / max(1, count)

    def _text(self, img, sc, t, dur, n):
        self.chips(img, sc)
        b = fit(sc["text"], self.s(110), self.s(950), 5, leading=1.22)
        self.headline(img, sc["text"], self.s(STAGE[1] + STAGE[3] / 2) - b.h / 2, t, self.c["ink"], size=110, lines=5)

    def _cta(self, img, sc, t, dur, n):
        y = self.headline(img, sc["text"], self.s(620), t, (255, 255, 255), size=84, lines=4)
        if self.brand.get("handle"):
            self.pill_at(img, self.pill(self.brand["handle"], (255, 255, 255), self.c["accent"], 44), self.size[0] / 2, y + self.s(110), min(1, max(0, t - 0.25) / 0.1), 0.9 + 0.1 * spring(t - 0.25))

    # ---------- outputs ----------
    def cover(self) -> Image.Image:
        """Poster for the profile grid. Everything stays inside Instagram's centred 3:4 crop."""
        c = self.b.get("cover") or {}
        img = self.dark.copy()
        text = c.get("headline") or self.b["scenes"][0].get("headline") or self.b["scenes"][0].get("text") or ""
        if text:
            b = fit(text, self.s(128), self.s(930), 4, leading=1.2)
            y = (self.size[1] - b.h) / 2
            b.draw(ImageDraw.Draw(img), (self.size[0] - b.w) / 2, y, (255, 255, 255))
            if c.get("badge"):
                self.pill_at(img, self.pill(c["badge"], (255, 255, 255), self.c["ink"], 40), self.size[0] / 2, y - self.s(100))
            if self.brand.get("handle"):
                self.pill_at(img, self.pill(self.brand["handle"], self.c["accent"], (255, 255, 255), 34), self.size[0] / 2, y + b.h + self.s(100))
        return img

    def events(self) -> list:
        """Moments that deserve a sound."""
        out = []
        for n, (sc, (a, z)) in enumerate(zip(self.b["scenes"], self.times)):
            k = sc["type"]
            if n:
                out.append((a, "whoosh"))
            if k in ("hook_split", "before_after", "hook_strike"):
                out.append((a + 0.42, "scratch"))
            if k == "hook_message":
                out.append((0.12, "pop"))
            if k == "before_after":
                out.append((a + min(0.8, (z - a) * 0.35) + 0.06, "pop"))
            if k == "list":
                out += [(a + self._item_at(i, len(sc["items"]), z - a) + 0.05, "pop") for i in range(len(sc["items"]))]
            if k == "cta":
                out.append((a + 0.3, "pop"))
        return out

    def sheet(self, path: Path) -> None:
        """One picture with every scene, for a ten-second review before the full render."""
        shots = [self.cover()]
        for n, (a, z) in enumerate(self.times):
            shots.append(self.frame(a + (z - a) * 0.8))
        w, h = 270, 480
        cols = min(len(shots), 6)
        rows = math.ceil(len(shots) / cols)
        out = Image.new("RGB", (cols * (w + 10) + 10, rows * (h + 10) + 10), "white")
        for i, s in enumerate(shots):
            out.paste(s.resize((w, h), Image.LANCZOS), (10 + i % cols * (w + 10), 10 + i // cols * (h + 10)))
        out.save(path)
        self.close()

    def close(self):
        for m in self.media.values():
            m.close()
        self.media.clear()

    def video(self, audio: Path, dst: Path, draft=False) -> None:
        total = max(1, round(self.duration * self.fps))
        w, h = self.size
        cover = self.cover()
        if not draft:
            cover.save(dst.with_name("cover.png"))
        with tempfile.TemporaryFile() as log:
            p = subprocess.Popen(
                [ff.exe(), "-y", "-v", "error", "-nostdin", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(self.fps), "-i", "-",
                 "-i", str(audio), "-c:v", "libx264", "-preset", "ultrafast" if draft else "veryfast", "-crf", "28" if draft else "19",
                 "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-t", f"{total / self.fps:.3f}", "-movflags", "+faststart", str(dst)],
                stdin=subprocess.PIPE, stderr=log,
            )
            began = time.time()
            try:
                for i in range(total):
                    # Frame 0 is the cover, because some schedulers use it as the thumbnail.
                    img = cover if i == 0 else self.frame(i / self.fps)
                    p.stdin.write(img.tobytes())
                    if i % self.fps == 0:
                        print(f"\r  Rendering {i * 100 // total}%", end="", flush=True)
                p.stdin.close()
            except (BrokenPipeError, OSError):
                pass
            if p.wait():
                log.seek(0)
                raise SystemExit("\nFFmpeg stopped: " + log.read().decode("utf-8", "replace")[-600:])
        self.close()
        print(f"\r  Rendered {total / self.fps:.1f}s of video in {time.time() - began:.0f}s")
