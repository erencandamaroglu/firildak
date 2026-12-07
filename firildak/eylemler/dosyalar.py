"""Her dosya türünde kullanılabilen genel işlemler."""
from __future__ import annotations

import hashlib
import os
import zipfile
from pathlib import Path

from ..araclar import benzersiz_yol
from ..ceviri import _t
from ..isler import GorevSonucu
from .menu import ZIP_UZANTILARI, Eylem


def _gez(yollar: list[Path]) -> list[tuple[Path, str]]:
    """(dosya, arşiv içi ad) listesi."""
    ogeler = []
    for yol in yollar:
        if yol.is_dir():
            for kok, _klasorler, dosyalar in os.walk(yol):
                for dosya in dosyalar:
                    tam = Path(kok) / dosya
                    ogeler.append((tam, str(tam.relative_to(yol.parent))))
        else:
            ogeler.append((yol, yol.name))
    return ogeler


def zip_olustur(yollar: list[Path], gorev) -> GorevSonucu:
    ilk = yollar[0]
    if len(yollar) == 1:
        taban = ilk.stem if ilk.is_file() else ilk.name
    else:
        taban = ilk.parent.name or "arsiv"
    cikti = benzersiz_yol(ilk.parent / f"{taban}.zip")
    ogeler = _gez(yollar)
    toplam = sum(d.stat().st_size for d, _ in ogeler) or 1
    biten = 0
    try:
        with zipfile.ZipFile(cikti, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as arsiv:
            for dosya, arsiv_adi in ogeler:
                gorev.denetle()
                gorev.durum_ata(arsiv_adi)
                arsiv.write(dosya, arsiv_adi)
                biten += dosya.stat().st_size
                gorev.ilerleme_ata(biten / toplam)
    except BaseException:
        cikti.unlink(missing_ok=True)
        raise
    return GorevSonucu(yollar=[cikti])


def zip_ac(yollar: list[Path], gorev) -> GorevSonucu:
    ciktilar = []
    for i, yol in enumerate(yollar):
        gorev.denetle()
        hedef = benzersiz_yol(yol.with_suffix(""))
        with zipfile.ZipFile(yol) as arsiv:
            uyeler = arsiv.infolist()
            adet = len(uyeler) or 1
            for k, uye in enumerate(uyeler):
                gorev.denetle()
                arsiv.extract(uye, hedef)  # zipfile '..' ve mutlak yolları temizler
                gorev.ilerleme_ata((i + (k + 1) / adet) / len(yollar))
        ciktilar.append(hedef)
    return GorevSonucu(yollar=ciktilar)


def sha256_hesapla(yollar: list[Path], gorev) -> GorevSonucu:
    dosyalar = [y for y in yollar if y.is_file()]
    toplam = sum(y.stat().st_size for y in dosyalar) or 1
    biten = 0
    satirlar = []
    for yol in dosyalar:
        ozet = hashlib.sha256()
        with open(yol, "rb") as akis:
            while parca := akis.read(1024 * 1024):
                gorev.denetle()
                ozet.update(parca)
                biten += len(parca)
                gorev.ilerleme_ata(biten / toplam)
        satirlar.append(f"{ozet.hexdigest()}  {yol.name}" if len(dosyalar) > 1 else ozet.hexdigest())
    metin = "\n".join(satirlar)
    return GorevSonucu(pano=metin, mesaj=_t("SHA-256 panoya kopyalandı:") + "\n" + metin[:200])


def boyut_metni(toplam: int, adet: int) -> str:
    """'3 dosya · 1.50 MB (1.572.864 bayt)' biçiminde özet."""
    boyut = float(toplam)
    for birim in ("B", "KB", "MB", "GB", "TB"):
        if boyut < 1024 or birim == "TB":
            break
        boyut /= 1024
    bayt = f"{toplam:,}".replace(",", ".")
    return _t("{adet} dosya · {boyut} {birim} ({bayt} bayt)", adet=adet, boyut=f"{boyut:.2f}",
              birim=birim, bayt=bayt)


def toplam_boyut(yollar: list[Path], gorev) -> GorevSonucu:
    toplam = 0
    adet = 0
    for dosya, _ in _gez(yollar):
        gorev.denetle()
        try:
            toplam += dosya.stat().st_size
            adet += 1
        except OSError:
            pass
    return GorevSonucu(mesaj=boyut_metni(toplam, adet))


def grup_kur(baglam, hizmet) -> Eylem:
    yollar = baglam.dosyalar

    def kopyala(metin: str, aciklama: str):
        hizmet.panoya_yaz(metin)
        hizmet.bildir(_t("Kopyalandı"), aciklama)

    alt = [
        Eylem(_t("Yolu\nkopyala"), "📋", aninda=lambda: kopyala("\n".join(str(y) for y in yollar),
                                                                _t("Dosya yolu panoya kopyalandı."))),
        Eylem(_t("Adı\nkopyala"), "🏷️", aninda=lambda: kopyala("\n".join(y.name for y in yollar),
                                                               _t("Dosya adı panoya kopyalandı."))),
        Eylem(_t("ZIP'le"), "📦", islem=lambda g: zip_olustur(yollar, g), baslik=_t("ZIP arşivi oluştur")),
        Eylem("SHA-256", "#️⃣", islem=lambda g: sha256_hesapla(yollar, g), baslik=_t("SHA-256 hesapla")),
        Eylem(_t("Boyut"), "📏", islem=lambda g: toplam_boyut(yollar, g), baslik=_t("Toplam boyut")),
    ]
    if all(y.suffix.lower() in ZIP_UZANTILARI for y in yollar):
        alt.insert(0, Eylem(_t("Çıkar"), "📂", islem=lambda g: zip_ac(yollar, g), baslik=_t("ZIP'ten çıkar")))
    return Eylem(_t("Dosya"), "📁", alt=alt, ipucu=_t("Genel dosya işlemleri"))
