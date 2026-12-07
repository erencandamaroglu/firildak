"""Yardımcılar: ffmpeg bulma, benzersiz dosya adı, süreç çalıştırma."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from .ayarlar import ayarlar
from .ceviri import _t

PENCERESIZ = 0x08000000  # CREATE_NO_WINDOW


def uygulama_klasoru() -> Path:
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parent.parent


def _exe_bul(ad: str) -> str | None:
    ozel = (ayarlar.al("ffmpeg_path") or "").strip().strip('"')
    if ozel:
        yol = Path(ozel)
        if yol.is_file():
            # ffmpeg yolu verilmişse ffprobe da aynı klasördedir
            aday = yol.with_name(f"{ad}.exe")
            if aday.is_file():
                return str(aday)
        elif yol.is_dir() and (yol / f"{ad}.exe").is_file():
            return str(yol / f"{ad}.exe")
    bulunan = shutil.which(ad)
    if bulunan:
        return bulunan
    for taban in (uygulama_klasoru() / "bin", Path(sys.executable).parent / "bin"):
        aday = taban / f"{ad}.exe"
        if aday.is_file():
            return str(aday)
    return None


def ffmpeg_yolu() -> str | None:
    return _exe_bul("ffmpeg")


def ffprobe_yolu() -> str | None:
    return _exe_bul("ffprobe")


def ffmpeg_gerekli() -> str:
    yol = ffmpeg_yolu()
    if not yol:
        raise RuntimeError(_t("ffmpeg bulunamadı. Ayarlardan ffmpeg.exe yolunu belirtin veya PATH'e ekleyin."))
    return yol


def benzersiz_yol(yol: Path) -> Path:
    """Var olan dosyanın üzerine yazmamak için 'ad (1).uz' biçiminde yol üretir."""
    yol = Path(yol)
    if not yol.exists():
        return yol
    govde, uzanti, ust = yol.stem, yol.suffix, yol.parent
    i = 1
    while True:
        aday = ust / f"{govde} ({i}){uzanti}"
        if not aday.exists():
            return aday
        i += 1


def cikti_yolu(kaynak: Path, yeni_uzanti: str, etiket: str = "") -> Path:
    """Kaynağın yanında 'ad_etiket.uzanti' biçiminde, var olanla çakışmayan yol."""
    kaynak = Path(kaynak)
    uzanti = yeni_uzanti if yeni_uzanti.startswith(".") else "." + yeni_uzanti
    ad = kaynak.stem + (f"_{etiket}" if etiket else "")
    return benzersiz_yol(kaynak.with_name(ad + uzanti))


def surec_ac(argumanlar: list[str], **secenekler) -> subprocess.Popen:
    secenekler.setdefault("creationflags", PENCERESIZ)
    return subprocess.Popen(argumanlar, **secenekler)


def calistir(argumanlar: list[str], **secenekler) -> subprocess.CompletedProcess:
    secenekler.setdefault("creationflags", PENCERESIZ)
    secenekler.setdefault("capture_output", True)
    return subprocess.run(argumanlar, **secenekler)


def gezginde_goster(yol: str | Path) -> None:
    yol = Path(yol)
    if yol.is_dir():
        os.startfile(str(yol))
    else:
        subprocess.Popen(["explorer", "/select,", str(yol)])


def yolu_ac(yol: str | Path) -> None:
    os.startfile(str(yol))
