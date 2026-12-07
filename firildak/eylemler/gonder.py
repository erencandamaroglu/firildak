"""Seçili dosya/klasörleri kayıtlı hedef klasörlere taşıma veya kopyalama."""
from __future__ import annotations

import os
import shutil
from pathlib import Path

from ..araclar import benzersiz_yol
from ..ayarlar import ayarlar
from ..ceviri import _t
from ..isler import Gorev, GorevSonucu
from .menu import Eylem

PARCA_BOYUTU = 4 * 1024 * 1024
EN_COK_HEDEF = 10
# Aktarım kipleri; settings.json'daki "send_default" değeriyle aynı (uyumluluk için İngilizce)
TASI, KOPYALA = "move", "copy"


# ------------------------------------------------------------------ hedefler
def hedefler(sadece_var_olan: bool = True) -> list[tuple[str, Path]]:
    sonuc = []
    for kayit in ayarlar.al("destinations") or []:
        yol = Path(kayit.get("path", ""))
        if not sadece_var_olan or yol.is_dir():
            sonuc.append((kayit.get("name") or yol.name or str(yol), yol))
    return sonuc


def _anahtar(yol) -> str:
    return os.path.normcase(str(Path(yol).resolve()))


def hedef_mi(yol: Path) -> bool:
    anahtar = _anahtar(yol)
    return any(_anahtar(k.get("path", "")) == anahtar for k in ayarlar.al("destinations") or [])


def hedef_kaldir(yol: Path) -> bool:
    kayitlar = list(ayarlar.al("destinations") or [])
    anahtar = _anahtar(yol)
    kalan = [k for k in kayitlar if _anahtar(k.get("path", "")) != anahtar]
    if len(kalan) == len(kayitlar):
        return False
    ayarlar.ata("destinations", kalan)
    return True


def hedef_ekle(yol: Path, ad: str | None = None) -> bool:
    """Hedef ekler; zaten varsa False döner."""
    kayitlar = list(ayarlar.al("destinations") or [])
    if hedef_mi(yol):
        return False
    kayitlar.append({"name": ad or Path(yol).name or str(yol), "path": str(Path(yol).resolve())})
    ayarlar.ata("destinations", kayitlar)
    return True


# ------------------------------------------------------------------ aktarım
def _surucu(yol: Path) -> str:
    return os.path.splitdrive(str(yol))[0].lower()


def _boyut(yol: Path) -> int:
    if yol.is_file():
        return yol.stat().st_size
    toplam = 0
    for kok, _klasorler, dosyalar in os.walk(yol):
        for dosya in dosyalar:
            try:
                toplam += (Path(kok) / dosya).stat().st_size
            except OSError:
                pass
    return toplam


def _dosya_kopyala(kaynak: Path, hedef: Path, gorev: Gorev, ilerlet) -> None:
    try:
        with open(kaynak, "rb") as giris, open(hedef, "xb") as cikis:  # 'x': asla üzerine yazma
            while parca := giris.read(PARCA_BOYUTU):
                gorev.denetle()
                cikis.write(parca)
                ilerlet(len(parca))
        shutil.copystat(kaynak, hedef)
    except BaseException:
        hedef.unlink(missing_ok=True)
        raise


def _agac_kopyala(kaynak: Path, hedef: Path, gorev: Gorev, ilerlet) -> None:
    hedef.mkdir()  # benzersiz_yol sayesinde yeni klasör
    try:
        for kok, _klasorler, dosyalar in os.walk(kaynak):
            goreli = Path(kok).relative_to(kaynak)
            (hedef / goreli).mkdir(parents=True, exist_ok=True)
            for dosya in dosyalar:
                _dosya_kopyala(Path(kok) / dosya, hedef / goreli / dosya, gorev, ilerlet)
        shutil.copystat(kaynak, hedef)
    except BaseException:
        shutil.rmtree(hedef, ignore_errors=True)  # yarım kopyayı temizle (kendi oluşturduğumuz klasör)
        raise


def aktar(dosyalar: list[Path], hedef: Path, kip: str, gorev: Gorev) -> GorevSonucu:
    """kip: TASI ('move') veya KOPYALA ('copy'). Hedefte aynı ad varsa 'ad (1)' olur."""
    hedef = Path(hedef).resolve()
    if not hedef.is_dir():
        raise RuntimeError(_t("Hedef klasör bulunamadı:") + f"\n{hedef}")

    plan: list[Path] = []
    atlananlar: list[str] = []
    for kaynak in dosyalar:
        k = Path(kaynak).resolve()
        if not k.exists():
            atlananlar.append(_t("{ad}: bulunamadı", ad=k.name))
        elif kip == TASI and k.parent == hedef:
            atlananlar.append(_t("{ad}: zaten bu klasörde", ad=k.name))
        elif k.is_dir() and (hedef == k or k in hedef.parents):
            atlananlar.append(_t("{ad}: klasör kendi içine gönderilemez", ad=k.name))
        else:
            plan.append(k)
    if not plan:
        raise RuntimeError("\n".join(atlananlar) or _t("Gönderilecek dosya yok"))

    # aynı sürücüde taşıma anında olur; diğerleri bayt bayt kopyalanır
    def aninda_mi(k: Path) -> bool:
        return kip == TASI and _surucu(k) == _surucu(hedef)

    gorev.durum_ata(_t("Hazırlanıyor…"))
    toplam = sum(_boyut(k) for k in plan if not aninda_mi(k))
    biten = 0

    def ilerlet(bayt: int) -> None:
        nonlocal biten
        biten += bayt
        if toplam:
            gorev.ilerleme_ata(biten / toplam)

    ciktilar: list[Path] = []
    for i, k in enumerate(plan):
        gorev.denetle()
        gorev.durum_ata(f"{i + 1}/{len(plan)}: {k.name}")
        varis = benzersiz_yol(hedef / k.name)
        tasindi = False
        if aninda_mi(k):
            try:
                os.rename(k, varis)
                tasindi = True
            except OSError:
                tasindi = False  # farklı birim (bağlama noktası vb.): kopyala + sil
        if not tasindi:
            if k.is_dir():
                _agac_kopyala(k, varis, gorev, ilerlet)
            else:
                _dosya_kopyala(k, varis, gorev, ilerlet)
            if kip == TASI:
                if k.is_dir():
                    shutil.rmtree(k)
                else:
                    k.unlink()
        ciktilar.append(varis)
        if not toplam:
            gorev.ilerleme_ata((i + 1) / len(plan))

    if kip == TASI:
        mesaj = _t("{sayi} öğe taşındı → {hedef}", sayi=len(ciktilar), hedef=hedef.name or hedef)
    else:
        mesaj = _t("{sayi} öğe kopyalandı → {hedef}", sayi=len(ciktilar), hedef=hedef.name or hedef)
    if atlananlar:
        mesaj += "\n" + _t("Atlananlar:") + "\n" + "\n".join(atlananlar[:5])
    return GorevSonucu(yollar=ciktilar, mesaj=mesaj)


# ------------------------------------------------------------------ menü
def _fiil(kip: str) -> str:
    return _t("taşı") if kip == TASI else _t("kopyala")


def _diger(kip: str) -> str:
    return KOPYALA if kip == TASI else TASI


def _gorev_basligi(adet: int, hedef_adi, kip: str) -> str:
    return _t("{sayi} öğe → {hedef} ({islem})", sayi=adet, hedef=hedef_adi, islem=_fiil(kip))


def _cift(dosyalar: list[Path], ad: str, hedef: Path, varsayilan_kip: str) -> Eylem:
    """Tıklama varsayılan işlemi, Ctrl+tıklama diğerini yapar."""

    def eylem(kip: str) -> Eylem:
        return Eylem(
            ad, "📁",
            islem=lambda g, k=kip: aktar(dosyalar, hedef, k, g),
            baslik=_gorev_basligi(len(dosyalar), ad, kip),
            ipucu=f"{_fiil(kip).capitalize()}\nCtrl: {_fiil(_diger(kip))}",
        )

    sonuc = eylem(varsayilan_kip)
    sonuc.ctrl_ile = eylem(_diger(varsayilan_kip))
    return sonuc


def grup_kur(baglam, hizmet) -> Eylem:
    dosyalar = baglam.dosyalar
    kip = ayarlar.al("send_default", TASI)
    alt = [_cift(dosyalar, ad, yol, kip) for ad, yol in hedefler()[:EN_COK_HEDEF]]

    def gozat(k: str):
        def calis():
            klasor = hizmet.klasor_sec(_t("Hedef klasörü seçin"))
            if klasor:
                hizmet.gorev_baslat(_gorev_basligi(len(dosyalar), klasor.name or klasor, k),
                                    lambda g: aktar(dosyalar, klasor, k, g))
        return calis

    def ekle():
        klasor = hizmet.klasor_sec(_t("Kısayol olarak eklenecek klasör"))
        if klasor:
            if hedef_ekle(klasor):
                hizmet.bildir(_t("Hedef eklendi"), f"{klasor}\n" + _t("Artık Gönder menüsünde görünecek."))
            else:
                hizmet.bildir(_t("Zaten ekli"), str(klasor))

    gozat_eylemi = Eylem(_t("Gözat…"), "🔍", aninda=gozat(kip),
                         ipucu=_t("Klasör seç ve gönder") + "\nCtrl: " + _fiil(_diger(kip)))
    gozat_eylemi.ctrl_ile = Eylem(_t("Gözat…"), "🔍", aninda=gozat(_diger(kip)),
                                  ipucu=_t("Klasör seç ve {islem}", islem=_fiil(_diger(kip))))
    alt.append(gozat_eylemi)
    alt.append(Eylem(_t("Hedef ekle"), "➕", aninda=ekle, ipucu=_t("Kısayol klasör ekle")))
    alt.append(Eylem(_t("Düzenle"), "⚙️", aninda=hizmet.ayarlari_ac,
                     ipucu=_t("Hedefleri sil,\nyeniden adlandır, sırala")))
    return Eylem(_t("Gönder"), "📤", alt=alt,
                 ipucu=_t("Kayıtlı klasöre {islem}", islem=_fiil(kip)) + "\nCtrl: " + _fiil(_diger(kip)))


def sabitleme_eylemi(baglam, hizmet) -> Eylem | None:
    """Tek klasör seçiliyse: listede değilse 'Hedef yap', listedeyse 'Hedefi kaldır'."""
    if len(baglam.dosyalar) != 1 or not baglam.dosyalar[0].is_dir():
        return None
    klasor = baglam.dosyalar[0]

    if hedef_mi(klasor):
        def kaldir():
            hedef_kaldir(klasor)
            hizmet.bildir(_t("Hedef kaldırıldı"), f"{klasor}\n" + _t("Artık Gönder menüsünde görünmeyecek."))

        return Eylem(_t("Hedefi\nkaldır"), "✖️", aninda=kaldir, ipucu=_t("Bu klasörü Gönder\nlistesinden çıkar"))

    def ekle():
        if hedef_ekle(klasor):
            hizmet.bildir(_t("Hedef eklendi"), f"{klasor}\n" + _t("Artık Gönder menüsünde görünecek."))
        else:
            hizmet.bildir(_t("Zaten ekli"), str(klasor))

    return Eylem(_t("Hedef yap"), "📌", aninda=ekle, ipucu=_t("Bu klasörü Gönder\nlistesine ekle"))
