"""PDF işlemleri (PyMuPDF)."""
from __future__ import annotations

from pathlib import Path

import pymupdf

from ..araclar import benzersiz_yol, cikti_yolu
from ..ceviri import _t
from ..isler import GorevSonucu, dosya_basina
from .menu import Eylem


def resme_cevir(kaynak: Path, uzanti: str, dpi: int, gorev, ilerleme) -> Path:
    klasor = benzersiz_yol(kaynak.with_name(kaynak.stem + "_sayfalar"))
    klasor.mkdir()
    with pymupdf.open(kaynak) as belge:
        adet = belge.page_count
        basamak = max(2, len(str(adet)))
        for i, sayfa in enumerate(belge):
            gorev.denetle()
            resim = sayfa.get_pixmap(dpi=dpi, alpha=False)
            cikti = klasor / f"{kaynak.stem}_{i + 1:0{basamak}d}{uzanti}"
            if uzanti == ".jpg":
                resim.save(cikti, jpg_quality=90)
            else:
                resim.save(cikti)
            ilerleme((i + 1) / adet)
    return klasor


def sayfalara_ayir(kaynak: Path, gorev, ilerleme) -> Path:
    klasor = benzersiz_yol(kaynak.with_name(kaynak.stem + "_parcalar"))
    klasor.mkdir()
    with pymupdf.open(kaynak) as belge:
        adet = belge.page_count
        for i in range(adet):
            gorev.denetle()
            with pymupdf.open() as tek:
                tek.insert_pdf(belge, from_page=i, to_page=i)
                tek.save(klasor / f"{kaynak.stem}_{i + 1:03d}.pdf")
            ilerleme((i + 1) / adet)
    return klasor


def sikistir(kaynak: Path, gorev, ilerleme) -> Path:
    cikti = cikti_yolu(kaynak, ".pdf", "kucuk")
    with pymupdf.open(kaynak) as belge:
        try:
            belge.rewrite_images(dpi_threshold=200, dpi_target=150, quality=75)
        except Exception:  # noqa: BLE001 - eski PyMuPDF sürümleri
            pass
        belge.save(cikti, garbage=4, deflate=True, clean=True, deflate_images=True, deflate_fonts=True)
    return cikti


def birlestir(dosyalar: list[Path], gorev) -> GorevSonucu:
    cikti = benzersiz_yol(dosyalar[0].with_name("birlesik.pdf"))
    with pymupdf.open() as hedef:
        for i, dosya in enumerate(dosyalar):
            gorev.denetle()
            gorev.durum_ata(f"{i + 1}/{len(dosyalar)}: {dosya.name}")
            with pymupdf.open(dosya) as kaynak:
                hedef.insert_pdf(kaynak)
            gorev.ilerleme_ata((i + 1) / len(dosyalar))
        hedef.save(cikti, garbage=3, deflate=True)
    return GorevSonucu(yollar=[cikti])


def metni_cikar(kaynak: Path, gorev, ilerleme) -> Path:
    cikti = cikti_yolu(kaynak, ".txt")
    with pymupdf.open(kaynak) as belge:
        adet = belge.page_count
        parcalar = []
        for i, sayfa in enumerate(belge):
            gorev.denetle()
            parcalar.append(sayfa.get_text())
            ilerleme((i + 1) / adet)
    cikti.write_text("\n\f\n".join(parcalar), encoding="utf-8")
    return cikti


def kur(baglam, hizmet) -> list[Eylem]:
    dosyalar = baglam.dosyalar

    def her_dosya(islev):
        return dosya_basina(dosyalar, islev)

    resimler = [
        Eylem("PNG\n150 dpi", islem=her_dosya(lambda k, g, i: resme_cevir(k, ".png", 150, g, i)),
              baslik="PDF → PNG"),
        Eylem("JPG\n150 dpi", islem=her_dosya(lambda k, g, i: resme_cevir(k, ".jpg", 150, g, i)),
              baslik="PDF → JPG"),
        Eylem("PNG\n300 dpi", islem=her_dosya(lambda k, g, i: resme_cevir(k, ".png", 300, g, i)),
              baslik="PDF → PNG 300dpi"),
    ]
    ogeler = [
        Eylem(_t("Resme çevir"), "🖼️", alt=resimler, ipucu=_t("Her sayfa bir resim")),
        Eylem(_t("Sayfalara\nayır"), "✂️", islem=her_dosya(sayfalara_ayir), baslik=_t("PDF'i sayfalara ayır")),
        Eylem(_t("Sıkıştır"), "🗜️", islem=her_dosya(sikistir), baslik=_t("PDF'i sıkıştır")),
        Eylem(_t("Metni çıkar"), "📝", islem=her_dosya(metni_cikar), baslik=_t("PDF metnini TXT'ye çıkar")),
    ]
    if len(dosyalar) > 1:
        ogeler.insert(0, Eylem(_t("Birleştir"), "📚", islem=lambda g: birlestir(dosyalar, g),
                               baslik=_t("{sayi} PDF'i birleştir", sayi=len(dosyalar))))
    return ogeler
