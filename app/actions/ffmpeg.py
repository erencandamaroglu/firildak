"""ffmpeg/ffprobe çalıştırma, ilerleme takibi."""
from __future__ import annotations

import json
import subprocess
import threading
from collections import deque
from pathlib import Path
from typing import Callable

from ..jobs import Cancelled, Job
from ..tools import ffprobe_path, popen, require_ffmpeg, run


def probe(src: Path) -> dict:
    exe = ffprobe_path()
    if not exe:
        return {}
    r = run([exe, "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(src)])
    try:
        return json.loads(r.stdout.decode("utf-8", "replace") or "{}")
    except json.JSONDecodeError:
        return {}


def duration_of(info: dict) -> float:
    try:
        return float(info.get("format", {}).get("duration") or 0)
    except (TypeError, ValueError):
        return 0.0


def codecs(info: dict) -> tuple[str, str]:
    v = a = ""
    for s in info.get("streams", []):
        if s.get("codec_type") == "video" and not v and not s.get("disposition", {}).get("attached_pic"):
            v = s.get("codec_name", "")
        elif s.get("codec_type") == "audio" and not a:
            a = s.get("codec_name", "")
    return v, a


def ffmpeg(
    src: Path,
    out: Path,
    out_args: list[str],
    job: Job,
    progress: Callable[[float], None],
    in_args: list[str] | None = None,
    duration: float | None = None,
) -> Path:
    """ffmpeg'i çalıştırır; hata/iptal durumunda yarım çıktıyı siler."""
    exe = require_ffmpeg()
    if duration is None:
        duration = duration_of(probe(src))
    cmd = [exe, "-hide_banner", "-nostdin", "-y", *(in_args or []), "-i", str(src),
           *out_args, "-progress", "pipe:1", "-nostats", str(out)]
    proc = popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    tail: deque[str] = deque(maxlen=15)

    def read_err() -> None:
        assert proc.stderr
        for line in iter(proc.stderr.readline, b""):
            tail.append(line.decode("utf-8", "replace").rstrip())

    t = threading.Thread(target=read_err, daemon=True)
    t.start()
    try:
        assert proc.stdout
        for raw in iter(proc.stdout.readline, b""):
            if job.cancelled:
                raise Cancelled()
            line = raw.decode("ascii", "ignore").strip()
            if line.startswith("out_time_us=") and duration > 0:
                try:
                    us = int(line.split("=", 1)[1])
                    progress(us / 1e6 / duration)
                except ValueError:
                    pass
        proc.wait()
    except BaseException:
        proc.kill()
        proc.wait()
        out.unlink(missing_ok=True)
        raise
    t.join(1)
    if proc.returncode != 0:
        out.unlink(missing_ok=True)
        msg = "\n".join(l for l in tail if l)[-600:]
        raise RuntimeError(f"ffmpeg hata verdi:\n{msg}")
    return out


# çıktı uzantısına göre ses kodlayıcı ayarları
AUDIO_CODECS: dict[str, list[str]] = {
    ".mp3": ["-c:a", "libmp3lame", "-b:a", "320k"],
    ".wav": ["-c:a", "pcm_s16le"],
    ".flac": ["-c:a", "flac"],
    ".ogg": ["-c:a", "libvorbis", "-q:a", "6"],
    ".m4a": ["-c:a", "aac", "-b:a", "256k"],
    ".aac": ["-c:a", "aac", "-b:a", "256k", "-f", "adts"],
    ".opus": ["-c:a", "libopus", "-b:a", "160k"],
    ".m4r": ["-c:a", "aac", "-b:a", "256k", "-f", "ipod"],
    ".wma": ["-c:a", "wmav2", "-b:a", "192k"],
    ".aiff": ["-c:a", "pcm_s16be"],
    ".aif": ["-c:a", "pcm_s16be"],
}


def audio_codec_args(ext: str) -> list[str]:
    return list(AUDIO_CODECS.get(ext.lower(), ["-c:a", "libmp3lame", "-b:a", "320k"]))
