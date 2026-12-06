"""Video işlemleri (ffmpeg)."""
from __future__ import annotations

from pathlib import Path

from ..tools import output_for
from ..jobs import per_file
from .ffmpeg import codecs, duration_of, ffmpeg, probe
from .registry import Action

X264 = ["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p"]
AAC = ["-c:a", "aac", "-b:a", "192k"]


def convert(src: Path, ext: str, job, progress) -> Path:
    info = probe(src)
    dur = duration_of(info)
    v, a = codecs(info)
    out = output_for(src, ext)
    mp4_like = ext in (".mp4", ".mov", ".m4v")

    # mümkünse yeniden kodlamadan kapsayıcı değiştir (çok hızlı)
    copy_ok = (
        (mp4_like and v in ("h264", "hevc", "av1") and a in ("aac", "mp3", "", "alac", "ac3"))
        or (ext == ".mkv")
        or (ext == ".webm" and v in ("vp8", "vp9", "av1") and a in ("opus", "vorbis", ""))
    )
    if copy_ok:
        args = ["-map", "0:v:0?", "-map", "0:a?", "-c", "copy"]
        if mp4_like:
            args += ["-movflags", "+faststart"]
            if v == "hevc":
                args += ["-tag:v", "hvc1"]
        try:
            return ffmpeg(src, out, args, job, progress, duration=dur)
        except RuntimeError:
            out = output_for(src, ext)  # kopyalama olmadıysa yeniden kodla

    if mp4_like or ext == ".mkv":
        args = ["-map", "0:v:0?", "-map", "0:a?", *X264, *AAC]
        if mp4_like:
            args += ["-movflags", "+faststart"]
    elif ext == ".webm":
        args = ["-c:v", "libvpx-vp9", "-crf", "32", "-b:v", "0", "-deadline", "good",
                "-cpu-used", "4", "-row-mt", "1", "-c:a", "libopus", "-b:a", "128k"]
    elif ext == ".avi":
        args = ["-c:v", "mpeg4", "-q:v", "3", "-c:a", "libmp3lame", "-b:a", "192k"]
    elif ext == ".wmv":
        args = ["-c:v", "wmv2", "-b:v", "4M", "-c:a", "wmav2", "-b:a", "192k"]
    else:
        args = [*X264, *AAC]
    return ffmpeg(src, out, args, job, progress, duration=dur)


def extract_audio(src: Path, ext: str, job, progress) -> Path:
    out = output_for(src, ext)
    if ext == ".mp3":
        args = ["-vn", "-c:a", "libmp3lame", "-q:a", "0"]
    elif ext == ".wav":
        args = ["-vn", "-c:a", "pcm_s16le"]
    else:  # .m4a
        args = ["-vn", "-c:a", "aac", "-b:a", "256k"]
    return ffmpeg(src, out, args, job, progress)


def to_gif(src: Path, width: int, fps: int, job, progress) -> Path:
    out = output_for(src, ".gif")
    vf = (f"fps={fps},scale={width}:-1:flags=lanczos,split[a][b];"
          f"[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=5")
    return ffmpeg(src, out, ["-vf", vf, "-loop", "0"], job, progress)


def compress(src: Path, height: int | None, crf: int, job, progress) -> Path:
    out = output_for(src, ".mp4", f"{height}p" if height else "kucuk")
    args = ["-map", "0:v:0?", "-map", "0:a?", "-c:v", "libx264", "-preset", "medium",
            "-crf", str(crf), "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
            "-movflags", "+faststart"]
    if height:
        args[4:4] = ["-vf", f"scale=-2:'min({height},ih)'"]
    return ffmpeg(src, out, args, job, progress)


def mute(src: Path, job, progress) -> Path:
    out = output_for(src, src.suffix.lower(), "sessiz")
    return ffmpeg(src, out, ["-map", "0:v", "-c", "copy", "-an"], job, progress)


def frame(src: Path, where: str, job, progress) -> Path:
    dur = duration_of(probe(src))
    t = 0.0 if where == "first" else (dur / 2 if where == "middle" else max(0.0, dur - 0.5))
    out = output_for(src, ".png", {"first": "ilk_kare", "middle": "orta_kare"}.get(where, "son_kare"))
    return ffmpeg(src, out, ["-frames:v", "1", "-update", "1"], job, progress,
                  in_args=["-ss", f"{t:.3f}"], duration=1)


def thumbnails(src: Path, count: int, job, progress) -> list[Path]:
    """Videodan eşit aralıklı kareler alır ve bir klasöre koyar."""
    from ..tools import unique_path

    dur = duration_of(probe(src))
    folder = unique_path(src.with_name(src.stem + "_kareler"))
    folder.mkdir()
    outs = []
    for i in range(count):
        t = dur * (i + 0.5) / count
        out = folder / f"{src.stem}_{i + 1:02d}.jpg"
        ffmpeg(src, out, ["-frames:v", "1", "-q:v", "2", "-update", "1"], job,
               lambda _p, i=i: progress((i + 1) / count), in_args=["-ss", f"{t:.3f}"], duration=1)
        outs.append(out)
    return [folder]


def build(ctx, svc) -> list[Action]:
    files = ctx.files
    src_exts = {f.suffix.lower() for f in files}

    def w(fn):
        return per_file(files, fn)

    conv = [
        Action(label, work=w(lambda s, j, p, e=ext: convert(s, e, j, p)), title=f"{label} formatına dönüştür")
        for label, ext in [("MP4", ".mp4"), ("MKV", ".mkv"), ("WEBM", ".webm"), ("MOV", ".mov"),
                           ("AVI", ".avi"), ("WMV", ".wmv")]
        if src_exts != {ext}
    ]
    audio = [
        Action("MP3", work=w(lambda s, j, p: extract_audio(s, ".mp3", j, p)), title="Sesi MP3 olarak çıkar"),
        Action("WAV", work=w(lambda s, j, p: extract_audio(s, ".wav", j, p)), title="Sesi WAV olarak çıkar"),
        Action("M4A", work=w(lambda s, j, p: extract_audio(s, ".m4a", j, p)), title="Sesi M4A olarak çıkar"),
    ]
    gif = [
        Action("480px\n12fps", work=w(lambda s, j, p: to_gif(s, 480, 12, j, p)), title="GIF 480px"),
        Action("320px\n10fps", work=w(lambda s, j, p: to_gif(s, 320, 10, j, p)), title="GIF 320px"),
        Action("720px\n15fps", work=w(lambda s, j, p: to_gif(s, 720, 15, j, p)), title="GIF 720px"),
    ]
    comp = [
        Action("Aynı boyut", work=w(lambda s, j, p: compress(s, None, 28, j, p)), title="Videoyu sıkıştır"),
        Action("1080p", work=w(lambda s, j, p: compress(s, 1080, 26, j, p)), title="1080p sıkıştır"),
        Action("720p", work=w(lambda s, j, p: compress(s, 720, 26, j, p)), title="720p sıkıştır"),
        Action("480p", work=w(lambda s, j, p: compress(s, 480, 28, j, p)), title="480p sıkıştır"),
    ]
    frames = [
        Action("İlk kare", work=w(lambda s, j, p: frame(s, "first", j, p)), title="İlk kareyi kaydet"),
        Action("Orta kare", work=w(lambda s, j, p: frame(s, "middle", j, p)), title="Orta kareyi kaydet"),
        Action("Son kare", work=w(lambda s, j, p: frame(s, "last", j, p)), title="Son kareyi kaydet"),
        Action("12 kare", work=w(lambda s, j, p: thumbnails(s, 12, j, p)), title="12 kare çıkar"),
    ]
    return [
        Action("Dönüştür", "🔄", children=conv, hint="Format seç"),
        Action("Sesi çıkar", "🎵", children=audio, hint="Videodan ses"),
        Action("GIF yap", "🎞️", children=gif, hint="Animasyonlu GIF"),
        Action("Sıkıştır", "🗜️", children=comp, hint="H.264 ile küçült"),
        Action("Kare al", "🖼️", children=frames, hint="Resim olarak kaydet"),
        Action("Sesi kaldır", "🔇", work=w(mute), title="Sesi kaldır"),
    ]
