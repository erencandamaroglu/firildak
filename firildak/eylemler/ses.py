"""Ses işlemleri (ffmpeg)."""
from __future__ import annotations

from pathlib import Path

from ..araclar import cikti_yolu
from ..ceviri import _t
from ..isler import dosya_basina
from .ffmpeg import ffmpeg_calistir, incele, ses_kodek_ayarlari, sure
from .menu import Eylem


def donustur(kaynak: Path, uzanti: str, gorev, ilerleme, bit_hizi: str | None = None) -> Path:
    cikti = cikti_yolu(kaynak, uzanti, bit_hizi or "")
    ayarlar = ["-vn", "-map_metadata", "0", *ses_kodek_ayarlari(uzanti)]
    if bit_hizi:
        ayarlar[ayarlar.index("-b:a") + 1] = bit_hizi
    return ffmpeg_calistir(kaynak, cikti, ayarlar, gorev, ilerleme)


def seviye_esitle(kaynak: Path, gorev, ilerleme) -> Path:
    uzanti = kaynak.suffix.lower()
    cikti = cikti_yolu(kaynak, uzanti, "normal")
    ayarlar = ["-vn", "-map_metadata", "0", "-af", "loudnorm=I=-14:TP=-1.0:LRA=11",
               *ses_kodek_ayarlari(uzanti)]
    return ffmpeg_calistir(kaynak, cikti, ayarlar, gorev, ilerleme)


def zil_sesi(kaynak: Path, uzanti: str, gorev, ilerleme) -> Path:
    cikti = cikti_yolu(kaynak, uzanti, "zil")
    ayarlar = ["-vn", "-t", "30", "-af", "afade=t=out:st=27:d=3", *ses_kodek_ayarlari(uzanti)]
    return ffmpeg_calistir(kaynak, cikti, ayarlar, gorev, ilerleme, toplam_sure=30)


def hiz_degistir(kaynak: Path, kat: float, gorev, ilerleme) -> Path:
    uzanti = kaynak.suffix.lower()
    cikti = cikti_yolu(kaynak, uzanti, f"x{kat:g}")
    yeni_sure = sure(incele(kaynak)) / kat
    ayarlar = ["-vn", "-af", f"atempo={kat}", *ses_kodek_ayarlari(uzanti)]
    return ffmpeg_calistir(kaynak, cikti, ayarlar, gorev, ilerleme, toplam_sure=yeni_sure)


def kur(baglam, hizmet) -> list[Eylem]:
    dosyalar = baglam.dosyalar
    kaynak_uzantilar = {d.suffix.lower() for d in dosyalar}

    def her_dosya(islev):
        return dosya_basina(dosyalar, islev)

    bicimler = [("MP3 320", ".mp3", "320k"), ("MP3 192", ".mp3", "192k"), ("MP3 128", ".mp3", "128k"),
                ("WAV", ".wav", None), ("FLAC", ".flac", None), ("M4A", ".m4a", None),
                ("OGG", ".ogg", None), ("OPUS", ".opus", None), ("AAC", ".aac", None)]
    donusumler = []
    for etiket, uzanti, bit_hizi in bicimler:
        if bit_hizi is None and kaynak_uzantilar == {uzanti}:
            continue
        donusumler.append(Eylem(
            etiket, islem=her_dosya(lambda k, g, i, u=uzanti, b=bit_hizi: donustur(k, u, g, i, b)),
            baslik=_t("{bicim} formatına dönüştür", bicim=etiket)))

    araclar = [
        Eylem(_t("Ses seviyesi\neşitle"), "🔊", islem=her_dosya(seviye_esitle),
              baslik=_t("Ses seviyesini normalleştir")),
        Eylem(_t("Zil sesi\n(iPhone)"), "📱", islem=her_dosya(lambda k, g, i: zil_sesi(k, ".m4r", g, i)),
              baslik=_t("iPhone zil sesi (30 sn)")),
        Eylem(_t("Zil sesi\n(MP3)"), "🔔", islem=her_dosya(lambda k, g, i: zil_sesi(k, ".mp3", g, i)),
              baslik=_t("Zil sesi MP3 (30 sn)")),
        Eylem(_t("Hızlandır\n×1.25"), "⏩", islem=her_dosya(lambda k, g, i: hiz_degistir(k, 1.25, g, i)),
              baslik=_t("×1.25 hız")),
        Eylem(_t("Yavaşlat\n×0.8"), "⏪", islem=her_dosya(lambda k, g, i: hiz_degistir(k, 0.8, g, i)),
              baslik=_t("×0.8 hız")),
    ]
    if kaynak_uzantilar != {".mp3"}:
        hizli = Eylem("MP3", "🎵", islem=her_dosya(lambda k, g, i: donustur(k, ".mp3", g, i, "320k")),
                      baslik=_t("MP3 320 kbps"))
    else:
        hizli = Eylem("WAV", "🎵", islem=her_dosya(lambda k, g, i: donustur(k, ".wav", g, i)),
                      baslik=_t("WAV'a dönüştür"))
    return [
        Eylem(_t("Dönüştür"), "🔄", alt=donusumler, ipucu=_t("Format seç")),
        hizli,
        Eylem(_t("Araçlar"), "🛠️", alt=araclar, ipucu=_t("Ses araçları")),
    ]
