"""Resim işlemleri (Pillow)."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageOps, features

from ..araclar import benzersiz_yol, cikti_yolu
from ..ayarlar import ayarlar
from ..ceviri import _t, yuzde
from ..isler import GorevSonucu, dosya_basina
from .menu import Eylem

try:
    from pillow_heif import register_heif_opener

    register_heif_opener()
    HEIF_VAR = True
except Exception:  # noqa: BLE001
    HEIF_VAR = False

AVIF_VAR = bool(features.check("avif"))

PIL_BICIMI = {
    ".png": "PNG", ".jpg": "JPEG", ".webp": "WEBP", ".bmp": "BMP", ".gif": "GIF",
    ".tiff": "TIFF", ".ico": "ICO", ".avif": "AVIF", ".heic": "HEIF",
}
SEFFAFLIKSIZ = {".jpg", ".bmp"}
ANIMASYONLU = {".gif", ".webp", ".png"}


def _ac(kaynak: Path) -> Image.Image:
    resim = Image.open(kaynak)
    resim.load()
    return resim


def _duzlestir(resim: Image.Image, zemin=(255, 255, 255)) -> Image.Image:
    """Saydamlığı beyaz zemine oturtur (JPG/BMP/PDF için)."""
    if resim.mode in ("RGBA", "LA") or (resim.mode == "P" and "transparency" in resim.info):
        resim = resim.convert("RGBA")
        taban = Image.new("RGB", resim.size, zemin)
        taban.paste(resim, mask=resim.getchannel("A"))
        return taban
    if resim.mode not in ("RGB", "L"):
        return resim.convert("RGB")
    return resim


def resmi_kaydet(resim: Image.Image, cikti: Path, kalite: int | None = None,
                 kaynak_resim: Image.Image | None = None) -> None:
    """Uzantıya göre uygun ayarlarla kaydeder; animasyonlu kaynak varsa kareleri korur."""
    uzanti = cikti.suffix.lower()
    bicim = PIL_BICIMI.get(uzanti, uzanti.lstrip(".").upper())
    kalite = kalite or int(ayarlar.al("jpg_quality", 90))
    parametreler: dict = {}
    if uzanti in SEFFAFLIKSIZ:
        resim = _duzlestir(resim)
    if uzanti == ".jpg":
        parametreler = {"quality": kalite, "optimize": True, "progressive": True}
    elif uzanti == ".webp":
        parametreler = {"quality": kalite, "method": 6}
    elif uzanti == ".avif":
        parametreler = {"quality": kalite}
    elif uzanti == ".png":
        parametreler = {"optimize": True}
    elif uzanti == ".ico":
        kenar = min(max(resim.size), 256)
        boyutlar = [(s, s) for s in (16, 24, 32, 48, 64, 128, 256) if s <= kenar] or [(kenar, kenar)]
        resim = ImageOps.contain(resim.convert("RGBA"), (256, 256))
        tuval = Image.new("RGBA", (max(resim.size),) * 2, (0, 0, 0, 0))
        tuval.paste(resim, ((tuval.width - resim.width) // 2, (tuval.height - resim.height) // 2))
        resim = tuval
        parametreler = {"sizes": boyutlar}
    elif uzanti == ".gif" and resim.mode not in ("P", "L"):
        resim = resim.convert("RGBA") if "A" in resim.mode else resim.convert("RGB")
    elif uzanti == ".tiff":
        parametreler = {"compression": "tiff_lzw"}

    # animasyonlu kaynak → animasyon destekleyen hedef
    if kaynak_resim is not None and getattr(kaynak_resim, "n_frames", 1) > 1 and uzanti in ANIMASYONLU:
        kareler = []
        sureler = []
        for i in range(kaynak_resim.n_frames):
            kaynak_resim.seek(i)
            kareler.append(kaynak_resim.convert("RGBA"))
            sureler.append(kaynak_resim.info.get("duration", 100))
        kareler[0].save(cikti, format=bicim, save_all=True, append_images=kareler[1:],
                        duration=sureler, loop=kaynak_resim.info.get("loop", 0), disposal=2, **parametreler)
        return
    resim.save(cikti, format=bicim, **parametreler)


def donustur(kaynak: Path, uzanti: str) -> Path:
    resim = _ac(kaynak)
    cikti = cikti_yolu(kaynak, uzanti)
    yonlu = ImageOps.exif_transpose(resim)
    resmi_kaydet(yonlu, cikti, kaynak_resim=resim)
    return cikti


def boyutlandir(kaynak: Path, oran: int | None = None, uzun_kenar: int | None = None) -> Path:
    """oran: yüzde (25 → %25) ya da uzun_kenar: piksel (büyütmez)."""
    resim = ImageOps.exif_transpose(_ac(kaynak))
    genislik, yukseklik = resim.size
    if oran:
        olcek = oran / 100
        etiket = f"%{oran}"
    else:
        olcek = min(1.0, uzun_kenar / max(genislik, yukseklik))
        etiket = f"{uzun_kenar}px"
    yeni = max(1, round(genislik * olcek)), max(1, round(yukseklik * olcek))
    if yeni != (genislik, yukseklik):
        resim = resim.resize(yeni, Image.Resampling.LANCZOS)
    cikti = cikti_yolu(kaynak, ayni_uzanti(kaynak), etiket)
    resmi_kaydet(resim, cikti)
    return cikti


def sikistir(kaynak: Path, uzanti: str, kalite: int) -> Path:
    resim = ImageOps.exif_transpose(_ac(kaynak))
    cikti = cikti_yolu(kaynak, uzanti, "kucuk")
    resmi_kaydet(resim, cikti, kalite=kalite)
    return cikti


def dondur(kaynak: Path, derece: int) -> Path:
    resim = ImageOps.exif_transpose(_ac(kaynak))
    resim = resim.rotate(derece, expand=True)
    cikti = cikti_yolu(kaynak, ayni_uzanti(kaynak), "dondurulmus")
    resmi_kaydet(resim, cikti)
    return cikti


def cevir(kaynak: Path, yatay: bool) -> Path:
    resim = ImageOps.exif_transpose(_ac(kaynak))
    resim = ImageOps.mirror(resim) if yatay else ImageOps.flip(resim)
    cikti = cikti_yolu(kaynak, ayni_uzanti(kaynak), "ayna")
    resmi_kaydet(resim, cikti)
    return cikti


def bilgileri_sil(kaynak: Path) -> Path:
    resim = ImageOps.exif_transpose(_ac(kaynak))
    temiz = resim.copy()
    temiz.info = {}
    cikti = cikti_yolu(kaynak, ayni_uzanti(kaynak), "temiz")
    resmi_kaydet(temiz, cikti)
    return cikti


def gri_ton(kaynak: Path) -> Path:
    resim = ImageOps.exif_transpose(_ac(kaynak))
    gri = ImageOps.grayscale(resim) if "A" not in resim.mode else resim.convert("LA")
    cikti = cikti_yolu(kaynak, ayni_uzanti(kaynak), "gri")
    resmi_kaydet(gri, cikti)
    return cikti


def pdf_yap(dosyalar: list[Path], gorev) -> GorevSonucu:
    sayfalar = []
    for i, dosya in enumerate(dosyalar):
        gorev.denetle()
        gorev.durum_ata(f"{i + 1}/{len(dosyalar)}: {dosya.name}")
        sayfalar.append(_duzlestir(ImageOps.exif_transpose(_ac(dosya))))
        gorev.ilerleme_ata((i + 1) / (len(dosyalar) + 1))
    ad = dosyalar[0].stem if len(dosyalar) == 1 else "birlesik_resimler"
    cikti = benzersiz_yol(dosyalar[0].with_name(ad + ".pdf"))
    sayfalar[0].save(cikti, "PDF", save_all=True, append_images=sayfalar[1:], resolution=150)
    return GorevSonucu(yollar=[cikti])


def ayni_uzanti(kaynak: Path) -> str:
    """Kaydedilebilir eşdeğer uzantı (.jpeg → .jpg, .heic → .jpg ...)."""
    uzanti = kaynak.suffix.lower()
    if uzanti in (".jpeg", ".jfif"):
        return ".jpg"
    if uzanti == ".tif":
        return ".tiff"
    if uzanti in (".heic", ".heif", ".tga", ".ppm"):
        return ".jpg"
    return uzanti


# ------------------------------------------------------------------ menü
def kur(baglam, hizmet) -> list[Eylem]:
    dosyalar = baglam.dosyalar
    adet = len(dosyalar)

    def her_dosya(islev):
        return dosya_basina(dosyalar, lambda kaynak, _g, _i: islev(kaynak))

    bicimler = [("PNG", ".png"), ("JPG", ".jpg"), ("WEBP", ".webp"), ("ICO", ".ico"),
                ("BMP", ".bmp"), ("GIF", ".gif"), ("TIFF", ".tiff")]
    if AVIF_VAR:
        bicimler.append(("AVIF", ".avif"))
    kaynak_uzantilar = {ayni_uzanti(d) for d in dosyalar}
    donusumler = [
        Eylem(etiket, islem=her_dosya(lambda k, u=uzanti: donustur(k, u)),
              baslik=_t("{bicim} formatına dönüştür", bicim=etiket))
        for etiket, uzanti in bicimler
        if not (len(kaynak_uzantilar) == 1 and uzanti in kaynak_uzantilar)
    ]

    boyutlar = [
        *(Eylem(yuzde(o), islem=her_dosya(lambda k, o=o: boyutlandir(k, oran=o)),
                baslik=_t("{oran} küçült", oran=yuzde(o))) for o in (25, 50, 75)),
        *(Eylem(f"{px}px", islem=her_dosya(lambda k, px=px: boyutlandir(k, uzun_kenar=px)),
                baslik=_t("Uzun kenar {px} px", px=px)) for px in (1920, 1280, 800, 512)),
        Eylem(_t("Özel…"), "📏", aninda=lambda: hizmet.resim_duzenleyiciyi_ac(dosyalar)),
    ]

    sikistirmalar = [
        Eylem(f"{ad} {yuzde(kalite)}", islem=her_dosya(lambda k, u=uzanti, q=kalite: sikistir(k, u, q)),
              baslik=_t("{bicim} kalite {kalite}", bicim=ad, kalite=kalite))
        for ad, uzanti in (("JPG", ".jpg"), ("WEBP", ".webp")) for kalite in (80, 60)
    ]

    duzenleme = [
        Eylem(_t("Kırp /\nBoyut…"), "✂️", aninda=lambda: hizmet.resim_duzenleyiciyi_ac(dosyalar)),
        Eylem(_t("Sağa 90°"), "↻", islem=her_dosya(lambda k: dondur(k, -90)), baslik=_t("Sağa döndür")),
        Eylem(_t("Sola 90°"), "↺", islem=her_dosya(lambda k: dondur(k, 90)), baslik=_t("Sola döndür")),
        Eylem("180°", "⟲", islem=her_dosya(lambda k: dondur(k, 180)), baslik=_t("180° döndür")),
        Eylem(_t("Yatay ayna"), "⇋", islem=her_dosya(lambda k: cevir(k, True)), baslik=_t("Yatay çevir")),
        Eylem(_t("Dikey ayna"), "⇵", islem=her_dosya(lambda k: cevir(k, False)), baslik=_t("Dikey çevir")),
        Eylem(_t("Siyah-beyaz"), "◐", islem=her_dosya(gri_ton), baslik=_t("Gri tonlama")),
    ]

    pdf_etiketi = _t("PDF'e birleştir") if adet > 1 else _t("PDF yap")
    return [
        Eylem(_t("Dönüştür"), "🔄", alt=donusumler, ipucu=_t("Format seç")),
        Eylem(_t("Boyutlandır"), "📐", alt=boyutlar, ipucu=_t("Yeni boyut")),
        Eylem(_t("Sıkıştır"), "🗜️", alt=sikistirmalar, ipucu=_t("Dosya boyutunu küçült")),
        Eylem(_t("Düzenle"), "✏️", alt=duzenleme, ipucu=_t("Kırp, döndür, çevir")),
        Eylem(_t("Bilgileri sil"), "🧹", islem=her_dosya(bilgileri_sil), baslik=_t("EXIF/konum bilgisini temizle"),
              ipucu=_t("EXIF ve konum verisini temizler")),
        Eylem(pdf_etiketi, "📄", islem=lambda g: pdf_yap(dosyalar, g), baslik=pdf_etiketi),
    ]
