"""Fırıldak'ı PyInstaller ile exe olarak paketler.

Kullanım:  python derle.py              (dist\\Firildak\\Firildak.exe)
           python derle.py --no-ffmpeg  (ffmpeg'i pakete koyma)
"""
from __future__ import annotations

import io
import os
import shutil
import subprocess
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent
VARLIKLAR = KOK / "varliklar"
SIMGE = VARLIKLAR / "simge.ico"


def simge_olustur() -> None:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PIL import Image
    from PyQt6.QtCore import QBuffer, QIODevice
    from PyQt6.QtGui import QGuiApplication

    sys.path.insert(0, str(KOK))
    _uygulama = QGuiApplication.instance() or QGuiApplication([])
    from firildak.arayuz.tema import simge_resmi

    tampon = QBuffer()
    tampon.open(QIODevice.OpenModeFlag.WriteOnly)
    simge_resmi(256).save(tampon, "PNG")
    resim = Image.open(io.BytesIO(bytes(tampon.data())))
    VARLIKLAR.mkdir(exist_ok=True)
    resim.save(SIMGE, sizes=[(s, s) for s in (16, 20, 24, 32, 48, 64, 128, 256)])
    print("simge:", SIMGE)


def derle(ffmpeg_dahil: bool) -> None:
    komut = [
        sys.executable, "-m", "PyInstaller", "main.py",
        "--name", "Firildak", "--windowed", "--noconfirm", "--clean",
        "--icon", str(SIMGE),
        "--collect-submodules", "yt_dlp",
        "--collect-all", "yt_dlp_ejs",
        "--collect-all", "pillow_heif",
        "--hidden-import", "win32com.client",
        "--hidden-import", "pythoncom",
    ]
    subprocess.run(komut, cwd=KOK, check=True)
    dagitim = KOK / "dist" / "Firildak"
    if ffmpeg_dahil:
        sys.path.insert(0, str(KOK))
        from firildak.araclar import ffmpeg_yolu, ffprobe_yolu

        bin_klasoru = dagitim / "bin"
        bin_klasoru.mkdir(exist_ok=True)
        for exe in (ffmpeg_yolu(), ffprobe_yolu()):
            if exe:
                shutil.copy2(exe, bin_klasoru)
                print("kopyalandı:", exe)
            else:
                print("UYARI: ffmpeg/ffprobe bulunamadı, pakete eklenmedi")
    print("\nHazır:", dagitim / "Firildak.exe")


if __name__ == "__main__":
    simge_olustur()
    derle(ffmpeg_dahil="--no-ffmpeg" not in sys.argv)
