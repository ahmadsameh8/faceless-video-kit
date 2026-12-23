"""Sound effects made from scratch (no licences to track) and the final mix at -14 LUFS."""
from __future__ import annotations

import array
import json
import math
import random
import re
import wave
from pathlib import Path

from . import ff

SR = 48000
MUSIC = Path(__file__).resolve().parent.parent / "music"


def _pop() -> tuple[list[float], float]:
    n = int(SR * 0.11)
    return [math.sin(2 * math.pi * (420 + 500 * i / n) * i / SR) * math.exp(-i / (SR * 0.022)) * min(1, i / 90) for i in range(n)], 0.004


def _noise(sec: float, peak: float, smooth: float) -> tuple[list[float], float]:
    rnd, n, y, out = random.Random(7), int(SR * sec), 0.0, []
    for i in range(n):
        p = i / n
        env = (p / peak) ** 2 if p < peak else ((1 - p) / (1 - peak)) ** 2
        y += (rnd.uniform(-1, 1) - y) * smooth
        out.append(y * env)
    top = max(abs(v) for v in out)
    return [v / top for v in out], sec * peak


def effects(events: list[tuple[float, str]], duration: float, out: Path) -> None:
    """Place each effect so its loudest point, not its first sample, lands on the event."""
    bank = {"pop": (*_pop(), 0.30), "whoosh": (*_noise(0.34, 0.45, 0.10), 0.22), "scratch": (*_noise(0.26, 0.25, 0.65), 0.16)}
    buf = [0.0] * int(SR * duration)
    for t, name in events:
        wav, peak, gain = bank[name]
        at = int((t - peak) * SR)
        for i, v in enumerate(wav):
            if 0 <= at + i < len(buf):
                buf[at + i] += v * gain
    pcm = array.array("h", (int(max(-1.0, min(1.0, v)) * 32767) for v in buf))
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def mix(b: dict, events: list, duration: float) -> Path:
    out = b["out"]
    effects(events, duration, out / "effects.wav")
    inputs, chains, names = ["-i", str(out / "effects.wav")], ["[0:a]anull[fx]"], ["[fx]"]
    has_voice, music = any(s.get("say") for s in b["scenes"]), b.get("music")
    whole = f"apad=whole_dur={duration:.3f},atrim=0:{duration:.3f}"  # every branch gets the same finite length
    if has_voice:
        inputs += ["-i", str(out / "voice.wav")]
        chains.append(f"[1:a]{whole}" + (",asplit=2[v][key]" if music else "[v]"))
        names.append("[v]")
    if music:
        track = next((p for p in (b["project"] / music, MUSIC / music) if p.exists()), None)
        if not track:
            raise SystemExit(f"Music file not found: {music} (looked in the project and in music/)")
        inputs += ["-stream_loop", "-1", "-i", str(track)]
        n = 2 if has_voice else 1
        db = b.get("music_db", -20)
        # The music dips by itself whenever the voice speaks.
        chains.append(f"[{n}:a]atrim=0:{duration:.3f},volume={db}dB[m0]" + (";[m0][key]sidechaincompress=threshold=0.03:ratio=4:attack=20:release=300[m]" if has_voice else ";[m0]anull[m]"))
        names.append("[m]")
    base = ";".join(chains) + ";" + "".join(names) + f"amix=inputs={len(names)}:duration=longest:normalize=0,atrim=0:{duration:.3f}"
    loud = "loudnorm=I=-14:TP=-1.5:LRA=11"
    log = ff.run([*inputs, "-filter_complex", f"{base},{loud}:print_format=json[a]", "-map", "[a]", "-f", "null", "-"])
    m = json.loads(re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", log)[-1])
    measured = ""
    if "inf" not in m["input_i"]:
        measured = f":measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}"
    dst = out / "mix.wav"
    ff.run(["-y", *inputs, "-filter_complex", f"{base},{loud}{measured},aresample=48000[a]", "-map", "[a]", "-ac", "2", "-c:a", "pcm_s16le", str(dst)])
    return dst
