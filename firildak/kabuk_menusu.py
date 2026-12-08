"""Gezgin sağ tık menüsüne "Fırıldak'a ekle" komutları (HKCU; yönetici izni gerekmez).

Klasik kabuk fiilleri (shell verb) kullanılır. Windows 11'in kısa sağ tık menüsünde değil,
"Daha fazla seçenek göster" (Shift+sağ tık) menüsünde görünürler; kısa menüye girmek için
imzalı bir MSIX paketi gerekir.

Komut `main.py --ekle "<yol>"` çalıştırır; açık Fırıldak'a haber verilir (main.py).
"""
from __future__ import annotations

import logging
import sys
import winreg

from .ceviri import _t

log = logging.getLogger(__name__)

TABAN = r"Software\Classes"
FIIL = "Firildak.Ekle"

KLASOR, PROGRAM = "klasor", "program"
# kabuk sınıfı → (liste türü, komut argümanı)
HEDEFLER = {
    "Directory": (KLASOR, "%1"),
    r"Directory\Background": (KLASOR, "%V"),  # klasörün boş alanına sağ tık: açık klasör
    "Drive": (KLASOR, "%1"),
    "exefile": (PROGRAM, "%1"),
    "lnkfile": (PROGRAM, "%1"),
    "batfile": (PROGRAM, "%1"),
    "cmdfile": (PROGRAM, "%1"),
    "InternetShortcut": (PROGRAM, "%1"),
    "mscfile": (PROGRAM, "%1"),
}


def _etiket(sinif: str, tur: str) -> str:
    if sinif == r"Directory\Background":
        return _t("Bu klasörü Fırıldak'a ekle (Alt+Ctrl)")
    if tur == KLASOR:
        return _t("Fırıldak klasörlerine ekle (Alt+Ctrl)")
    return _t("Fırıldak programlarına ekle (Alt+Shift)")


def _simge() -> str:
    from .araclar import uygulama_klasoru

    if getattr(sys, "frozen", False):
        return f'"{sys.executable}",0'
    return str(uygulama_klasoru() / "varliklar" / "simge.ico")


def _anahtar(sinif: str, taban: str) -> str:
    return rf"{taban}\{sinif}\shell\{FIIL}"


def kaydet(taban: str = TABAN) -> None:
    """Komutları yazar (etiketler o anki dilde). Her açılışta çağrılır: program yolu değişse de güncel kalır."""
    from .ayarlar import baslatma_komutu

    komut_basi = baslatma_komutu()
    for sinif, (tur, arguman) in HEDEFLER.items():
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, _anahtar(sinif, taban)) as anahtar:
            winreg.SetValueEx(anahtar, "", 0, winreg.REG_SZ, _etiket(sinif, tur))
            winreg.SetValueEx(anahtar, "Icon", 0, winreg.REG_SZ, _simge())
            winreg.SetValueEx(anahtar, "MultiSelectModel", 0, winreg.REG_SZ, "Player")
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, _anahtar(sinif, taban) + r"\command") as komut:
            winreg.SetValueEx(komut, "", 0, winreg.REG_SZ, f'{komut_basi} --ekle "{arguman}"')


def kaldir(taban: str = TABAN) -> None:
    for sinif in HEDEFLER:
        for alt in (r"\command", ""):
            try:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, _anahtar(sinif, taban) + alt)
            except FileNotFoundError:
                pass


def kayitli_mi(taban: str = TABAN) -> bool:
    try:
        winreg.OpenKey(winreg.HKEY_CURRENT_USER, _anahtar("Directory", taban)).Close()
        return True
    except OSError:
        return False


def guncelle(acik: bool) -> None:
    """Ayara göre ekler ya da kaldırır; hata programı durdurmaz."""
    try:
        if acik:
            kaydet()
        elif kayitli_mi():
            kaldir()
    except OSError:
        log.exception("Sağ tık menüsü güncellenemedi")
