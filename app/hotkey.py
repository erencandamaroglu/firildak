"""Sol Alt'a tek basışı algılayan düşük seviye klavye/fare hook'u.

Alt'a basılıp başka bir tuşa/fare tuşuna basılmadan kısa süre içinde bırakılırsa
`on_tap` çağrılır. Bu durumda gerçek Alt bırakma olayı engellenir ve yerine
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
MAGIC = 0xC3F1C3F1  # kendi enjekte ettiğimiz olayları tanımak için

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


def _key_input(vk: int, up: bool) -> INPUT:
    inp = INPUT()
    inp.type = INPUT_KEYBOARD
    inp.ki.wVk = vk
    inp.ki.wScan = user32.MapVirtualKeyW(vk, 0) & 0xFF
    inp.ki.dwFlags = KEYEVENTF_KEYUP if up else 0
    inp.ki.time = 0
    inp.ki.dwExtraInfo = MAGIC
    return inp


def _send_masked_alt_up() -> None:
    arr = (INPUT * 3)(
        _key_input(VK_MASK, False),
        _key_input(VK_MASK, True),
        _key_input(VK_LMENU, True),
    )
    user32.SendInput(3, arr, ctypes.sizeof(INPUT))


def _down(vk: int) -> bool:
    return bool(user32.GetAsyncKeyState(vk) & 0x8000)


class AltTapHook:
    """Hook'u ayrı bir thread'de çalıştırır.

    on_tap(): Alt'a tek basış algılandığında hook thread'inden çağrılır; hızlı dönmeli.
    should_handle(): False dönerse olay hiç işlenmez (duraklatma, tam ekran vb.).
    """

    def __init__(
        self,
        on_tap: Callable[[], None],
        max_ms: Callable[[], int],
        should_handle: Callable[[], bool] = lambda: True,
    ) -> None:
        self.on_tap = on_tap
        self.max_ms = max_ms
        self.should_handle = should_handle
        self._thread: threading.Thread | None = None
        self._tid = 0
        self._kb_hook = None
        self._ms_hook = None
        # durum
        self._alt_down = False
        self._dirty = False
        self._t0 = 0.0
        # referansları canlı tut (GC toplamasın)
        self._kb_proc = HOOKPROC(self._kb_cb)
        self._ms_proc = HOOKPROC(self._ms_cb)
        self._ready = threading.Event()

    # ------------------------------------------------------------ yaşam döngüsü
    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._ready.clear()
        self._thread = threading.Thread(target=self._run, name="AltTapHook", daemon=True)
        self._thread.start()
        self._ready.wait(3)

    def stop(self) -> None:
        if self._tid:
            user32.PostThreadMessageW(self._tid, WM_QUIT, 0, 0)
        if self._thread:
            self._thread.join(2)
        self._thread = None
        self._tid = 0

    def _run(self) -> None:
        self._tid = kernel32.GetCurrentThreadId()
        hmod = kernel32.GetModuleHandleW(None)
        self._kb_hook = user32.SetWindowsHookExW(WH_KEYBOARD_LL, self._kb_proc, hmod, 0)
        self._ms_hook = user32.SetWindowsHookExW(WH_MOUSE_LL, self._ms_proc, hmod, 0)
        if not self._kb_hook:
            log.error("Klavye hook'u kurulamadı: %s", ctypes.get_last_error())
        else:
            log.info("Klavye hook'u kuruldu")
        self._ready.set()
        msg = wt.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))
        if self._kb_hook:
            user32.UnhookWindowsHookEx(self._kb_hook)
        if self._ms_hook:
            user32.UnhookWindowsHookEx(self._ms_hook)
        self._kb_hook = self._ms_hook = None
        log.info("Hook kaldırıldı")

    # ------------------------------------------------------------ callback'ler
    def _kb_cb(self, n_code: int, w_param: int, l_param: int) -> int:
        if n_code == 0:
            try:
                kb = ctypes.cast(l_param, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
                if kb.dwExtraInfo != MAGIC and self._handle_key(kb.vkCode, w_param):
                    return 1  # olayı engelle
            except Exception:  # hook asla patlamamalı
                log.exception("Hook hatası")
        return user32.CallNextHookEx(None, n_code, w_param, l_param)

    def _handle_key(self, vk: int, msg: int) -> bool:
        is_down = msg in (WM_KEYDOWN, WM_SYSKEYDOWN)
        is_up = msg in (WM_KEYUP, WM_SYSKEYUP)

        if vk == VK_LMENU:
            if is_down:
                if not self._alt_down:  # tuş tekrarlarını yok say
                    self._alt_down = True
                    self._t0 = time.monotonic()
                    # Ctrl/Shift/Win zaten basılıysa bu bir kombinasyondur
                    self._dirty = any(_down(k) for k in (VK_CONTROL, VK_SHIFT, VK_LWIN, VK_RWIN))
                return False
            if is_up and self._alt_down:
                self._alt_down = False
                elapsed_ms = (time.monotonic() - self._t0) * 1000
                if self._dirty or elapsed_ms > self.max_ms():
                    return False
                if not self.should_handle():
                    return False
                _send_masked_alt_up()
                try:
                    self.on_tap()
                except Exception:
                    log.exception("on_tap hatası")
                return True
            return False

        if self._alt_down and is_down:
            self._dirty = True
        return False

    def _ms_cb(self, n_code: int, w_param: int, l_param: int) -> int:
        if n_code == 0 and self._alt_down and w_param in (
            WM_LBUTTONDOWN,
            WM_RBUTTONDOWN,
            WM_MBUTTONDOWN,
            WM_XBUTTONDOWN,
            WM_MOUSEWHEEL,
            WM_MOUSEHWHEEL,
        ):
            self._dirty = True
        return user32.CallNextHookEx(None, n_code, w_param, l_param)
