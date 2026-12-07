"""Video işlemleri (ffmpeg)."""
from __future__ import annotations

from pathlib import Path

from ..araclar import benzersiz_yol, cikti_yolu
from ..ceviri import _t
from ..isler import dosya_basina
from .ffmpeg import ffmpeg_calistir, incele, kodekler, sure
from .menu import Eylem

X264 = ["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p"]
AAC = ["-c:a", "aac", "-b:a", "192k"]


def donustur(kaynak: Path, uzanti: str, gorev, ilerleme) -> Path:
    bilgi = incele(kaynak)
    toplam_sure = sure(bilgi)
    video_kodegi, ses_kodegi = kodekler(bilgi)
    cikti = cikti_yolu(kaynak, uzanti)
    mp4_benzeri = uzanti in (".mp4", ".mov", ".m4v")

    # mümkünse yeniden kodlamadan kapsayıcı değiştir (çok hızlı)
    kopyalanabilir = (
        (mp4_benzeri and video_kodegi in ("h264", "hevc", "av1")
         and ses_kodegi in ("aac", "mp3", "", "alac", "ac3"))
        or (uzanti == ".mkv")
        or (uzanti == ".webm" and video_kodegi in ("vp8", "vp9", "av1") and ses_kodegi in ("opus", "vorbis", ""))
    )
    if kopyalanabilir:
        ayarlar = ["-map", "0:v:0?", "-map", "0:a?", "-c", "copy"]
        if mp4_benzeri:
            ayarlar += ["-movflags", "+faststart"]
            if video_kodegi == "hevc":
                ayarlar += ["-tag:v", "hvc1"]
        try:
            return ffmpeg_calistir(kaynak, cikti, ayarlar, gorev, ilerleme, toplam_sure=toplam_sure)
        except RuntimeError:
            cikti = cikti_yolu(kaynak, uzanti)  # kopyalama olmadıysa yeniden kodla

    if mp4_benzeri or uzanti == ".mkv":
        ayarlar = ["-map", "0:v:0?", "-map", "0:a?", *X264, *AAC]
        if mp4_benzeri:
            ayarlar += ["-movflags", "+faststart"]
    elif uzanti == ".webm":
        ayarlar = ["-c:v", "libvpx-vp9", "-crf", "32", "-b:v", "0", "-deadline", "good",
                   "-cpu-used", "4", "-row-mt", "1", "-c:a", "libopus", "-b:a", "128k"]
    elif uzanti == ".avi":
        ayarlar = ["-c:v", "mpeg4", "-q:v", "3", "-c:a", "libmp3lame", "-b:a", "192k"]
    elif uzanti == ".wmv":
        ayarlar = ["-c:v", "wmv2", "-b:v", "4M", "-c:a", "wmav2", "-b:a", "192k"]
    else:
        ayarlar = [*X264, *AAC]
    return ffmpeg_calistir(kaynak, cikti, ayarlar, gorev, ilerleme, toplam_sure=toplam_sure)


def sesi_cikar(kaynak: Path, uzanti: str, gorev, ilerleme) -> Path:
    cikti = cikti_yolu(kaynak, uzanti)
    if uzanti == ".mp3":
        ayarlar = ["-vn", "-c:a", "libmp3lame", "-q:a", "0"]
    elif uzanti == ".wav":
        ayarlar = ["-vn", "-c:a", "pcm_s16le"]
    else:  # .m4a
        ayarlar = ["-vn", "-c:a", "aac", "-b:a", "256k"]
    return ffmpeg_calistir(kaynak, cikti, ayarlar, gorev, ilerleme)


def gif_yap(kaynak: Path, genislik: int, fps: int, gorev, ilerleme) -> Path:
    cikti = cikti_yolu(kaynak, ".gif")
    filtre = (f"fps={fps},scale={genislik}:-1:flags=lanczos,split[a][b];"
              f"[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=5")
    return ffmpeg_calistir(kaynak, cikti, ["-vf", filtre, "-loop", "0"], gorev, ilerleme)


def sikistir(kaynak: Path, yukseklik: int | None, crf: int, gorev, ilerleme) -> Path:
    cikti = cikti_yolu(kaynak, ".mp4", f"{yukseklik}p" if yukseklik else "kucuk")
    ayarlar = ["-map", "0:v:0?", "-map", "0:a?", "-c:v", "libx264", "-preset", "medium",
               "-crf", str(crf), "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
               "-movflags", "+faststart"]
    if yukseklik:
        ayarlar[4:4] = ["-vf", f"scale=-2:'min({yukseklik},ih)'"]
    return ffmpeg_calistir(kaynak, cikti, ayarlar, gorev, ilerleme)


def sesi_kaldir(kaynak: Path, gorev, ilerleme) -> Path:
    cikti = cikti_yolu(kaynak, kaynak.suffix.lower(), "sessiz")
    return ffmpeg_calistir(kaynak, cikti, ["-map", "0:v", "-c", "copy", "-an"], gorev, ilerleme)


def kare_al(kaynak: Path, konum: str, gorev, ilerleme) -> Path:
    """konum: ilk | orta | son"""
    toplam_sure = sure(incele(kaynak))
    zaman = 0.0 if konum == "ilk" else (toplam_sure / 2 if konum == "orta" else max(0.0, toplam_sure - 0.5))
    cikti = cikti_yolu(kaynak, ".png", {"ilk": "ilk_kare", "orta": "orta_kare"}.get(konum, "son_kare"))
    return ffmpeg_calistir(kaynak, cikti, ["-frames:v", "1", "-update", "1"], gorev, ilerleme,
                           giris_ayarlari=["-ss", f"{zaman:.3f}"], toplam_sure=1)


def kareler(kaynak: Path, adet: int, gorev, ilerleme) -> list[Path]:
    """Videodan eşit aralıklı kareler alır ve bir klasöre koyar."""
    toplam_sure = sure(incele(kaynak))
    klasor = benzersiz_yol(kaynak.with_name(kaynak.stem + "_kareler"))
    klasor.mkdir()
    for i in range(adet):
        zaman = toplam_sure * (i + 0.5) / adet
        cikti = klasor / f"{kaynak.stem}_{i + 1:02d}.jpg"
        ffmpeg_calistir(kaynak, cikti, ["-frames:v", "1", "-q:v", "2", "-update", "1"], gorev,
                        lambda _o, i=i: ilerleme((i + 1) / adet), giris_ayarlari=["-ss", f"{zaman:.3f}"],
                        toplam_sure=1)
    return [klasor]


def kur(baglam, hizmet) -> list[Eylem]:
    dosyalar = baglam.dosyalar
    kaynak_uzantilar = {d.suffix.lower() for d in dosyalar}

    def her_dosya(islev):
        return dosya_basina(dosyalar, islev)

    donusumler = [
        Eylem(etiket, islem=her_dosya(lambda k, g, i, u=uzanti: donustur(k, u, g, i)),
              baslik=_t("{bicim} formatına dönüştür", bicim=etiket))
        for etiket, uzanti in [("MP4", ".mp4"), ("MKV", ".mkv"), ("WEBM", ".webm"), ("MOV", ".mov"),
                               ("AVI", ".avi"), ("WMV", ".wmv")]
        if kaynak_uzantilar != {uzanti}
    ]
    sesler = [
        Eylem(ad, islem=her_dosya(lambda k, g, i, u=uzanti: sesi_cikar(k, u, g, i)),
              baslik=_t("Sesi {bicim} olarak çıkar", bicim=ad))
        for ad, uzanti in (("MP3", ".mp3"), ("WAV", ".wav"), ("M4A", ".m4a"))
    ]
    gifler = [
        Eylem(f"{genislik}px\n{fps}fps", islem=her_dosya(lambda k, g, i, w=genislik, f=fps: gif_yap(k, w, f, g, i)),
              baslik=f"GIF {genislik}px")
        for genislik, fps in ((480, 12), (320, 10), (720, 15))
    ]
    sikistirmalar = [
        Eylem(_t("Aynı boyut"), islem=her_dosya(lambda k, g, i: sikistir(k, None, 28, g, i)),
              baslik=_t("Videoyu sıkıştır")),
        *(Eylem(f"{yukseklik}p", islem=her_dosya(lambda k, g, i, y=yukseklik, c=crf: sikistir(k, y, c, g, i)),
                baslik=_t("{yukseklik}p sıkıştır", yukseklik=yukseklik))
          for yukseklik, crf in ((1080, 26), (720, 26), (480, 28))),
    ]
    kare_eylemleri = [
        Eylem(_t("İlk kare"), islem=her_dosya(lambda k, g, i: kare_al(k, "ilk", g, i)),
              baslik=_t("İlk kareyi kaydet")),
        Eylem(_t("Orta kare"), islem=her_dosya(lambda k, g, i: kare_al(k, "orta", g, i)),
              baslik=_t("Orta kareyi kaydet")),
        Eylem(_t("Son kare"), islem=her_dosya(lambda k, g, i: kare_al(k, "son", g, i)),
              baslik=_t("Son kareyi kaydet")),
        Eylem(_t("12 kare"), islem=her_dosya(lambda k, g, i: kareler(k, 12, g, i)), baslik=_t("12 kare çıkar")),
    ]
    return [
        Eylem(_t("Dönüştür"), "🔄", alt=donusumler, ipucu=_t("Format seç")),
        Eylem(_t("Sesi çıkar"), "🎵", alt=sesler, ipucu=_t("Videodan ses")),
        Eylem(_t("GIF yap"), "🎞️", alt=gifler, ipucu=_t("Animasyonlu GIF")),
        Eylem(_t("Sıkıştır"), "🗜️", alt=sikistirmalar, ipucu=_t("H.264 ile küçült")),
        Eylem(_t("Kare al"), "🖼️", alt=kare_eylemleri, ipucu=_t("Resim olarak kaydet")),
        Eylem(_t("Sesi kaldır"), "🔇", islem=her_dosya(sesi_kaldir), baslik=_t("Sesi kaldır")),
    ]
