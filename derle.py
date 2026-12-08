"""Fırıldak'ı PyInstaller ile exe olarak paketler.

Kullanım:  python derle.py              (dist\\Firildak\\Firildak.exe)
           python derle.py --no-ffmpeg  (ffmpeg'i pakete koyma)
           python derle.py --zip        (ayrıca dist\\Firildak-<sürüm>-portable-win64.zip)
           python derle.py --ffmpeg <bin klasörü> --zip   (belirli ffmpeg derlemesiyle, ör. gyan essentials)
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


# Kurulu olsa da Fırıldak'ın kullanmadığı, paketi büyüten modüller
GEREKSIZ_MODULLER = ("numpy", "pymupdf4llm", "pymupdf.layout", "pymupdf_layout", "onnxruntime", "tkinter")
# Paketten silinen dosyalar: PyMuPDF yapay zekâ modelleri, bağlama kitaplıkları, Qt yazılımsal OpenGL
GEREKSIZ_DOSYALAR = ("*.onnx", "*.lib", "opengl32sw.dll")


def gereksizleri_sil(dagitim: Path) -> None:
    toplam = 0
    for kalip in GEREKSIZ_DOSYALAR:
        for dosya in dagitim.rglob(kalip):
            toplam += dosya.stat().st_size
            dosya.unlink()
    print(f"gereksiz dosyalar silindi: {toplam / 1e6:.1f} MB")


FFMPEG_NOTU = """ffmpeg / ffprobe
Kaynak / Source: {kaynak}
FFmpeg GPL lisanslidir (bkz. LICENSE). Kaynak kodu / source code: https://ffmpeg.org/download.html
Bu derleme / this build: https://www.gyan.dev/ffmpeg/builds/
"""


def ffmpeg_kopyala(bin_klasoru: Path, ffmpeg_klasoru: Path | None) -> None:
    """ffmpeg.exe + ffprobe.exe (+ varsa LICENSE) pakete. Klasör verilmezse bulunan ffmpeg kullanılır.

    Önerilen: gyan.dev "essentials" derlemesi (exe başına ~105 MB; winget'in "full" derlemesi ~220 MB)."""
    sys.path.insert(0, str(KOK))
    from firildak.araclar import ffmpeg_yolu, ffprobe_yolu

    if ffmpeg_klasoru:
        exeler = [ffmpeg_klasoru / "ffmpeg.exe", ffmpeg_klasoru / "ffprobe.exe"]
    else:
        exeler = [Path(y) for y in (ffmpeg_yolu(), ffprobe_yolu()) if y]
    exeler = [y for y in exeler if y.exists()]
    if len(exeler) < 2:
        raise SystemExit("ffmpeg.exe / ffprobe.exe bulunamadı (--ffmpeg <klasör> ile verin ya da --no-ffmpeg)")
    bin_klasoru.mkdir(exist_ok=True)
    for exe in exeler:  # winget "Links" bağlantı olabilir: gerçek dosya kopyalanır
        kaynak = exe.resolve()
        shutil.copy2(kaynak, bin_klasoru / exe.name.lower())
        print("kopyalandı:", kaynak, f"{kaynak.stat().st_size / 1e6:.0f} MB")
    kaynak_klasor = exeler[0].resolve().parent
    for lisans in (kaynak_klasor / "LICENSE", kaynak_klasor.parent / "LICENSE"):
        if lisans.exists():
            shutil.copy2(lisans, bin_klasoru / "FFMPEG-LICENSE.txt")
            break
    surum = subprocess.run([str(bin_klasoru / "ffmpeg.exe"), "-hide_banner", "-version"],
                           capture_output=True, text=True).stdout.splitlines()[:1]
    (bin_klasoru / "FFMPEG-README.txt").write_text(FFMPEG_NOTU.format(kaynak=" ".join(surum)), encoding="utf-8")


def derle(ffmpeg_dahil: bool, ffmpeg_klasoru: Path | None = None) -> None:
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
    for modul in GEREKSIZ_MODULLER:
        komut += ["--exclude-module", modul]
    subprocess.run(komut, cwd=KOK, check=True)
    dagitim = KOK / "dist" / "Firildak"
    gereksizleri_sil(dagitim)
    if ffmpeg_dahil:
        ffmpeg_kopyala(dagitim / "bin", ffmpeg_klasoru)
    print("\nHazır:", dagitim / "Firildak.exe")


TASINABILIR_NOTU = """Firildak - tasinabilir surum / portable version

Bu dosya yanindayken ayarlar ve gunluk bu klasordeki "veri" klasorune yazilir.
Silerseniz %APPDATA%\\Firildak kullanilir.

While this file is next to Firildak.exe, settings and the log are kept in the "veri" folder here.
Delete it to use %APPDATA%\\Firildak instead.
"""


def zip_olustur() -> Path:
    """dist\\Firildak klasörünü portable.txt ile birlikte tek zip yapar (kurulum gerektirmez)."""
    import zipfile

    sys.path.insert(0, str(KOK))
    from firildak import SURUM
    from firildak.ayarlar import TASINABILIR_ISARETI

    dagitim = KOK / "dist" / "Firildak"
    (dagitim / TASINABILIR_ISARETI).write_text(TASINABILIR_NOTU, encoding="utf-8")
    hedef = KOK / "dist" / f"Firildak-{SURUM}-portable-win64.zip"
    with zipfile.ZipFile(hedef, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as arsiv:
        for dosya in sorted(dagitim.rglob("*")):
            if dosya.is_file() and "veri" not in dosya.relative_to(dagitim).parts[:1]:
                arsiv.write(dosya, Path("Firildak") / dosya.relative_to(dagitim))
    print("zip:", hedef, f"{hedef.stat().st_size / 1e6:.1f} MB")
    return hedef


if __name__ == "__main__":
    simge_olustur()
    klasor = Path(sys.argv[sys.argv.index("--ffmpeg") + 1]) if "--ffmpeg" in sys.argv else None
    derle(ffmpeg_dahil="--no-ffmpeg" not in sys.argv, ffmpeg_klasoru=klasor)
    if "--zip" in sys.argv:
        zip_olustur()
