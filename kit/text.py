"""Text layout for English and Arabic, with correct order when the two are mixed.

Every word keeps its index, so a caption can light up the word being spoken.
"""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

import arabic_reshaper
from bidi.algorithm import get_display
from PIL import ImageFont

FONTS = Path(__file__).resolve().parent.parent / "fonts"
TASHKEEL = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]")
ARABIC = re.compile(r"[\u0600-\u06FF]")
# A run that must stay left-to-right inside Arabic: "CV", "3", "v2.1", "#2"
LATIN_RUN = re.compile(r"[A-Za-z0-9#@$](?:[A-Za-z0-9.\-+/_@%:'’]*[A-Za-z0-9%+])?")


@lru_cache(maxsize=64)
def font(size: int, weight: str = "Bold"):
    return ImageFont.truetype(str(FONTS / f"IBMPlexSansArabic-{weight}.woff2"), max(8, int(size)), layout_engine=ImageFont.Layout.BASIC)


def is_rtl(text: str) -> bool:
    return bool(ARABIC.search(text))


@lru_cache(maxsize=4096)
def _segments(word: str, rtl: bool) -> tuple:
    """Split one word into (visible text, is_ltr) pieces. 'الـCV،' becomes three pieces."""
    if not rtl:
        return ((word, True),)
    out, pos = [], 0
    for m in LATIN_RUN.finditer(word):
        if m.start() > pos:
            out.append((word[pos : m.start()], False))
        out.append((m.group(), True))
        pos = m.end()
    if pos < len(word):
        out.append((word[pos:], False))
    return tuple((s if ltr else get_display(arabic_reshaper.reshape(s), base_dir="R"), ltr) for s, ltr in out)


class Block:
    """Wrapped text. `lines` holds (x, y, width) and `items` holds (x, y, text, word index)."""

    def __init__(self, text: str, size: int, max_w: float, weight="Bold", align="center", leading=1.32, rtl=None):
        self.font = font(size, weight)
        self.size = size
        self.rtl = is_rtl(text) if rtl is None else rtl
        words = text.split()
        space = self.font.getlength(" ") or size * 0.25
        widths = [sum(self.font.getlength(s) for s, _ in _segments(w, self.rtl)) for w in words]
        rows, row, used = [], [], 0.0
        for i, w in enumerate(widths):
            if row and used + space + w > max_w:
                rows.append((row, used))
                row, used = [], 0.0
            used += (space if row else 0) + w
            row.append(i)
        if row:
            rows.append((row, used))
        self.w = max((u for _, u in rows), default=0)
        self.line_h = size * leading
        self.h = self.line_h * len(rows)
        self.lines, self.items = [], []
        for n, (row, used) in enumerate(rows):
            x = {"center": (self.w - used) / 2, "left": 0, "right": self.w - used}[align]
            y = n * self.line_h
            self.lines.append((x, y, used))
            pieces = [(s, ltr, i, k == 0 and j > 0) for j, i in enumerate(row) for k, (s, ltr) in enumerate(_segments(words[i], self.rtl))]
            if not self.rtl:
                for s, _, i, gap in pieces:
                    x += space if gap else 0
                    self.items.append((x, y, s, i))
                    x += self.font.getlength(s)
                continue
            # Arabic: walk from the right edge; keep each Latin run in reading order.
            x += used
            k = 0
            while k < len(pieces):
                end = k + 1
                while pieces[k][1] and end < len(pieces) and pieces[end][1]:
                    end += 1
                run = pieces[k:end]
                x -= space if run[0][3] else 0
                run_w = sum(self.font.getlength(p[0]) + (space if q and p[3] else 0) for q, p in enumerate(run))
                x -= run_w
                cx = x
                for q, (s, _, i, gap) in enumerate(run):
                    cx += space if q and gap else 0
                    self.items.append((cx, y, s, i))
                    cx += self.font.getlength(s)
                k = end

    def draw(self, d, x, y, color, only=None):
        """`color` is a colour, or a function from word index to colour (None hides the word)."""
        for ix, iy, s, i in self.items:
            if only is not None and i not in only:
                continue
            c = color(i) if callable(color) else color
            if c is not None:
                d.text((x + ix, y + iy), s, font=self.font, fill=c)


def fit(text: str, size: int, max_w: float, max_lines: int, **kw) -> Block:
    """Largest block, up to `size`, that fits the width in `max_lines` lines."""
    while True:
        b = Block(text, size, max_w, **kw)
        if (len(b.lines) <= max_lines and b.w <= max_w) or size <= 18:
            return b
        size = int(size * 0.93)
