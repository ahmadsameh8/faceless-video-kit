"""Small FFmpeg helpers. Uses the FFmpeg that pip installs, so nothing else is needed."""
from __future__ import annotations

import re
import shutil
import subprocess


def exe() -> str:
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        found = shutil.which("ffmpeg")
        if not found:
            raise SystemExit("FFmpeg not found. Run: pip install -r requirements.txt")
        return found


def run(args: list[str]) -> str:
    """Run FFmpeg and return its log. Raises with the last lines if it fails."""
    p = subprocess.run([exe(), "-hide_banner", "-nostdin", *args], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    log = p.stderr.decode("utf-8", "replace")
    if p.returncode:
        raise RuntimeError("FFmpeg failed:\n" + "\n".join(log.splitlines()[-8:]))
    return log


def probe(path) -> dict:
    """Read duration, size and fps from FFmpeg's own log (no ffprobe needed)."""
    p = subprocess.run([exe(), "-hide_banner", "-nostdin", "-i", str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    log = p.stderr.decode("utf-8", "replace")
    out = {"duration": 0.0, "width": 0, "height": 0, "fps": 0.0, "audio": "Audio:" in log, "log": log}
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", log)
    if m:
        out["duration"] = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])
    m = re.search(r"Video:.*?(\d{2,5})x(\d{2,5})", log)
    if m:
        out["width"], out["height"] = int(m[1]), int(m[2])
    if re.search(r"rotation of -?90", log):  # phone videos are stored sideways
        out["width"], out["height"] = out["height"], out["width"]
    m = re.search(r"([\d.]+) fps", log)
    if m:
        out["fps"] = float(m[1])
    return out
