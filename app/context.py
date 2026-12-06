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

EXPLORER_CLASSES = {"CabinetWClass", "ExploreWClass"}
DESKTOP_CLASSES = {"Progman", "WorkerW"}

URL_RE = re.compile(r"^https?://[^\s<>\"']+$", re.IGNORECASE)

PLATFORMS = [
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


@dataclass
class Context:
    kind: str = "none"  # files | url | text | image_clip | none
    files: list[Path] = field(default_factory=list)
    url: str = ""
    text: str = ""
    hwnd: int = 0
    source: str = ""  # explorer | desktop | clipboard

    @property
    def platform(self) -> tuple[str, str, str]:
        """(id, ad, ikon)"""
        return detect_platform(self.url)


def detect_platform(url: str) -> tuple[str, str, str]:
    host = re.sub(r"^https?://", "", url, flags=re.I).split("/")[0].lower()
    host = host.split("@")[-1].split(":")[0]
    for pid, domains, name, icon in PLATFORMS:
        if any(host == d or host.endswith("." + d) for d in domains):
            return pid, name, icon
    return "web", host or "Web", "🌐"


# ------------------------------------------------------------------ pencere
def foreground_window() -> int:
    return user32.GetForegroundWindow() or 0


def class_name(hwnd: int) -> str:
    buf = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, buf, 256)
    return buf.value


def window_text(hwnd: int) -> str:
    buf = ctypes.create_unicode_buffer(512)
    user32.GetWindowTextW(hwnd, buf, 512)
    return buf.value


def is_fullscreen(hwnd: int) -> bool:
    """Ön plan penceresi monitörün tamamını kaplıyor mu (oyun, tam ekran video)."""
    if not hwnd:
        return False
    hwnd = user32.GetAncestor(hwnd, 2) or hwnd  # GA_ROOT
    if class_name(hwnd) in DESKTOP_CLASSES | {"Shell_TrayWnd"}:
        return False
    rect = wt.RECT()
    if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
        return False
    mon = user32.MonitorFromWindow(hwnd, 2)  # MONITOR_DEFAULTTONEAREST
    mi = MONITORINFO()
    mi.cbSize = ctypes.sizeof(MONITORINFO)
    if not user32.GetMonitorInfoW(mon, ctypes.byref(mi)):
        return False
    m = mi.rcMonitor
    return (
        rect.left <= m.left
        and rect.top <= m.top
        and rect.right >= m.right
        and rect.bottom >= m.bottom
    )


# ------------------------------------------------------------------ Gezgin
def _items_to_paths(items) -> list[Path]:
    paths: list[Path] = []
    for i in range(items.Count):
        try:
            p = items.Item(i).Path
            if p and Path(p).exists():
                paths.append(Path(p))
        except Exception:
            pass
    return paths


def explorer_selection(hwnd: int) -> tuple[list[Path], str]:
    """Ön plandaki Gezgin penceresinde veya masaüstünde seçili dosyalar.

    COM kullandığı için CoInitialize yapılmış bir thread'de çağrılmalıdır.
    """
    hwnd = user32.GetAncestor(hwnd, 2) or hwnd
    cls = class_name(hwnd)
    if cls not in EXPLORER_CLASSES | DESKTOP_CLASSES:
        return [], ""

    import pythoncom
    import win32com.client
    from win32com.client import VARIANT

    shell = win32com.client.Dispatch("Shell.Application")
    windows = shell.Windows()

    if cls in DESKTOP_CLASSES:
        try:
            out_hwnd = VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
            desk = windows.FindWindowSW(
                VARIANT(pythoncom.VT_I4, 0),  # CSIDL_DESKTOP
                VARIANT(pythoncom.VT_EMPTY, None),
                8,  # SWC_DESKTOP
                out_hwnd,
                1,  # SWFO_NEEDDISPATCH
            )
            return _items_to_paths(desk.Document.SelectedItems()), "desktop"
        except Exception:
            log.exception("Masaüstü seçimi okunamadı")
            return [], ""

    # Gezgin: aynı HWND'ye sahip birden çok sekme olabilir (Windows 11)
    candidates = []
    for w in windows:
        try:
            if int(w.HWND) == hwnd:
                candidates.append(w)
        except Exception:
            continue
    if not candidates:
        return [], ""
    if len(candidates) > 1:
        title = window_text(hwnd)
        for w in candidates:
            try:
                name = w.Document.Folder.Title
                if name and title.startswith(name):
                    candidates = [w]
                    break
            except Exception:
                continue
    for w in candidates:
        try:
            paths = _items_to_paths(w.Document.SelectedItems())
            if paths:
                return paths, "explorer"
        except Exception:
            continue
    return [], "explorer"


def resolve_shell_context(hwnd: int) -> Context:
    """Worker thread'de çalışır: sadece Gezgin/masaüstü kısmını çözer."""
    import pythoncom

    pythoncom.CoInitialize()
    try:
        files, source = explorer_selection(hwnd)
    except Exception:
        log.exception("Seçim okunamadı")
        files, source = [], ""
    finally:
        pythoncom.CoUninitialize()
    if files:
        return Context(kind="files", files=files, hwnd=hwnd, source=source)
    return Context(kind="none", hwnd=hwnd, source=source)


def fill_from_clipboard(ctx: Context) -> Context:
    """Ana (Qt) thread'de çağrılır: dosya seçimi yoksa panoya bakar."""
    if ctx.kind == "files":
        return ctx
    from PyQt6.QtWidgets import QApplication

    md = QApplication.clipboard().mimeData()
    if md is None:
        return ctx
    if md.hasUrls():
        files = [Path(u.toLocalFile()) for u in md.urls() if u.isLocalFile()]
        files = [f for f in files if f.exists()]
        if files:
            ctx.kind, ctx.files, ctx.source = "files", files, "clipboard"
            return ctx
    if md.hasText():
        text = md.text().strip()
        if text and URL_RE.match(text):
            ctx.kind, ctx.url, ctx.source = "url", text, "clipboard"
            return ctx
    if md.hasImage():
        ctx.kind, ctx.source = "image_clip", "clipboard"
        return ctx
    if md.hasText():
        text = md.text()
        if text.strip():
            ctx.kind, ctx.text, ctx.source = "text", text, "clipboard"
    return ctx
