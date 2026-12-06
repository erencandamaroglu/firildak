"""Fırıldak'ı PyInstaller ile exe olarak paketler.

Kullanım:  python build.py            (dist\\Firildak\\Firildak.exe)
           python build.py --no-ffmpeg  (ffmpeg'i pakete koyma)
"""
from __future__ import annotations

import io
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
ICON = ASSETS / "icon.ico"


def make_icon() -> None:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PIL import Image
    from PyQt6.QtCore import QBuffer, QIODevice
    from PyQt6.QtGui import QGuiApplication

    sys.path.insert(0, str(ROOT))
    _app = QGuiApplication.instance() or QGuiApplication([])
    from app.ui.theme import icon_pixmap

    buf = QBuffer()
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    icon_pixmap(256).save(buf, "PNG")
    img = Image.open(io.BytesIO(bytes(buf.data())))
    ASSETS.mkdir(exist_ok=True)
    img.save(ICON, sizes=[(s, s) for s in (16, 20, 24, 32, 48, 64, 128, 256)])
    print("ikon:", ICON)


def build(include_ffmpeg: bool) -> None:
    cmd = [
        sys.executable, "-m", "PyInstaller", "main.py",
        "--name", "Firildak", "--windowed", "--noconfirm", "--clean",
        "--icon", str(ICON),
        "--collect-submodules", "yt_dlp",
        "--collect-all", "yt_dlp_ejs",
        "--collect-all", "pillow_heif",
        "--hidden-import", "win32com.client",
        "--hidden-import", "pythoncom",
    ]
    subprocess.run(cmd, cwd=ROOT, check=True)
    dist = ROOT / "dist" / "Firildak"
    if include_ffmpeg:
        sys.path.insert(0, str(ROOT))
        from app.tools import ffmpeg_path, ffprobe_path

        bin_dir = dist / "bin"
        bin_dir.mkdir(exist_ok=True)
        for exe in (ffmpeg_path(), ffprobe_path()):
            if exe:
                shutil.copy2(exe, bin_dir)
                print("kopyalandı:", exe)
            else:
                print("UYARI: ffmpeg/ffprobe bulunamadı, pakete eklenmedi")
    print("\nHazır:", dist / "Firildak.exe")


if __name__ == "__main__":
    make_icon()
    build(include_ffmpeg="--no-ffmpeg" not in sys.argv)
