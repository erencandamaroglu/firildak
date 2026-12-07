"""Arayüz dili. Kodda Türkçe metinler anahtardır; _t() seçili dil İngilizce ise karşılığını döndürür.

Kullanım: _t('{sayi} dosya başarısız', sayi=3). Yeni metin eklerken İngilizcesini ceviri_en.py'ye yazın;
tests/test_ceviri.py eksik çeviriyi ve yer tutucu uyuşmazlığını yakalar.
"""
from __future__ import annotations

from .ceviri_en import INGILIZCE

DILLER = (("Sistem dili", ""), ("Türkçe", "tr"), ("English", "en"))
_dil = "tr"


def dil_ayarla(dil: str) -> None:
    """dil: 'tr', 'en' ya da '' (Windows diline göre)."""
    global _dil
    if not dil:
        dil = sistem_dili()
    _dil = dil if dil in ("tr", "en") else "tr"


def dil_kodu() -> str:
    return _dil


def sistem_dili() -> str:
    """Windows dili Türkçe ise 'tr', değilse 'en'."""
    import locale

    try:
        import ctypes

        kimlik = ctypes.windll.kernel32.GetUserDefaultUILanguage()
        return "tr" if (kimlik & 0x3FF) == 0x1F else "en"  # LANG_TURKISH
    except (AttributeError, OSError):
        ad = (locale.getlocale()[0] or "").lower()
        return "tr" if ad.startswith(("tr", "turkish")) else "en"


def _t(metin: str, **degerler) -> str:
    if _dil == "en":
        metin = INGILIZCE.get(metin, metin)
    return metin.format(**degerler) if degerler else metin


def yuzde(sayi: int | float) -> str:
    """Yüzde: Türkçede %25, İngilizcede 25%."""
    return f"{sayi:g}%" if _dil == "en" else f"%{sayi:g}"
