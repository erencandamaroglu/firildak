"""Windows'a özgü küçük yardımcılar: öne getirme, tema, vurgu rengi."""
from __future__ import annotations

import ctypes
from ctypes import wintypes as wt

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

user32.GetForegroundWindow.restype = wt.HWND
user32.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD)]
user32.GetWindowThreadProcessId.restype = wt.DWORD
user32.AttachThreadInput.argtypes = [wt.DWORD, wt.DWORD, wt.BOOL]
user32.SetForegroundWindow.argtypes = [wt.HWND]
user32.BringWindowToTop.argtypes = [wt.HWND]
user32.IsWindow.argtypes = [wt.HWND]


def one_getir(pencere: int) -> None:
    """Windows'un odak kilidine rağmen pencereyi öne getirir."""
    if not pencere:
        return
    on_plan = user32.GetForegroundWindow()
    if on_plan == pencere:
        return
    bu_is_parcacigi = kernel32.GetCurrentThreadId()
    on_plan_is_parcacigi = user32.GetWindowThreadProcessId(on_plan, None) if on_plan else 0
    baglandi = False
    if on_plan_is_parcacigi and on_plan_is_parcacigi != bu_is_parcacigi:
        baglandi = bool(user32.AttachThreadInput(bu_is_parcacigi, on_plan_is_parcacigi, True))
    try:
        user32.BringWindowToTop(pencere)
        user32.SetForegroundWindow(pencere)
    finally:
        if baglandi:
            user32.AttachThreadInput(bu_is_parcacigi, on_plan_is_parcacigi, False)


def on_plani_geri_ver(pencere: int) -> None:
    if pencere and user32.IsWindow(pencere):
        one_getir(pencere)


def _kayit_dword(yol: str, ad: str) -> int | None:
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, yol) as anahtar:
            deger, _ = winreg.QueryValueEx(anahtar, ad)
            return int(deger)
    except OSError:
        return None


def sistem_koyu_mu() -> bool:
    deger = _kayit_dword(r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", "AppsUseLightTheme")
    return deger == 0


def vurgu_rengi() -> tuple[int, int, int]:
    deger = _kayit_dword(r"Software\Microsoft\Windows\DWM", "AccentColor")
    if deger is None:
        return (0, 120, 215)
    # ABGR
    return (deger & 0xFF, (deger >> 8) & 0xFF, (deger >> 16) & 0xFF)


def uygulama_kimligi_ata(kimlik: str) -> None:
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(kimlik)
    except Exception:  # noqa: BLE001
        pass
