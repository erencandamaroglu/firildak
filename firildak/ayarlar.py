"""Ayarlar: %APPDATA%\\Firildak\\settings.json ve Windows ile başlatma.

Taşınabilir sürümde (exe'nin yanında portable.txt) ayarlar exe'nin yanındaki veri\\ klasöründedir.

settings.json anahtarları mevcut kurulumlarla uyum için İngilizce kalır.
"""
from __future__ import annotations

import json
import logging
import os
import sys
import threading
from pathlib import Path

from . import UYGULAMA_ADI

log = logging.getLogger(__name__)

TASINABILIR_ISARETI = "portable.txt"  # exe'nin yanında varsa ayarlar exe'nin yanındaki "veri" klasörüne yazılır


def _tasinabilir_klasor() -> Path | None:
    """Taşınabilir sürümde (paketlenmiş exe + portable.txt) yazılabilir veri klasörü; yoksa None."""
    if not getattr(sys, "frozen", False):
        return None
    exe_klasoru = Path(sys.executable).resolve().parent
    if not (exe_klasoru / TASINABILIR_ISARETI).exists():
        return None
    klasor = exe_klasoru / "veri"
    try:
        klasor.mkdir(exist_ok=True)
        deneme = klasor / ".yazma_denemesi"
        deneme.write_bytes(b"")
        deneme.unlink()
    except OSError:  # salt okunur konum (ör. Program Files): %APPDATA% kullanılır
        return None
    return klasor


APPDATA_KLASORU = _tasinabilir_klasor() or Path(os.environ.get("APPDATA", Path.home())) / UYGULAMA_ADI
AYAR_DOSYASI = APPDATA_KLASORU / "settings.json"
LOG_DOSYASI = APPDATA_KLASORU / "log.txt"

CALISTIR_ANAHTARI = r"Software\Microsoft\Windows\CurrentVersion\Run"


def _varsayilan_indirme_klasoru() -> str:
    return str(Path.home() / "Downloads" / UYGULAMA_ADI)


VARSAYILANLAR: dict = {
    "enabled": True,
    "alt_tap_max_ms": 400,
    "skip_fullscreen": True,
    "download_dir": _varsayilan_indirme_klasoru(),
    "ffmpeg_path": "",
    "cookies_browser": "",  # "", "chrome", "edge", "firefox", "brave", "opera"
    "theme": "auto",  # auto | dark | light
    "language": "",  # "" (Windows diline göre) | tr | en
    "jpg_quality": 90,
    "open_folder_after_download": False,
    "recent_jobs": [],
    "destinations": [],  # [{"name": ..., "path": ...}] Gönder menüsündeki kısayol klasörler
    "send_default": "move",  # tıklama: move | copy (Ctrl+tıklama diğeri)
    "favorite_programs": [],  # [{"name": ..., "path": ...}] Alt+Shift menüsü
    "favorite_folders": [],  # [{"name": ..., "path": ...}] Alt+Ctrl menüsü
    "programs_hotkey": True,  # Alt+Shift programları açsın
    "folders_hotkey": True,  # Alt+Ctrl klasörleri açsın
    "last_browse_dir": "",
    "explorer_menu": True,  # Gezgin sağ tık menüsünde "Fırıldak'a ekle"
}


class Ayarlar:
    def __init__(self) -> None:
        self._kilit = threading.Lock()
        self.veri: dict = dict(VARSAYILANLAR)
        self.yukle()

    def yukle(self) -> None:
        try:
            if AYAR_DOSYASI.exists():
                okunan = json.loads(AYAR_DOSYASI.read_text(encoding="utf-8"))
                if isinstance(okunan, dict):
                    self.veri.update(okunan)
        except Exception:
            log.exception("Ayarlar okunamadı, varsayılanlar kullanılıyor")

    def kaydet(self) -> None:
        with self._kilit:
            try:
                APPDATA_KLASORU.mkdir(parents=True, exist_ok=True)
                gecici = AYAR_DOSYASI.with_suffix(".tmp")
                gecici.write_text(json.dumps(self.veri, ensure_ascii=False, indent=2), encoding="utf-8")
                gecici.replace(AYAR_DOSYASI)
            except Exception:
                log.exception("Ayarlar kaydedilemedi")

    def al(self, anahtar: str, varsayilan=None):
        return self.veri.get(anahtar, VARSAYILANLAR.get(anahtar, varsayilan))

    def ata(self, anahtar: str, deger) -> None:
        self.veri[anahtar] = deger
        self.kaydet()

    def son_ise_ekle(self, kayit: dict, sinir: int = 30) -> None:
        son = list(self.veri.get("recent_jobs", []))
        son.insert(0, kayit)
        self.veri["recent_jobs"] = son[:sinir]
        self.kaydet()


ayarlar = Ayarlar()


def eski_surumu_tasi() -> None:
    """Eski 'Cevirici' adıyla kaydedilmiş ayarları ve otomatik başlatmayı yeni ada taşır."""
    import shutil
    import winreg

    eski_klasor = APPDATA_KLASORU.parent / "Cevirici"
    if (eski_klasor / "settings.json").exists() and not AYAR_DOSYASI.exists():
        try:
            APPDATA_KLASORU.mkdir(parents=True, exist_ok=True)
            shutil.copy2(eski_klasor / "settings.json", AYAR_DOSYASI)
            ayarlar.yukle()
            eski_indirme = str(Path.home() / "Downloads" / "Cevirici")
            if ayarlar.veri.get("download_dir") == eski_indirme:
                ayarlar.veri["download_dir"] = _varsayilan_indirme_klasoru()
            ayarlar.kaydet()
            log.info("Eski ayarlar taşındı: %s", eski_klasor)
        except OSError:
            log.exception("Eski ayarlar taşınamadı")
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CALISTIR_ANAHTARI, 0,
                            winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE) as anahtar:
            winreg.QueryValueEx(anahtar, "Cevirici")
            winreg.DeleteValue(anahtar, "Cevirici")
            winreg.SetValueEx(anahtar, UYGULAMA_ADI, 0, winreg.REG_SZ, baslatma_komutu())
            log.info("Otomatik başlatma kaydı yeni ada taşındı")
    except OSError:
        pass


# ---------------------------------------------------------------- otomatik başlatma
def baslatma_komutu() -> str:
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    exe = Path(sys.executable)
    pythonw = exe.with_name("pythonw.exe")
    if pythonw.exists():
        exe = pythonw
    ana_dosya = Path(__file__).resolve().parent.parent / "main.py"
    return f'"{exe}" "{ana_dosya}"'


def otomatik_baslatma_acik_mi() -> bool:
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CALISTIR_ANAHTARI) as anahtar:
            winreg.QueryValueEx(anahtar, UYGULAMA_ADI)
            return True
    except OSError:
        return False


def otomatik_baslatma_ayarla(acik: bool) -> None:
    import winreg

    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CALISTIR_ANAHTARI, 0, winreg.KEY_SET_VALUE) as anahtar:
        if acik:
            winreg.SetValueEx(anahtar, UYGULAMA_ADI, 0, winreg.REG_SZ, baslatma_komutu())
        else:
            try:
                winreg.DeleteValue(anahtar, UYGULAMA_ADI)
            except FileNotFoundError:
                pass
