"""Tetiklenme anındaki bağlamı tespit eder: Gezgin/masaüstü seçimi veya pano içeriği."""
from __future__ import annotations

import ctypes
import logging
import re
from ctypes import wintypes as wt
from dataclasses import dataclass, field
from pathlib import Path

log = logging.getLogger(__name__)

user32 = ctypes.WinDLL("user32", use_last_error=True)
user32.GetForegroundWindow.restype = wt.HWND
user32.GetClassNameW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
user32.GetWindowTextW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
user32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT)]
user32.MonitorFromWindow.argtypes = [wt.HWND, wt.DWORD]
user32.MonitorFromWindow.restype = wt.HMONITOR
user32.GetAncestor.argtypes = [wt.HWND, wt.UINT]
user32.GetAncestor.restype = wt.HWND


class MONITORINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wt.DWORD),
        ("rcMonitor", wt.RECT),
        ("rcWork", wt.RECT),
        ("dwFlags", wt.DWORD),
    ]


user32.GetMonitorInfoW.argtypes = [wt.HMONITOR, ctypes.POINTER(MONITORINFO)]

GEZGIN_SINIFLARI = {"CabinetWClass", "ExploreWClass"}
MASAUSTU_SINIFLARI = {"Progman", "WorkerW"}

URL_DESENI = re.compile(r"^https?://[^\s<>\"']+$", re.IGNORECASE)

# (kimlik, alan adları, görünen ad, simge)
PLATFORMLAR = [
    ("youtube", ("youtube.com", "youtu.be", "music.youtube.com"), "YouTube", "▶️"),
    ("instagram", ("instagram.com",), "Instagram", "📸"),
    ("facebook", ("facebook.com", "fb.watch", "fb.com"), "Facebook", "📘"),
    ("tiktok", ("tiktok.com",), "TikTok", "🎵"),
    ("twitter", ("twitter.com", "x.com"), "X / Twitter", "🐦"),
    ("vimeo", ("vimeo.com",), "Vimeo", "🎞️"),
    ("reddit", ("reddit.com", "redd.it"), "Reddit", "👽"),
    ("twitch", ("twitch.tv",), "Twitch", "🎮"),
    ("soundcloud", ("soundcloud.com",), "SoundCloud", "☁️"),
    ("dailymotion", ("dailymotion.com", "dai.ly"), "Dailymotion", "📺"),
    ("pinterest", ("pinterest.com", "pin.it"), "Pinterest", "📌"),
]

# Bağlam türleri
DOSYALAR, BAGLANTI, METIN, PANO_RESMI, YOK = "dosyalar", "baglanti", "metin", "pano_resmi", "yok"


@dataclass
class Baglam:
    tur: str = YOK  # dosyalar | baglanti | metin | pano_resmi | yok
    dosyalar: list[Path] = field(default_factory=list)
    baglanti: str = ""
    metin: str = ""
    pencere: int = 0
    kaynak: str = ""  # gezgin | masaustu | pano
    klasor: Path | None = None  # ön plandaki Gezgin penceresinde açık klasör (istenirse doldurulur)

    @property
    def platform(self) -> tuple[str, str, str]:
        """(kimlik, ad, simge)"""
        return platform_bul(self.baglanti)


def platform_bul(baglanti: str) -> tuple[str, str, str]:
    sunucu = re.sub(r"^https?://", "", baglanti, flags=re.I).split("/")[0].lower()
    sunucu = sunucu.split("@")[-1].split(":")[0]
    for kimlik, alanlar, ad, simge in PLATFORMLAR:
        if any(sunucu == a or sunucu.endswith("." + a) for a in alanlar):
            return kimlik, ad, simge
    return "web", sunucu or "Web", "🌐"


# ------------------------------------------------------------------ pencere
def on_plan_penceresi() -> int:
    return user32.GetForegroundWindow() or 0


def sinif_adi(pencere: int) -> str:
    tampon = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(pencere, tampon, 256)
    return tampon.value


def pencere_metni(pencere: int) -> str:
    tampon = ctypes.create_unicode_buffer(512)
    user32.GetWindowTextW(pencere, tampon, 512)
    return tampon.value


def tam_ekran_mi(pencere: int) -> bool:
    """Ön plan penceresi monitörün tamamını kaplıyor mu (oyun, tam ekran video)."""
    if not pencere:
        return False
    pencere = user32.GetAncestor(pencere, 2) or pencere  # GA_ROOT
    if sinif_adi(pencere) in MASAUSTU_SINIFLARI | {"Shell_TrayWnd"}:
        return False
    dortgen = wt.RECT()
    if not user32.GetWindowRect(pencere, ctypes.byref(dortgen)):
        return False
    monitor = user32.MonitorFromWindow(pencere, 2)  # MONITOR_DEFAULTTONEAREST
    bilgi = MONITORINFO()
    bilgi.cbSize = ctypes.sizeof(MONITORINFO)
    if not user32.GetMonitorInfoW(monitor, ctypes.byref(bilgi)):
        return False
    m = bilgi.rcMonitor
    return (
        dortgen.left <= m.left
        and dortgen.top <= m.top
        and dortgen.right >= m.right
        and dortgen.bottom >= m.bottom
    )


# ------------------------------------------------------------------ Gezgin
def _ogeleri_yollara(ogeler) -> list[Path]:
    yollar: list[Path] = []
    for i in range(ogeler.Count):
        try:
            yol = ogeler.Item(i).Path
            if yol and Path(yol).exists():
                yollar.append(Path(yol))
        except Exception:
            pass
    return yollar


def gezgin_secimi(pencere: int) -> tuple[list[Path], str]:
    """Ön plandaki Gezgin penceresinde veya masaüstünde seçili dosyalar.

    COM kullandığı için CoInitialize yapılmış bir iş parçacığında çağrılmalıdır.
    """
    pencere = user32.GetAncestor(pencere, 2) or pencere
    sinif = sinif_adi(pencere)
    if sinif not in GEZGIN_SINIFLARI | MASAUSTU_SINIFLARI:
        return [], ""

    import pythoncom
    import win32com.client
    from win32com.client import VARIANT

    kabuk = win32com.client.Dispatch("Shell.Application")
    pencereler = kabuk.Windows()

    if sinif in MASAUSTU_SINIFLARI:
        try:
            cikis_pencere = VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
            masaustu = pencereler.FindWindowSW(
                VARIANT(pythoncom.VT_I4, 0),  # CSIDL_DESKTOP
                VARIANT(pythoncom.VT_EMPTY, None),
                8,  # SWC_DESKTOP
                cikis_pencere,
                1,  # SWFO_NEEDDISPATCH
            )
            return _ogeleri_yollara(masaustu.Document.SelectedItems()), "masaustu"
        except Exception:
            log.exception("Masaüstü seçimi okunamadı")
            return [], ""

    sekmeler = _gezgin_sekmeleri(pencereler, pencere)
    if not sekmeler:
        return [], ""
    for p in sekmeler:
        try:
            yollar = _ogeleri_yollara(p.Document.SelectedItems())
            if yollar:
                return yollar, "gezgin"
        except Exception:
            continue
    return [], "gezgin"


def _gezgin_sekmeleri(pencereler, pencere: int) -> list:
    """Verilen HWND'nin Gezgin sekmeleri; birden çok sekme varsa (Windows 11) önce etkin olan."""
    adaylar = []
    for p in pencereler:
        try:
            if int(p.HWND) == pencere:
                adaylar.append(p)
        except Exception:
            continue
    if len(adaylar) > 1:
        baslik = pencere_metni(pencere)
        for p in adaylar:
            try:
                ad = p.Document.Folder.Title
                if ad and baslik.startswith(ad):
                    return [p]
            except Exception:
                continue
    return adaylar


def _gezgin_sekmesi(pencere: int):
    """Ön plandaki Gezgin penceresinin etkin sekmesi (COM nesnesi) ya da None."""
    pencere = user32.GetAncestor(pencere, 2) or pencere
    if not pencere or sinif_adi(pencere) not in GEZGIN_SINIFLARI:
        return None
    import win32com.client

    sekmeler = _gezgin_sekmeleri(win32com.client.Dispatch("Shell.Application").Windows(), pencere)
    return sekmeler[0] if sekmeler else None


def gezgin_klasoru(pencere: int) -> Path | None:
    """Gezgin penceresinde açık olan klasör (dosya sistemi dışı konumlarda None). COM gerekir."""
    try:
        sekme = _gezgin_sekmesi(pencere)
        yol = sekme.Document.Folder.Self.Path if sekme is not None else ""
    except Exception:
        log.exception("Gezgin klasörü okunamadı")
        return None
    return Path(yol) if yol and Path(yol).is_dir() else None


def gezgini_yonlendir(pencere: int, klasor: Path) -> bool:
    """Gezgin penceresini (etkin sekmesini) başka klasöre götürür; olmazsa False.

    Kendi iş parçacığında COM'u açıp kapatır.
    """
    import pythoncom

    pythoncom.CoInitialize()
    try:
        sekme = _gezgin_sekmesi(pencere)
        if sekme is None:
            return False
        sekme.Navigate2(str(klasor))
        return True
    except Exception:
        log.exception("Gezgin yönlendirilemedi")
        return False
    finally:
        pythoncom.CoUninitialize()


def kabuk_baglamini_coz(pencere: int, klasor_de: bool = False) -> Baglam:
    """İşçi iş parçacığında çalışır: sadece Gezgin/masaüstü kısmını çözer.

    klasor_de=True: Gezgin'de açık klasörü de okur (Baglam.klasor).
    """
    import pythoncom

    pythoncom.CoInitialize()
    klasor = None
    try:
        dosyalar, kaynak = gezgin_secimi(pencere)
        if klasor_de and kaynak == "gezgin":
            klasor = gezgin_klasoru(pencere)
    except Exception:
        log.exception("Seçim okunamadı")
        dosyalar, kaynak = [], ""
    finally:
        pythoncom.CoUninitialize()
    tur = DOSYALAR if dosyalar else YOK
    return Baglam(tur=tur, dosyalar=dosyalar, pencere=pencere, kaynak=kaynak, klasor=klasor)


def panodan_doldur(baglam: Baglam) -> Baglam:
    """Ana (Qt) iş parçacığında çağrılır: dosya seçimi yoksa panoya bakar."""
    if baglam.tur == DOSYALAR:
        return baglam
    from PyQt6.QtWidgets import QApplication

    veri = QApplication.clipboard().mimeData()
    if veri is None:
        return baglam
    if veri.hasUrls():
        dosyalar = [Path(u.toLocalFile()) for u in veri.urls() if u.isLocalFile()]
        dosyalar = [d for d in dosyalar if d.exists()]
        if dosyalar:
            baglam.tur, baglam.dosyalar, baglam.kaynak = DOSYALAR, dosyalar, "pano"
            return baglam
    if veri.hasText():
        metin = veri.text().strip()
        if metin and URL_DESENI.match(metin):
            baglam.tur, baglam.baglanti, baglam.kaynak = BAGLANTI, metin, "pano"
            return baglam
    if veri.hasImage():
        baglam.tur, baglam.kaynak = PANO_RESMI, "pano"
        return baglam
    if veri.hasText():
        metin = veri.text()
        if metin.strip():
            baglam.tur, baglam.metin, baglam.kaynak = METIN, metin, "pano"
    return baglam
