"""Bağlantıdan video/ses indirme (yt-dlp)."""
from __future__ import annotations

import logging
import re
import shutil
import time
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

from ..araclar import ffmpeg_gerekli, ffmpeg_yolu
from ..ayarlar import ayarlar
from ..ceviri import _t
from ..isler import Gorev, GorevSonucu, Iptal
from .menu import Eylem

log = logging.getLogger(__name__)

LISTE_SABLONU = "%(playlist_title|Liste).80B"


class _Gunluk:
    """yt-dlp günlük nesnesi; yöntem adları yt-dlp'nin beklediği gibidir."""

    def debug(self, msg):
        if not msg.startswith("[debug]"):
            log.debug(msg)

    def info(self, msg):
        log.debug(msg)

    def warning(self, msg):
        log.warning(msg)

    def error(self, msg):
        log.error(msg)


def _bayt_bicimi(sayi: float | None) -> str:
    if not sayi:
        return "?"
    for birim in ("B", "KB", "MB", "GB"):
        if sayi < 1024:
            return f"{sayi:.1f} {birim}" if birim != "B" else f"{int(sayi)} B"
        sayi /= 1024
    return f"{sayi:.1f} TB"


def _hata_temizle(hata: Exception) -> str:
    mesaj = re.sub(r"\x1b\[[0-9;]*m", "", str(hata))
    mesaj = mesaj.replace("ERROR: ", "")
    kucuk = mesaj.lower()
    if "login" in kucuk or "cookies" in kucuk or "sign in" in kucuk or "private" in kucuk:
        mesaj += "\n\n" + _t("Bu içerik giriş gerektiriyor olabilir. Ayarlar → 'Çerezleri tarayıcıdan al' "
                             "seçeneğinden giriş yaptığınız tarayıcıyı seçin.")
    return mesaj[:700]


# ffmpeg olmadan çalışamayan kipler (videolar ffmpeg yoksa tek dosyalık biçime düşer)
FFMPEG_GEREKEN_KIPLER = {"mp3", "m4a", "kapak", "liste_mp3"}


def indir(baglanti: str, kip: str, gorev: Gorev) -> GorevSonucu:
    """kip: en_iyi | 1080 | 720 | 480 | uyumlu | mp3 | m4a | kapak | liste_mp3 | liste_video"""
    from yt_dlp import YoutubeDL
    from yt_dlp.utils import DownloadCancelled, DownloadError

    if kip in FFMPEG_GEREKEN_KIPLER:
        ffmpeg_gerekli()  # yt-dlp'nin İngilizce hatası yerine indirmeden önce anlaşılır uyarı
    cikti_klasoru = Path(ayarlar.al("download_dir"))
    cikti_klasoru.mkdir(parents=True, exist_ok=True)

    def ilerleme_kancasi(d: dict) -> None:
        if gorev.iptal_istendi:
            raise DownloadCancelled(_t("İptal edildi"))
        if d.get("status") == "downloading":
            toplam = d.get("total_bytes") or d.get("total_bytes_estimate")
            inen = d.get("downloaded_bytes") or 0
            if toplam:
                gorev.ilerleme = inen / toplam
                gorev.ilerleme_degisti.emit(gorev.ilerleme)
            hiz = d.get("speed")
            kalan = d.get("eta")
            parcalar = [f"{_bayt_bicimi(inen)} / {_bayt_bicimi(toplam)}"]
            if hiz:
                parcalar.append(f"{_bayt_bicimi(hiz)}/s")
            if kalan:
                parcalar.append(_t("{sure} kaldı", sure=f"{int(kalan) // 60}:{int(kalan) % 60:02d}"))
            gorev.durum_ata(" · ".join(parcalar))
        elif d.get("status") == "finished":
            gorev.durum_ata(_t("İşleniyor…"))

    def son_islem_kancasi(d: dict) -> None:
        if gorev.iptal_istendi:
            raise DownloadCancelled(_t("İptal edildi"))
        if d.get("status") == "started":
            adlar = {"FFmpegExtractAudio": _t("Ses dönüştürülüyor…"), "Merger": _t("Birleştiriliyor…"),
                     "FFmpegMerger": _t("Birleştiriliyor…"), "EmbedThumbnail": _t("Kapak ekleniyor…")}
            gorev.durum_ata(adlar.get(d.get("postprocessor", ""), _t("İşleniyor…")))

    # yt-dlp seçenek anahtarları kütüphanenin adlarıdır
    secenekler: dict = {
        "outtmpl": str(cikti_klasoru / "%(title).120B [%(id)s].%(ext)s"),
        "noplaylist": True,
        "windowsfilenames": True,
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "logger": _Gunluk(),
        "progress_hooks": [ilerleme_kancasi],
        "postprocessor_hooks": [son_islem_kancasi],
        "concurrent_fragment_downloads": 4,
        "retries": 5,
        "updatetime": False,  # dosya tarihi = indirme zamanı
    }
    calisma_ortamlari = {ad: {} for ad in ("deno", "node", "bun") if shutil.which(ad)}
    if calisma_ortamlari:  # YouTube'da tüm formatlar için JS çalışma ortamı gerekir
        secenekler["js_runtimes"] = calisma_ortamlari
    ffmpeg = ffmpeg_yolu()
    if ffmpeg:
        secenekler["ffmpeg_location"] = str(Path(ffmpeg).parent)
    tarayici = (ayarlar.al("cookies_browser") or "").strip()
    if tarayici:
        secenekler["cookiesfrombrowser"] = (tarayici,)

    liste_sablonu = str(cikti_klasoru / LISTE_SABLONU / "%(playlist_index)03d - %(title).100B.%(ext)s")
    if kip == "en_iyi":
        secenekler.update(format="bv*+ba/b", merge_output_format="mp4")
    elif kip in ("1080", "720", "480"):
        secenekler.update(
            format=f"bv*[height<={kip}]+ba/b[height<={kip}]/bv*+ba/b",
            format_sort=[f"res:{kip}", "vcodec:h264", "acodec:aac"],
            merge_output_format="mp4",
        )
    elif kip == "uyumlu":
        # her oynatıcıda açılan H.264 + AAC MP4
        secenekler.update(format="bv*[vcodec^=avc1]+ba[ext=m4a]/b[ext=mp4]/bv*+ba/b",
                          merge_output_format="mp4")
    elif kip == "mp3":
        secenekler.update(
            format="ba/b",
            writethumbnail=True,
            postprocessors=[
                {"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "320"},
                {"key": "FFmpegMetadata", "add_metadata": True},
                {"key": "EmbedThumbnail", "already_have_thumbnail": False},
            ],
        )
    elif kip == "m4a":
        secenekler.update(format="ba[ext=m4a]/ba/b", postprocessors=[
            {"key": "FFmpegExtractAudio", "preferredcodec": "m4a"},
            {"key": "FFmpegMetadata", "add_metadata": True},
        ])
    elif kip == "kapak":
        secenekler.update(skip_download=True, writethumbnail=True, postprocessors=[
            {"key": "FFmpegThumbnailsConvertor", "format": "jpg", "when": "before_dl"},
        ])
    elif kip == "liste_mp3":
        secenekler.update(noplaylist=False, format="ba/b", outtmpl=liste_sablonu, postprocessors=[
            {"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "320"},
            {"key": "FFmpegMetadata", "add_metadata": True},
        ])
    elif kip == "liste_video":
        secenekler.update(noplaylist=False, format="bv*[height<=1080]+ba/b", merge_output_format="mp4",
                          outtmpl=liste_sablonu)

    gorev.durum_ata(_t("Bilgi alınıyor…"))
    baslangic = time.time()
    try:
        with YoutubeDL(secenekler) as ydl:
            bilgi = ydl.extract_info(baglanti, download=True)
    except DownloadCancelled:
        raise Iptal()
    except DownloadError as hata:
        if gorev.iptal_istendi:
            raise Iptal()
        raise RuntimeError(_hata_temizle(hata)) from None

    yollar: list[Path] = []
    kayitlar = (bilgi or {}).get("entries") or [bilgi or {}]
    for kayit in kayitlar:
        if not kayit:
            continue
        if kip != "kapak":
            for istek in kayit.get("requested_downloads") or []:
                dosya = istek.get("filepath")
                if dosya and Path(dosya).exists():
                    yollar.append(Path(dosya))
        for kapak in kayit.get("thumbnails") or []:
            dosya = kapak.get("filepath")
            if kip == "kapak" and dosya and Path(dosya).exists():
                yollar.append(Path(dosya))
    if not yollar:  # son çare: bu indirmede oluşturulan dosyalar
        yollar = sorted(
            (y for y in cikti_klasoru.rglob("*") if y.is_file() and y.stat().st_ctime >= baslangic - 1
             and y.suffix.lower() not in (".part", ".ytdl")),
            key=lambda y: y.stat().st_ctime,
        )
    if kip.startswith("liste") and yollar:
        yollar = [yollar[0].parent]
    baslik = (bilgi or {}).get("title") or ""
    return GorevSonucu(yollar=yollar, mesaj=baslik)


def baglantiyi_temizle(baglanti: str) -> str:
    """Takip parametrelerini (utm_*, fbclid, si, igsh…) temizler."""
    parca = urlparse(baglanti)
    atilacak = re.compile(r"^(utm_.*|fbclid|gclid|igsh|igshid|si|feature|ref_src|ref_url|mibextid)$", re.I)
    sorgu = {k: v for k, v in parse_qs(parca.query, keep_blank_values=True).items() if not atilacak.match(k)}
    return urlunparse(parca._replace(query=urlencode(sorgu, doseq=True)))


def kur(baglam, hizmet) -> list[Eylem]:
    baglanti = baglam.baglanti
    platform_kimligi, platform_adi, _simge = baglam.platform

    def indirme_eylemi(kip: str, baslik: str) -> Eylem:
        return Eylem(baslik, islem=lambda g, k=kip: indir(baglanti, k, g),
                     baslik=f"{platform_adi}: {baslik}")

    def ana_eylem(kip: str, etiket: str, simge: str, baslik: str) -> Eylem:
        eylem = indirme_eylemi(kip, baslik)
        eylem.etiket, eylem.simge = etiket, simge
        return eylem

    kalite = [
        indirme_eylemi("en_iyi", _t("En iyi")),
        indirme_eylemi("1080", "1080p"),
        indirme_eylemi("720", "720p"),
        indirme_eylemi("480", "480p"),
        indirme_eylemi("uyumlu", _t("Uyumlu\nMP4")),
    ]
    ses = [indirme_eylemi("mp3", "MP3 320"), indirme_eylemi("m4a", "M4A")]

    ogeler = [
        ana_eylem("en_iyi", _t("Video indir"), "⬇️", _t("Video (en iyi)")),
        Eylem(_t("Kalite seç"), "🎚️", alt=kalite, ipucu=_t("Video kalitesi")),
        ana_eylem("mp3", _t("MP3 indir"), "🎵", "MP3 320"),
        Eylem(_t("Ses"), "🎧", alt=ses, ipucu=_t("Sadece ses")),
        ana_eylem("kapak", _t("Kapak resmi"), "🖼️", _t("Kapak resmi")),
    ]
    sorgu = parse_qs(urlparse(baglanti).query)
    if platform_kimligi in ("youtube", "soundcloud") and (
            "list" in sorgu or "/playlist" in baglanti or "/sets/" in baglanti):
        ogeler.append(Eylem(_t("Listeyi indir"), "📃", alt=[
            indirme_eylemi("liste_video", _t("Tümü\nvideo")), indirme_eylemi("liste_mp3", _t("Tümü\nMP3"))],
            ipucu=_t("Çalma listesinin tamamı")))

    def temiz_baglanti():
        hizmet.panoya_yaz(baglantiyi_temizle(baglanti))
        hizmet.bildir(_t("Link temizlendi"), _t("Takip parametreleri silindi, panoya kopyalandı."))

    ogeler += [
        Eylem(_t("QR kod"), "🔳", aninda=lambda: hizmet.qr_goster(baglanti), ipucu=_t("Bağlantının QR kodu")),
        Eylem(_t("Temiz link"), "🧼", aninda=temiz_baglanti, ipucu=_t("Takip parametrelerini sil")),
    ]
    return ogeler
