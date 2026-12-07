"""Sol Alt'a tek basışı algılayan düşük seviye klavye/fare kancası (hook).

Alt'a basılıp başka bir tuşa/fare tuşuna basılmadan kısa süre içinde bırakılırsa
`basilinca` çağrılır. Bu durumda gerçek Alt bırakma olayı engellenir ve yerine
[maske tuşu basış, maske tuşu bırakış, Alt bırakış] enjekte edilir; böylece
Windows bunu bir Alt kombinasyonu sanar ve pencerelerin menü çubuğu açılmaz.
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


def _maskeli_alt_birak() -> None:
    dizi = (INPUT * 3)(
        _tus_girdisi(VK_MASK, False),
        _tus_girdisi(VK_MASK, True),
        _tus_girdisi(VK_LMENU, True),
    )
    user32.SendInput(3, dizi, ctypes.sizeof(INPUT))


def _basili_mi(vk: int) -> bool:
    return bool(user32.GetAsyncKeyState(vk) & 0x8000)


class AltBasisKancasi:
    """Kancayı ayrı bir iş parçacığında çalıştırır.

    basilinca(): Alt'a tek basış algılandığında kanca iş parçacığından çağrılır; hızlı dönmeli.
    islensin_mi(): False dönerse olay hiç işlenmez (duraklatma, tam ekran vb.).
    """

    def __init__(
        self,
        basilinca: Callable[[], None],
        en_uzun_ms: Callable[[], int],
        islensin_mi: Callable[[], bool] = lambda: True,
    ) -> None:
        self.basilinca = basilinca
        self.en_uzun_ms = en_uzun_ms
        self.islensin_mi = islensin_mi
        self._is_parcacigi: threading.Thread | None = None
        self._is_parcacigi_kimligi = 0
        self._klavye_kancasi = None
        self._fare_kancasi = None
        # durum
        self._alt_basili = False
        self._kirli = False  # Alt basılıyken başka tuş/fare olayı geldi mi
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
        modul = kernel32.GetModuleHandleW(None)
        self._klavye_kancasi = user32.SetWindowsHookExW(WH_KEYBOARD_LL, self._klavye_islevi, modul, 0)
        self._fare_kancasi = user32.SetWindowsHookExW(WH_MOUSE_LL, self._fare_islevi, modul, 0)
        if not self._klavye_kancasi:
            log.error("Klavye kancası kurulamadı: %s", ctypes.get_last_error())
        else:
            log.info("Klavye kancası kuruldu")
        self._hazir.set()
        mesaj = wt.MSG()
        while user32.GetMessageW(ctypes.byref(mesaj), None, 0, 0) > 0:
            user32.TranslateMessage(ctypes.byref(mesaj))
            user32.DispatchMessageW(ctypes.byref(mesaj))
        if self._klavye_kancasi:
            user32.UnhookWindowsHookEx(self._klavye_kancasi)
        if self._fare_kancasi:
            user32.UnhookWindowsHookEx(self._fare_kancasi)
        self._klavye_kancasi = self._fare_kancasi = None
        log.info("Kanca kaldırıldı")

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
        basis = mesaj in (WM_KEYDOWN, WM_SYSKEYDOWN)
        birakis = mesaj in (WM_KEYUP, WM_SYSKEYUP)

        if vk == VK_LMENU:
            if basis:
                if not self._alt_basili:  # tuş tekrarlarını yok say
                    self._alt_basili = True
                    self._basis_ani = time.monotonic()
                    # Ctrl/Shift/Win zaten basılıysa bu bir kombinasyondur
                    self._kirli = any(_basili_mi(k) for k in (VK_CONTROL, VK_SHIFT, VK_LWIN, VK_RWIN))
                return False
            if birakis and self._alt_basili:
                self._alt_basili = False
                gecen_ms = (time.monotonic() - self._basis_ani) * 1000
                if self._kirli or gecen_ms > self.en_uzun_ms():
                    return False
                if not self.islensin_mi():
                    return False
                _maskeli_alt_birak()
                try:
                    self.basilinca()
                except Exception:
                    log.exception("basilinca hatası")
                return True
            return False

        if self._alt_basili and basis:
            self._kirli = True
        return False

    def _fare_geri_cagrisi(self, n_code: int, w_param: int, l_param: int) -> int:
        if n_code == 0 and self._alt_basili and w_param in (
            WM_LBUTTONDOWN,
            WM_RBUTTONDOWN,
            WM_MBUTTONDOWN,
            WM_XBUTTONDOWN,
            WM_MOUSEWHEEL,
            WM_MOUSEHWHEEL,
        ):
            self._kirli = True
        return user32.CallNextHookEx(None, n_code, w_param, l_param)
