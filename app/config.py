"""Ayarlar: %APPDATA%\\Firildak\\settings.json ve Windows ile başlatma."""
from __future__ import annotations

import json
import logging
import os
import sys
import threading
from pathlib import Path

from . import APP_NAME

log = logging.getLogger(__name__)

APPDATA_DIR = Path(os.environ.get("APPDATA", Path.home())) / APP_NAME
SETTINGS_FILE = APPDATA_DIR / "settings.json"
LOG_FILE = APPDATA_DIR / "log.txt"

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def _default_download_dir() -> str:
    return str(Path.home() / "Downloads" / APP_NAME)


DEFAULTS: dict = {
    "enabled": True,
    "alt_tap_max_ms": 400,
    "skip_fullscreen": True,
    "download_dir": _default_download_dir(),
    "ffmpeg_path": "",
    "cookies_browser": "",  # "", "chrome", "edge", "firefox", "brave", "opera"
    "theme": "auto",  # auto | dark | light
    "jpg_quality": 90,
    "open_folder_after_download": False,
    "recent_jobs": [],
    "destinations": [],  # [{"name": ..., "path": ...}] Gönder menüsündeki kısayol klasörler
    "send_default": "move",  # tıklama: move | copy (Ctrl+tıklama diğeri)
    "last_browse_dir": "",
}


class Config:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.data: dict = dict(DEFAULTS)
        self.load()

    def load(self) -> None:
        try:
            if SETTINGS_FILE.exists():
                loaded = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    self.data.update(loaded)
        except Exception:
            log.exception("Ayarlar okunamadı, varsayılanlar kullanılıyor")

    def save(self) -> None:
        with self._lock:
            try:
                APPDATA_DIR.mkdir(parents=True, exist_ok=True)
                tmp = SETTINGS_FILE.with_suffix(".tmp")
                tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")
                tmp.replace(SETTINGS_FILE)
            except Exception:
                log.exception("Ayarlar kaydedilemedi")

    def get(self, key: str, default=None):
        return self.data.get(key, DEFAULTS.get(key, default))

    def set(self, key: str, value) -> None:
        self.data[key] = value
        self.save()

    def add_recent(self, entry: dict, limit: int = 30) -> None:
        recent = list(self.data.get("recent_jobs", []))
        recent.insert(0, entry)
        self.data["recent_jobs"] = recent[:limit]
        self.save()


config = Config()


def migrate_legacy() -> None:
    """Eski 'Cevirici' adıyla kaydedilmiş ayarları ve otomatik başlatmayı yeni ada taşır."""
    import shutil
    import winreg

    old_dir = APPDATA_DIR.parent / "Cevirici"
    if (old_dir / "settings.json").exists() and not SETTINGS_FILE.exists():
        try:
            APPDATA_DIR.mkdir(parents=True, exist_ok=True)
            shutil.copy2(old_dir / "settings.json", SETTINGS_FILE)
            config.load()
            old_dl = str(Path.home() / "Downloads" / "Cevirici")
            if config.data.get("download_dir") == old_dl:
                config.data["download_dir"] = _default_download_dir()
            config.save()
            log.info("Eski ayarlar taşındı: %s", old_dir)
        except OSError:
            log.exception("Eski ayarlar taşınamadı")
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0,
                            winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE) as key:
            winreg.QueryValueEx(key, "Cevirici")
            winreg.DeleteValue(key, "Cevirici")
            winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, _launch_command())
            log.info("Otomatik başlatma kaydı yeni ada taşındı")
    except OSError:
        pass


# ---------------------------------------------------------------- autostart
def _launch_command() -> str:
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    exe = Path(sys.executable)
    pythonw = exe.with_name("pythonw.exe")
    if pythonw.exists():
        exe = pythonw
    main = Path(__file__).resolve().parent.parent / "main.py"
    return f'"{exe}" "{main}"'


def is_autostart_enabled() -> bool:
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            winreg.QueryValueEx(key, APP_NAME)
            return True
    except FileNotFoundError:
        return False
    except OSError:
        return False


def set_autostart(enabled: bool) -> None:
    import winreg

    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
        if enabled:
            winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, _launch_command())
        else:
            try:
                winreg.DeleteValue(key, APP_NAME)
            except FileNotFoundError:
                pass
