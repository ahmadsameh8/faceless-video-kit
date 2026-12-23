"""Voiceover plus exact word timings. The voice sets the timing; the picture follows it.

Providers (brief.json -> voice.provider):
  edge        free cloud voices, no key, no GPU (default)
  recorded    your own recording: voice.file
  elevenlabs  paid; needs ELEVENLABS_API_KEY and voice.name = the voice id
"""
from __future__ import annotations

import asyncio
import base64
import difflib
import hashlib
import json
import os
import time
import urllib.request
from pathlib import Path

from . import ff
from .brief import spoken_words
from .text import TASHKEEL

DEFAULT = {"en": "en-US-AndrewNeural", "ar": "ar-EG-ShakirNeural"}
PUNCT = ".,!?;:،؛؟…\"'()«»—-"


def _script(b: dict) -> tuple[str, list[tuple[int, int]]]:
    """Text sent to the voice, and where each on-screen word sits inside it."""
    swap = b.get("pronounce") or {}
    raw = [w for s in b["scenes"] for w in s.get("say", "").split()]
    raw = [w for w in raw if TASHKEEL.sub("", w)]
    text, spans = "", []
    for w in raw:
        core = w.strip(PUNCT)
        said = w.replace(core, swap[core]) if core and core in swap else w
        text += " " if text else ""
        spans.append((len(text), len(text) + len(said)))
        text += said
    return text, spans


def _edge(text: str, v: dict, lang: str, out: Path) -> list:
    import edge_tts

    async def go():
        marks, audio = [], bytearray()
        tts = edge_tts.Communicate(text, v.get("name") or DEFAULT.get(lang, DEFAULT["en"]), rate=v.get("rate", "+0%"), boundary="WordBoundary")
        async for c in tts.stream():
            if c["type"] == "audio":
                audio += c["data"]
            elif c["type"] == "WordBoundary":
                marks.append((c["text"], c["offset"] / 1e7, (c["offset"] + c["duration"]) / 1e7))
        return marks, bytes(audio)

    waits = [2, 6, 15]  # the free service sometimes drops a connection
    for attempt in range(len(waits) + 1):
        try:
            marks, audio = asyncio.run(go())
            break
        except Exception as e:
            if attempt == len(waits):
                raise SystemExit(f"The free voice service did not answer ({type(e).__name__}: {e}).\nCheck your internet and try again, or record the lines yourself (voice.provider = \"recorded\").")
            print(f"  Voice service busy, trying again in {waits[attempt]}s")
            time.sleep(waits[attempt])
    out.write_bytes(audio)
    timed, pos, low = [], 0, text.casefold()
    for said, t0, t1 in marks:
        at = low.find(said.casefold(), pos)
        if at >= 0:
            timed.append((at, at + len(said), t0, t1))
            pos = at + len(said)
    return timed


def _elevenlabs(text: str, v: dict, lang: str, out: Path) -> list:
    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key or not v.get("name"):
        raise SystemExit("ElevenLabs needs the ELEVENLABS_API_KEY environment variable and voice.name = your voice id.")
    body = {"text": text, "model_id": v.get("model", "eleven_multilingual_v2"), "voice_settings": v.get("settings", {"stability": 0.35, "similarity_boost": 0.8, "style": 0.55})}
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{v['name']}/with-timestamps?output_format=mp3_44100_128",
        data=json.dumps(body).encode(), headers={"xi-api-key": key, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        data = json.loads(r.read())
    out.write_bytes(base64.b64decode(data["audio_base64"]))
    a = data["alignment"]
    return [(i, i + 1, s, e) for i, (s, e) in enumerate(zip(a["character_start_times_seconds"], a["character_end_times_seconds"]))]


def _recorded(b: dict, v: dict, text: str, spans: list) -> tuple[Path, list]:
    src = b["project"] / v.get("file", "media/voice.wav")
    if not src.exists():
        raise SystemExit(f"Recording not found: {src}")
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        print("  Captions are estimated. For exact ones: pip install faster-whisper")
        dur = ff.probe(src)["duration"]
        return src, [(a, z, dur * a / len(text), dur * z / len(text)) for a, z in spans]
    segs, _ = WhisperModel(v.get("whisper", "base"), device="cpu", compute_type="int8").transcribe(str(src), language=b["lang"], word_timestamps=True)
    heard = [w for s in segs for w in s.words]

    def norm(w):
        return TASHKEEL.sub("", w).strip(PUNCT + " ").casefold()

    script = [norm(text[a:z]) for a, z in spans]
    timed = []
    for m in difflib.SequenceMatcher(None, script, [norm(w.word) for w in heard], autojunk=False).get_matching_blocks():
        for k in range(m.size):
            w = heard[m.b + k]
            timed.append((*spans[m.a + k], w.start, w.end))
    print(f"  Matched {len(timed)} of {len(spans)} words to your recording")
    return src, timed


def _to_words(spans: list, timed: list, duration: float) -> list[list[float]]:
    """Turn timed character ranges into one start and end per word, filling any gaps."""
    out: list = []
    for a, z in spans:
        t0, t1 = None, None
        for c0, c1, s, e in timed:
            if c1 <= a or c0 >= z:
                continue
            n = c1 - c0
            s2, e2 = s + (e - s) * (max(a, c0) - c0) / n, s + (e - s) * (min(z, c1) - c0) / n
            t0, t1 = s2 if t0 is None else min(t0, s2), e2 if t1 is None else max(t1, e2)
        out.append([t0, t1])
    i = 0
    while i < len(out):
        if out[i][0] is not None:
            i += 1
            continue
        j = i
        while j < len(out) and out[j][0] is None:
            j += 1
        lo = out[i - 1][1] if i else 0.0
        hi = out[j][0] if j < len(out) else duration
        step = max(0.0, hi - lo) / (j - i)
        for k in range(i, j):
            out[k] = [lo + step * (k - i), lo + step * (k - i + 1)]
        i = j
    return [[round(s, 3), round(e, 3)] for s, e in out]


def make(b: dict) -> dict:
    """Create out/voice.wav and out/words.json. Reuses them when nothing changed."""
    words = spoken_words(b)
    meta_f, wav = b["out"] / "words.json", b["out"] / "voice.wav"
    if not words:
        return {"duration": 0.0, "words": []}
    v = b.get("voice") or {}
    provider = v.get("provider", "edge")
    text, spans = _script(b)
    stamp = [provider, text, b["lang"], v]
    if provider == "recorded" and (b["project"] / v.get("file", "media/voice.wav")).exists():
        stamp.append((b["project"] / v.get("file", "media/voice.wav")).stat().st_mtime)
    key = hashlib.sha256(json.dumps(stamp, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]
    scene_of = [n for _, n in words]
    if meta_f.exists() and wav.exists():
        old = json.loads(meta_f.read_text(encoding="utf-8"))
        if old.get("key") == key:
            for w, n in zip(old["words"], scene_of):
                w["scene"] = n
            print("  Voice unchanged, reusing it")
            return old
    raw = b["out"] / "voice.mp3"
    if provider == "edge":
        timed = _edge(text, v, b["lang"], raw)
    elif provider == "elevenlabs":
        timed = _elevenlabs(text, v, b["lang"], raw)
    elif provider == "recorded":
        raw, timed = _recorded(b, v, text, spans)
    else:
        raise SystemExit(f"Unknown voice.provider {provider!r}. Use edge, recorded or elevenlabs.")
    ff.run(["-y", "-i", str(raw), "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(wav)])
    dur = ff.probe(wav)["duration"]
    times = _to_words(spans, timed, dur)
    meta = {"key": key, "duration": dur, "words": [{"word": w, "scene": n, "start": s, "end": e} for (w, n), (s, e) in zip(words, times)]}
    meta_f.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"  Voice: {dur:.1f}s, {len(words)} words")
    return meta


def timeline(b: dict, meta: dict) -> list[tuple[float, float]]:
    """Start and end of every scene. Spoken scenes start with their first word."""
    first: dict = {}
    for w in meta["words"]:
        first.setdefault(w["scene"], w["start"])
    out, t = [], 0.0
    spoken = sorted(first)
    for n, s in enumerate(b["scenes"]):
        if n in first:
            later = [k for k in spoken if k > n]
            end = first[later[0]] - 0.06 if later else meta["duration"] + 0.35
        else:
            end = t + float(s["seconds"])
        out.append((round(t, 3), round(max(end, t + 0.3), 3)))
        t = out[-1][1]
    return out
