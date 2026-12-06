"""URL'den video/ses indirme (yt-dlp)."""
from __future__ import annotations

import logging
import re
import shutil
import time
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

from ..config import config
from ..jobs import Cancelled, Job, JobResult
from ..tools import ffmpeg_path
from .registry import Action

log = logging.getLogger(__name__)


class _Logger:
    def debug(self, msg):
        if not msg.startswith("[debug]"):
            log.debug(msg)

    def info(self, msg):
        log.debug(msg)

    def warning(self, msg):
        log.warning(msg)

    def error(self, msg):
        log.error(msg)


def _fmt_bytes(n: float | None) -> str:
    if not n:
        return "?"
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.1f} {unit}" if unit != "B" else f"{int(n)} B"
        n /= 1024
    return f"{n:.1f} TB"


def _clean_err(e: Exception) -> str:
    msg = re.sub(r"\x1b\[[0-9;]*m", "", str(e))
    msg = msg.replace("ERROR: ", "")
    low = msg.lower()
    if "login" in low or "cookies" in low or "sign in" in low or "private" in low:
        msg += ("\n\nBu içerik giriş gerektiriyor olabilir. Ayarlar → 'Çerezleri tarayıcıdan al' "
                "seçeneğinden giriş yaptığınız tarayıcıyı seçin.")
    return msg[:700]


def download(url: str, mode: str, job: Job) -> JobResult:
    from yt_dlp import YoutubeDL
    from yt_dlp.utils import DownloadCancelled, DownloadError

    out_dir = Path(config.get("download_dir"))
    out_dir.mkdir(parents=True, exist_ok=True)

    def hook(d: dict) -> None:
        if job.cancelled:
            raise DownloadCancelled("İptal edildi")
        if d.get("status") == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate")
            done = d.get("downloaded_bytes") or 0
            if total:
                job.progress = done / total
                job.progressChanged.emit(job.progress)
            speed = d.get("speed")
            eta = d.get("eta")
            parts = [f"{_fmt_bytes(done)} / {_fmt_bytes(total)}"]
            if speed:
                parts.append(f"{_fmt_bytes(speed)}/s")
            if eta:
                parts.append(f"{int(eta) // 60}:{int(eta) % 60:02d} kaldı")
            job.set_status(" · ".join(parts))
        elif d.get("status") == "finished":
            job.set_status("İşleniyor…")

    def pp_hook(d: dict) -> None:
        if job.cancelled:
            raise DownloadCancelled("İptal edildi")
        if d.get("status") == "started":
            names = {"FFmpegExtractAudio": "Ses dönüştürülüyor…", "Merger": "Birleştiriliyor…",
                     "FFmpegMerger": "Birleştiriliyor…", "EmbedThumbnail": "Kapak ekleniyor…"}
            job.set_status(names.get(d.get("postprocessor", ""), "İşleniyor…"))

    opts: dict = {
        "outtmpl": str(out_dir / "%(title).120B [%(id)s].%(ext)s"),
        "noplaylist": True,
        "windowsfilenames": True,
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "logger": _Logger(),
        "progress_hooks": [hook],
        "postprocessor_hooks": [pp_hook],
        "concurrent_fragment_downloads": 4,
        "retries": 5,
        "updatetime": False,  # dosya tarihi = indirme zamanı
    }
    runtimes = {name: {} for name in ("deno", "node", "bun") if shutil.which(name)}
    if runtimes:  # YouTube'da tüm formatlar için JS çalışma ortamı gerekir
        opts["js_runtimes"] = runtimes
    ff = ffmpeg_path()
    if ff:
        opts["ffmpeg_location"] = str(Path(ff).parent)
    browser = (config.get("cookies_browser") or "").strip()
    if browser:
        opts["cookiesfrombrowser"] = (browser,)

    if mode == "best":
        opts.update(format="bv*+ba/b", merge_output_format="mp4")
    elif mode in ("1080", "720", "480"):
        opts.update(
            format=f"bv*[height<={mode}]+ba/b[height<={mode}]/bv*+ba/b",
            format_sort=[f"res:{mode}", "vcodec:h264", "acodec:aac"],
            merge_output_format="mp4",
        )
    elif mode == "compat":
        # her oynatıcıda açılan H.264 + AAC MP4
        opts.update(format="bv*[vcodec^=avc1]+ba[ext=m4a]/b[ext=mp4]/bv*+ba/b",
                    merge_output_format="mp4")
    elif mode == "mp3":
        opts.update(
            format="ba/b",
            writethumbnail=True,
            postprocessors=[
                {"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "320"},
                {"key": "FFmpegMetadata", "add_metadata": True},
                {"key": "EmbedThumbnail", "already_have_thumbnail": False},
            ],
        )
    elif mode == "m4a":
        opts.update(format="ba[ext=m4a]/ba/b", postprocessors=[
            {"key": "FFmpegExtractAudio", "preferredcodec": "m4a"},
            {"key": "FFmpegMetadata", "add_metadata": True},
        ])
    elif mode == "thumb":
        opts.update(skip_download=True, writethumbnail=True, postprocessors=[
            {"key": "FFmpegThumbnailsConvertor", "format": "jpg", "when": "before_dl"},
        ])
    elif mode == "playlist_mp3":
        opts.update(noplaylist=False, format="ba/b",
                    outtmpl=str(out_dir / "%(playlist_title|Liste).80B" / "%(playlist_index)03d - %(title).100B.%(ext)s"),
                    postprocessors=[
                        {"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "320"},
                        {"key": "FFmpegMetadata", "add_metadata": True},
                    ])
    elif mode == "playlist_video":
        opts.update(noplaylist=False, format="bv*[height<=1080]+ba/b", merge_output_format="mp4",
                    outtmpl=str(out_dir / "%(playlist_title|Liste).80B" / "%(playlist_index)03d - %(title).100B.%(ext)s"))

    job.set_status("Bilgi alınıyor…")
    start = time.time()
    try:
        with YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
    except DownloadCancelled:
        raise Cancelled()
    except DownloadError as e:
        if job.cancelled:
            raise Cancelled()
        raise RuntimeError(_clean_err(e)) from None

    paths: list[Path] = []
    entries = (info or {}).get("entries") or [info or {}]
    for ent in entries:
        if not ent:
            continue
        if mode != "thumb":
            for rd in ent.get("requested_downloads") or []:
                fp = rd.get("filepath")
                if fp and Path(fp).exists():
                    paths.append(Path(fp))
        for th in ent.get("thumbnails") or []:
            fp = th.get("filepath")
            if mode == "thumb" and fp and Path(fp).exists():
                paths.append(Path(fp))
    if not paths:  # son çare: bu indirmede oluşturulan dosyalar
        paths = sorted(
            (p for p in out_dir.rglob("*") if p.is_file() and p.stat().st_ctime >= start - 1
             and not p.suffix.lower() in (".part", ".ytdl")),
            key=lambda p: p.stat().st_ctime,
        )
    if mode.startswith("playlist") and paths:
        paths = [paths[0].parent]
    title = (info or {}).get("title") or ""
    return JobResult(paths=paths, message=title)


def clean_url(url: str) -> str:
    """Takip parametrelerini (utm_*, fbclid, si, igsh…) temizler."""
    p = urlparse(url)
    drop = re.compile(r"^(utm_.*|fbclid|gclid|igsh|igshid|si|feature|ref_src|ref_url|mibextid)$", re.I)
    q = {k: v for k, v in parse_qs(p.query, keep_blank_values=True).items() if not drop.match(k)}
    return urlunparse(p._replace(query=urlencode(q, doseq=True)))


def build(ctx, svc) -> list[Action]:
    url = ctx.url
    pid, name, _icon = ctx.platform
    short = name

    def dl(mode: str, title: str) -> Action:
        return Action(title, work=lambda j, m=mode: download(url, m, j), title=f"{short}: {title}")

    def mk(mode, label, icon, title):
        a = dl(mode, title)
        a.label, a.icon = label, icon
        return a

    quality = [
        dl("best", "En iyi"),
        dl("1080", "1080p"),
        dl("720", "720p"),
        dl("480", "480p"),
        dl("compat", "Uyumlu\nMP4"),
    ]
    audio = [dl("mp3", "MP3 320"), dl("m4a", "M4A")]

    items = [
        mk("best", "Video indir", "⬇️", "Video (en iyi)"),
        Action("Kalite seç", "🎚️", children=quality, hint="Video kalitesi"),
        mk("mp3", "MP3 indir", "🎵", "MP3 320"),
        Action("Ses", "🎧", children=audio, hint="Sadece ses"),
        mk("thumb", "Kapak resmi", "🖼️", "Kapak resmi"),
    ]
    q = parse_qs(urlparse(url).query)
    if pid in ("youtube", "soundcloud") and ("list" in q or "/playlist" in url or "/sets/" in url):
        items.append(Action("Listeyi indir", "📃", children=[
            dl("playlist_video", "Tümü\nvideo"), dl("playlist_mp3", "Tümü\nMP3")],
            hint="Çalma listesinin tamamı"))
    items += [
        Action("QR kod", "🔳", instant=lambda: svc.show_qr(url), hint="Bağlantının QR kodu"),
        Action("Temiz link", "🧼", instant=lambda: (svc.set_clipboard(clean_url(url)),
                                                   svc.notify("Link temizlendi", "Takip parametreleri silindi, panoya kopyalandı.")),
               hint="Takip parametrelerini sil"),
    ]
    return items
