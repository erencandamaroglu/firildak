"""Ses işlemleri (ffmpeg)."""
from __future__ import annotations

from pathlib import Path

from ..jobs import per_file
from ..tools import output_for
from .ffmpeg import audio_codec_args, duration_of, ffmpeg, probe
from .registry import Action


def convert(src: Path, ext: str, job, progress, bitrate: str | None = None) -> Path:
    out = output_for(src, ext, bitrate or "")
    args = ["-vn", "-map_metadata", "0", *audio_codec_args(ext)]
    if bitrate:
        args[args.index("-b:a") + 1] = bitrate
    return ffmpeg(src, out, args, job, progress)


def normalize(src: Path, job, progress) -> Path:
    ext = src.suffix.lower()
    out = output_for(src, ext, "normal")
    args = ["-vn", "-map_metadata", "0", "-af", "loudnorm=I=-14:TP=-1.0:LRA=11",
            *audio_codec_args(ext)]
    return ffmpeg(src, out, args, job, progress)


def ringtone(src: Path, ext: str, job, progress) -> Path:
    out = output_for(src, ext, "zil")
    args = ["-vn", "-t", "30", "-af", "afade=t=out:st=27:d=3", *audio_codec_args(ext)]
    return ffmpeg(src, out, args, job, progress, duration=30)


def speed(src: Path, factor: float, job, progress) -> Path:
    ext = src.suffix.lower()
    out = output_for(src, ext, f"x{factor:g}")
    dur = duration_of(probe(src)) / factor
    args = ["-vn", "-af", f"atempo={factor}", *audio_codec_args(ext)]
    return ffmpeg(src, out, args, job, progress, duration=dur)


def build(ctx, svc) -> list[Action]:
    files = ctx.files
    src_exts = {f.suffix.lower() for f in files}

    def w(fn):
        return per_file(files, fn)

    fmts = [("MP3 320", ".mp3", "320k"), ("MP3 192", ".mp3", "192k"), ("MP3 128", ".mp3", "128k"),
            ("WAV", ".wav", None), ("FLAC", ".flac", None), ("M4A", ".m4a", None),
            ("OGG", ".ogg", None), ("OPUS", ".opus", None), ("AAC", ".aac", None)]
    conv = []
    for label, ext, br in fmts:
        if br is None and src_exts == {ext}:
            continue
        conv.append(Action(label, work=w(lambda s, j, p, e=ext, b=br: convert(s, e, j, p, b)),
                           title=f"{label} formatına dönüştür"))

    tools = [
        Action("Ses seviyesi\neşitle", "🔊", work=w(normalize), title="Ses seviyesini normalleştir"),
        Action("Zil sesi\n(iPhone)", "📱", work=w(lambda s, j, p: ringtone(s, ".m4r", j, p)),
               title="iPhone zil sesi (30 sn)"),
        Action("Zil sesi\n(MP3)", "🔔", work=w(lambda s, j, p: ringtone(s, ".mp3", j, p)),
               title="Zil sesi MP3 (30 sn)"),
        Action("Hızlandır\n×1.25", "⏩", work=w(lambda s, j, p: speed(s, 1.25, j, p)), title="×1.25 hız"),
        Action("Yavaşlat\n×0.8", "⏪", work=w(lambda s, j, p: speed(s, 0.8, j, p)), title="×0.8 hız"),
    ]
    return [
        Action("Dönüştür", "🔄", children=conv, hint="Format seç"),
        Action("MP3", "🎵", work=w(lambda s, j, p: convert(s, ".mp3", j, p, "320k")),
               title="MP3 320 kbps") if src_exts != {".mp3"} else
        Action("WAV", "🎵", work=w(lambda s, j, p: convert(s, ".wav", j, p)), title="WAV'a dönüştür"),
        Action("Araçlar", "🛠️", children=tools, hint="Ses araçları"),
    ]
