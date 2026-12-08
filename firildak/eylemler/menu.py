"""Eylem ağacı ve bağlama göre menü kurma."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable, Protocol

from ..baglam import BAGLANTI, DOSYALAR, METIN, PANO_RESMI
from ..ceviri import _t

if TYPE_CHECKING:
    from ..baglam import Baglam
    from ..isler import Gorev

RESIM_UZANTILARI = {".png", ".jpg", ".jpeg", ".jfif", ".webp", ".bmp", ".gif", ".tif", ".tiff",
                    ".ico", ".heic", ".heif", ".avif", ".tga", ".ppm"}
SES_UZANTILARI = {".mp3", ".wav", ".flac", ".ogg", ".oga", ".m4a", ".aac", ".opus", ".wma",
                  ".aiff", ".aif", ".m4r", ".amr", ".ac3", ".mka"}
VIDEO_UZANTILARI = {".mp4", ".mkv", ".webm", ".avi", ".mov", ".wmv", ".flv", ".m4v", ".mpg",
                    ".mpeg", ".3gp", ".ts", ".mts", ".m2ts", ".ogv", ".vob"}
PDF_UZANTILARI = {".pdf"}
ZIP_UZANTILARI = {".zip"}


@dataclass
class Eylem:
    etiket: str
    simge: str = ""
    alt: list["Eylem"] = field(default_factory=list)  # dış halkada açılan alt menü
    islem: Callable[["Gorev"], Any] | None = None  # arka planda görev olarak çalışır
    aninda: Callable[[], Any] | None = None  # arayüz iş parçacığında hemen çalışır
    baslik: str = ""  # görev listesinde görünen ad
    ipucu: str = ""  # menü ortasında gösterilen açıklama
    ctrl_ile: "Eylem | None" = None  # Ctrl basılıyken tıklanınca bunun yerine çalışır
    resim: Any = None  # QIcon; varsa emoji simge yerine çizilir (program simgeleri)


class Hizmetler(Protocol):
    """Eylemlerin uygulamadan istediği işlemler (ana_uygulama.FirildakUygulamasi sağlar)."""

    def bildir(self, baslik: str, mesaj: str) -> None: ...
    def panoya_yaz(self, metin: str) -> None: ...
    def qr_goster(self, metin: str) -> None: ...
    def ayarlari_ac(self, sekme: str = "") -> None: ...
    def gorevleri_goster(self) -> None: ...
    def indirme_klasoru(self) -> Path: ...
    def pano_resmini_kaydet(self, bicim: str) -> None: ...
    def klasor_sec(self, baslik: str) -> Path | None: ...
    def program_sec(self) -> list[tuple[str, str]]: ...
    def resim_duzenleyiciyi_ac(self, dosyalar: list[Path]) -> None: ...
    def gorev_baslat(self, baslik: str, islem: Callable[["Gorev"], Any]) -> None: ...


def kategori(dosyalar: list[Path]) -> str:
    """Seçili dosyaların ortak türü: resim | ses | video | pdf | zip | karisik | klasor."""
    if any(d.is_dir() for d in dosyalar):
        return "klasor"
    uzantilar = {d.suffix.lower() for d in dosyalar}
    for ad, grup in (("resim", RESIM_UZANTILARI), ("ses", SES_UZANTILARI), ("video", VIDEO_UZANTILARI),
                     ("pdf", PDF_UZANTILARI), ("zip", ZIP_UZANTILARI)):
        if uzantilar and uzantilar <= grup:
            return ad
    return "karisik"


def tanimla(baglam: "Baglam") -> str:
    """Menünün ortasında yazan kısa açıklama."""
    if baglam.tur == DOSYALAR:
        adet = len(baglam.dosyalar)
        if adet == 1:
            ad = baglam.dosyalar[0].name
            return ad if len(ad) <= 22 else ad[:19] + "…"
        sablonlar = {"resim": _t("{sayi} resim", sayi=adet), "ses": _t("{sayi} ses", sayi=adet),
                     "video": _t("{sayi} video", sayi=adet), "pdf": _t("{sayi} PDF", sayi=adet),
                     "zip": _t("{sayi} arşiv", sayi=adet), "klasor": _t("{sayi} öğe", sayi=adet),
                     "karisik": _t("{sayi} dosya", sayi=adet)}
        return sablonlar[kategori(baglam.dosyalar)]
    if baglam.tur == BAGLANTI:
        return baglam.platform[1]
    if baglam.tur == METIN:
        return _t("Panodaki metin")
    if baglam.tur == PANO_RESMI:
        return _t("Panodaki resim")
    return _t("Fırıldak")


def menu_kur(baglam: "Baglam", hizmet: Hizmetler) -> list[Eylem]:
    from . import genel, gonder, indirme, metin

    if baglam.tur == DOSYALAR:
        ogeler = _dosya_menusu(baglam, hizmet)
        sabitle = gonder.sabitleme_eylemi(baglam, hizmet)  # tek klasör seçiliyse "Hedef yap"
        if sabitle:
            ogeler.append(sabitle)
        ogeler.append(gonder.grup_kur(baglam, hizmet))
        return ogeler
    if baglam.tur == BAGLANTI:
        return indirme.kur(baglam, hizmet)
    if baglam.tur == METIN:
        return metin.kur(baglam, hizmet)
    if baglam.tur == PANO_RESMI:
        return metin.pano_resmi_kur(baglam, hizmet) + genel.kur(baglam, hizmet)
    return genel.kur(baglam, hizmet)


def _dosya_menusu(baglam: "Baglam", hizmet: Hizmetler) -> list[Eylem]:
    from . import dosyalar, pdf, resim, ses, video

    kurucular = {"resim": resim.kur, "ses": ses.kur, "video": video.kur, "pdf": pdf.kur}
    kurucu = kurucular.get(kategori(baglam.dosyalar))
    ogeler: list[Eylem] = kurucu(baglam, hizmet) if kurucu else []
    grup = dosyalar.grup_kur(baglam, hizmet)
    if not ogeler:  # klasör, zip, karışık: genel işlemleri doğrudan göster
        return list(grup.alt)
    ogeler.append(grup)
    return ogeler
