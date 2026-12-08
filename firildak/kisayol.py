"""Sol Alt'a tek basışı ve Alt+Shift / Alt+Ctrl kısa basışlarını algılayan düşük seviye kanca.

Kısayol tuşları (sol Alt, Shift, Ctrl) arada başka bir tuşa/fare tuşuna basılmadan kısa süre
içinde bırakılırsa `basilinca(tur)` çağrılır (tur: ALT, ALT_SHIFT, ALT_CTRL). İlk bırakılan tuşun
gerçek olayı engellenir ve yerine [maske tuşu basış, maske tuşu bırakış, tuş bırakış] enjekte
edilir; böylece Windows bunu bir kombinasyon sanar: pencerelerin menü çubuğu açılmaz, Alt+Shift
klavye dili kısayolu da tetiklenmez.
"""
from __future__ import annotations

import ctypes
import logging
import threading
import time
from ctypes import wintypes as wt
from typing import Callable

log = logging.getLogger(__name__)

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

# Windows API sabitleri (adları belgelerdeki gibi)
WH_KEYBOARD_LL = 13
WH_MOUSE_LL = 14
WM_QUIT = 0x0012
WM_USER = 0x0400
WM_FARE_KANCASI_KUR = WM_USER + 1  # kendi iş parçacığı mesajlarımız
WM_FARE_KANCASI_KALDIR = WM_USER + 2
WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
WM_SYSKEYDOWN = 0x0104
WM_SYSKEYUP = 0x0105
WM_LBUTTONDOWN = 0x0201
WM_RBUTTONDOWN = 0x0204
WM_MBUTTONDOWN = 0x0207
WM_MOUSEWHEEL = 0x020A
WM_XBUTTONDOWN = 0x020B
WM_MOUSEHWHEEL = 0x020E

VK_SHIFT = 0x10
VK_CONTROL = 0x11
VK_LMENU = 0xA4
VK_LWIN = 0x5B
VK_RWIN = 0x5C
VK_MASK = 0xE8  # atanmamış tuş: menü maskesi

INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
SIHIRLI_DEGER = 0xC3F1C3F1  # kendi enjekte ettiğimiz olayları tanımak için

LRESULT = ctypes.c_ssize_t
ULONG_PTR = ctypes.c_size_t


class KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("vkCode", wt.DWORD),
        ("scanCode", wt.DWORD),
        ("flags", wt.DWORD),
        ("time", wt.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class MSLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("pt", wt.POINT),
        ("mouseData", wt.DWORD),
        ("flags", wt.DWORD),
        ("time", wt.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wt.LONG),
        ("dy", wt.LONG),
        ("mouseData", wt.DWORD),
        ("dwFlags", wt.DWORD),
        ("time", wt.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wt.WORD),
        ("wScan", wt.WORD),
        ("dwFlags", wt.DWORD),
        ("time", wt.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [("uMsg", wt.DWORD), ("wParamL", wt.WORD), ("wParamH", wt.WORD)]


class _INPUTUNION(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("hi", HARDWAREINPUT)]


class INPUT(ctypes.Structure):
    _anonymous_ = ("u",)
    _fields_ = [("type", wt.DWORD), ("u", _INPUTUNION)]


HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wt.WPARAM, wt.LPARAM)

user32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, wt.HINSTANCE, wt.DWORD]
user32.SetWindowsHookExW.restype = wt.HHOOK
user32.CallNextHookEx.argtypes = [wt.HHOOK, ctypes.c_int, wt.WPARAM, wt.LPARAM]
user32.CallNextHookEx.restype = LRESULT
user32.UnhookWindowsHookEx.argtypes = [wt.HHOOK]
user32.GetMessageW.argtypes = [ctypes.POINTER(wt.MSG), wt.HWND, wt.UINT, wt.UINT]
user32.PostThreadMessageW.argtypes = [wt.DWORD, wt.UINT, wt.WPARAM, wt.LPARAM]
user32.SendInput.argtypes = [wt.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
user32.GetAsyncKeyState.restype = ctypes.c_short
user32.MapVirtualKeyW.argtypes = [wt.UINT, wt.UINT]
kernel32.GetModuleHandleW.argtypes = [wt.LPCWSTR]
kernel32.GetModuleHandleW.restype = wt.HMODULE


def _tus_girdisi(vk: int, birakma: bool) -> INPUT:
    girdi = INPUT()
    girdi.type = INPUT_KEYBOARD
    girdi.ki.wVk = vk
    girdi.ki.wScan = user32.MapVirtualKeyW(vk, 0) & 0xFF
    girdi.ki.dwFlags = KEYEVENTF_KEYUP if birakma else 0
    girdi.ki.time = 0
    girdi.ki.dwExtraInfo = SIHIRLI_DEGER
    return girdi


# Kısayol türleri
ALT, ALT_SHIFT, ALT_CTRL = "alt", "alt_shift", "alt_ctrl"

VK_MENU = 0x12
VK_LSHIFT, VK_RSHIFT, VK_LCONTROL, VK_RCONTROL = 0xA0, 0xA1, 0xA2, 0xA3

# izlenen tuşlar → kısa ad (sağ Alt izlenmez: AltGr ile karakter yazımı bozulmasın)
IZLENEN_TUSLAR = {VK_LMENU: "alt", VK_LSHIFT: "shift", VK_RSHIFT: "shift", VK_SHIFT: "shift",
                  VK_LCONTROL: "ctrl", VK_RCONTROL: "ctrl", VK_CONTROL: "ctrl"}
KOMBINASYONLAR = {frozenset({"alt"}): ALT, frozenset({"alt", "shift"}): ALT_SHIFT,
                  frozenset({"alt", "ctrl"}): ALT_CTRL}
_GENEL_TUSLAR = ((VK_SHIFT, "shift"), (VK_CONTROL, "ctrl"), (VK_MENU, "alt"))


def _maskeli_birak(vk: int) -> None:
    dizi = (INPUT * 3)(
        _tus_girdisi(VK_MASK, False),
        _tus_girdisi(VK_MASK, True),
        _tus_girdisi(vk, True),
    )
    user32.SendInput(3, dizi, ctypes.sizeof(INPUT))


def _basili_mi(vk: int) -> bool:
    return bool(user32.GetAsyncKeyState(vk) & 0x8000)


class AltBasisKancasi:
    """Kancayı ayrı bir iş parçacığında çalıştırır.

    basilinca(tur): kısayol algılandığında kanca iş parçacığından çağrılır; hızlı dönmeli.
    islensin_mi(tur): False dönerse olay hiç işlenmez (duraklatma, tam ekran, kapalı kısayol).
    en_uzun_ms(): Alt'a tek basışta izin verilen süre; iki tuşlu kısayollarda iki katı.
    """

    def __init__(
        self,
        basilinca: Callable[[str], None],
        en_uzun_ms: Callable[[], int],
        islensin_mi: Callable[[str], bool] = lambda tur: True,
    ) -> None:
        self.basilinca = basilinca
        self.en_uzun_ms = en_uzun_ms
        self.islensin_mi = islensin_mi
        self._is_parcacigi: threading.Thread | None = None
        self._is_parcacigi_kimligi = 0
        self._klavye_kancasi = None
        self._fare_kancasi = None
        self._modul = None
        # bir basış hareketinin durumu (ilk kısayol tuşu basılınca başlar, hepsi bırakılınca biter)
        self._basili: set[int] = set()  # şu an basılı izlenen tuşlar (vk)
        self._kombinasyon: set[str] = set()  # hareket boyunca basılan tuş adları
        self._kirli = False  # arada başka tuş/fare olayı geldi mi
        self._birakma_basladi = False
        self._tur: str | None = None  # ilk bırakışta karar verilen kısayol
        self._basis_ani = 0.0
        # referansları canlı tut (çöp toplayıcı silmesin)
        self._klavye_islevi = HOOKPROC(self._klavye_geri_cagrisi)
        self._fare_islevi = HOOKPROC(self._fare_geri_cagrisi)
        self._hazir = threading.Event()

    # ------------------------------------------------------------ yaşam döngüsü
    def baslat(self) -> None:
        if self._is_parcacigi and self._is_parcacigi.is_alive():
            return
        self._hazir.clear()
        self._is_parcacigi = threading.Thread(target=self._calistir, name="AltBasisKancasi", daemon=True)
        self._is_parcacigi.start()
        self._hazir.wait(3)

    def durdur(self) -> None:
        if self._is_parcacigi_kimligi:
            user32.PostThreadMessageW(self._is_parcacigi_kimligi, WM_QUIT, 0, 0)
        if self._is_parcacigi:
            self._is_parcacigi.join(2)
        self._is_parcacigi = None
        self._is_parcacigi_kimligi = 0

    def _calistir(self) -> None:
        self._is_parcacigi_kimligi = kernel32.GetCurrentThreadId()
        self._modul = kernel32.GetModuleHandleW(None)
        self._klavye_kancasi = user32.SetWindowsHookExW(WH_KEYBOARD_LL, self._klavye_islevi, self._modul, 0)
        if not self._klavye_kancasi:
            log.error("Klavye kancası kurulamadı: %s", ctypes.get_last_error())
        else:
            log.info("Klavye kancası kuruldu")
        self._hazir.set()
        mesaj = wt.MSG()
        while user32.GetMessageW(ctypes.byref(mesaj), None, 0, 0) > 0:
            if not mesaj.hWnd and mesaj.message == WM_FARE_KANCASI_KUR:
                self._fare_kancasini_kur()
            elif not mesaj.hWnd and mesaj.message == WM_FARE_KANCASI_KALDIR:
                self._fare_kancasini_kaldir()
            else:
                user32.TranslateMessage(ctypes.byref(mesaj))
                user32.DispatchMessageW(ctypes.byref(mesaj))
        if self._klavye_kancasi:
            user32.UnhookWindowsHookEx(self._klavye_kancasi)
        self._fare_kancasini_kaldir()
        self._klavye_kancasi = None
        log.info("Kanca kaldırıldı")

    # Fare kancası yalnız kısayol tuşu basılıyken kurulu: her fare hareketi Python'a uğrayıp
    # GIL beklemesin (program meşgulken tüm sistemde fare takılmasın).
    def _fare_kancasini_kur(self) -> None:
        if self._basili and not self._fare_kancasi:
            self._fare_kancasi = user32.SetWindowsHookExW(WH_MOUSE_LL, self._fare_islevi, self._modul, 0)

    def _fare_kancasini_kaldir(self) -> None:
        if self._fare_kancasi:
            user32.UnhookWindowsHookEx(self._fare_kancasi)
            self._fare_kancasi = None

    def _fare_kancasi_iste(self, kur: bool) -> None:
        if self._is_parcacigi_kimligi:
            user32.PostThreadMessageW(self._is_parcacigi_kimligi,
                                      WM_FARE_KANCASI_KUR if kur else WM_FARE_KANCASI_KALDIR, 0, 0)

    # ------------------------------------------------------------ geri çağrılar
    def _klavye_geri_cagrisi(self, n_code: int, w_param: int, l_param: int) -> int:
        if n_code == 0:
            try:
                tus = ctypes.cast(l_param, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
                if tus.dwExtraInfo != SIHIRLI_DEGER and self._tus_isle(tus.vkCode, w_param):
                    return 1  # olayı engelle
            except Exception:  # kanca asla patlamamalı
                log.exception("Kanca hatası")
        return user32.CallNextHookEx(None, n_code, w_param, l_param)

    def _tus_isle(self, vk: int, mesaj: int) -> bool:
        """True dönerse gerçek tuş olayı engellenir."""
        basis = mesaj in (WM_KEYDOWN, WM_SYSKEYDOWN)
        birakis = mesaj in (WM_KEYUP, WM_SYSKEYUP)
        ad = IZLENEN_TUSLAR.get(vk)

        if ad is None:  # kısayol tuşu değil
            if basis and self._basili:
                self._kirli = True
            return False

        if basis:
            if vk in self._basili:  # tuş tekrarı
                return False
            if not self._basili:  # yeni hareket
                self._kombinasyon = set()
                self._birakma_basladi = False
                self._tur = None
                self._basis_ani = time.monotonic()
                # Win ya da bizim görmediğimiz bir değiştirici tuş zaten basılıysa bu başka bir kombinasyondur
                self._kirli = _basili_mi(VK_LWIN) or _basili_mi(VK_RWIN) or any(
                    _basili_mi(genel) for genel, genel_ad in _GENEL_TUSLAR if genel_ad != ad)
                self._fare_kancasi_iste(True)
            elif self._birakma_basladi:  # bırakmaya başladıktan sonra yeniden basıldı
                self._kirli = True
            self._basili.add(vk)
            self._kombinasyon.add(ad)
            return False

        if not birakis or vk not in self._basili:
            return False
        engelle = False
        if not self._birakma_basladi:  # ilk bırakış: kısayol mu, karar ver
            self._birakma_basladi = True
            tur = KOMBINASYONLAR.get(frozenset(self._kombinasyon))
            gecen_ms = (time.monotonic() - self._basis_ani) * 1000
            sinir = self.en_uzun_ms() * (1 if tur == ALT else 2)
            if not self._kirli and tur and gecen_ms <= sinir and self.islensin_mi(tur):
                self._tur = tur
                _maskeli_birak(vk)
                engelle = True
            else:
                self._kirli = True
        self._basili.discard(vk)
        if not self._basili:  # hareket bitti
            self._fare_kancasi_iste(False)
            tur, temiz = self._tur, not self._kirli
            self._tur = None
            self._birakma_basladi = False
            if tur and temiz:
                try:
                    self.basilinca(tur)
                except Exception:
                    log.exception("basilinca hatası")
        return engelle

    def _fare_geri_cagrisi(self, n_code: int, w_param: int, l_param: int) -> int:
        if n_code == 0 and self._basili and w_param in (
            WM_LBUTTONDOWN,
            WM_RBUTTONDOWN,
            WM_MBUTTONDOWN,
            WM_XBUTTONDOWN,
            WM_MOUSEWHEEL,
            WM_MOUSEHWHEEL,
        ):
            self._kirli = True
        return user32.CallNextHookEx(None, n_code, w_param, l_param)
