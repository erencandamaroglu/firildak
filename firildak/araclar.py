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
    bulunan = shutil.which(ad) or shutil.which(ad, path=_guncel_path())
    if bulunan:
        return bulunan
    for taban in _ek_klasorler():
        aday = taban / f"{ad}.exe"
        if aday.is_file():
            return str(aday)
    return None


def _guncel_path() -> str:
    """Kayıt defterindeki güncel PATH: program açıkken kurulan araçlar (winget) da bulunsun."""
    import winreg

    parcalar = []
    for kok, anahtar in ((winreg.HKEY_CURRENT_USER, "Environment"),
                         (winreg.HKEY_LOCAL_MACHINE,
                          r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment")):
        try:
            with winreg.OpenKey(kok, anahtar) as k:
                parcalar.append(os.path.expandvars(winreg.QueryValueEx(k, "Path")[0]))
        except OSError:
            pass
    return os.pathsep.join(parcalar)


def _ek_klasorler() -> list[Path]:
    """PATH dışında ffmpeg aranacak yerler: program klasörü ve winget kurulumları."""
    klasorler = [uygulama_klasoru() / "bin", Path(sys.executable).parent / "bin"]
    winget = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")) / "Microsoft" / "WinGet"
    klasorler.append(winget / "Links")
    paketler = winget / "Packages"
    if paketler.is_dir():
        klasorler += sorted(paketler.glob("Gyan.FFmpeg*/*/bin"), reverse=True)
    return klasorler


def ffmpeg_yolu() -> str | None:
    return _exe_bul("ffmpeg")


def ffprobe_yolu() -> str | None:
    return _exe_bul("ffprobe")


def ffmpeg_gerekli() -> str:
    yol = ffmpeg_yolu()
    if not yol:
        raise RuntimeError(_t("ffmpeg bulunamadı. Ayarlardan ffmpeg.exe yolunu belirtin veya PATH'e "
                              "ekleyin ya da Ayarlar → ffmpeg → Kur deyin."))
    return yol


def winget_yolu() -> str | None:
    """winget.exe: PATH'te yoksa (WindowsApps PATH'e eklenmemiş oturumlar) bilinen yerinde aranır."""
    bulunan = shutil.which("winget")
    if bulunan:
        return bulunan
    aday = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")) / "Microsoft" / "WindowsApps" / "winget.exe"
    return str(aday) if aday.exists() else None


def winget_var_mi() -> bool:
    return winget_yolu() is not None


def ffmpeg_kur(gorev) -> "GorevSonucu":
    """ffmpeg'i winget ile kurar (Gyan.FFmpeg, kullanıcı klasörüne; yönetici izni gerekmez)."""
    import re

    from .isler import GorevSonucu, Iptal

    if not winget_var_mi():
        raise RuntimeError(_t("winget bulunamadı. ffmpeg'i https://www.gyan.dev/ffmpeg/builds/ adresinden "
                              "indirip Ayarlar'dan ffmpeg.exe yolunu seçin."))
    gorev.durum_ata(_t("winget ile kuruluyor…"))
    surec = surec_ac([winget_yolu(), "install", "--id", "Gyan.FFmpeg", "-e", "--silent",
                      "--accept-source-agreements", "--accept-package-agreements"],
                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    son_satirlar: list[str] = []
    tampon = b""
    while True:
        parca = surec.stdout.read(256)
        if not parca:
            break
        if gorev.iptal_istendi:
            surec.kill()
            raise Iptal()
        tampon += parca
        *satirlar, tampon = re.split(rb"[\r\n]+", tampon)
        for satir in satirlar:
            metin = satir.decode("utf-8", "replace").strip(" -\\|/")
            yuzde = re.search(r"(\d+)%", metin)
            if yuzde:
                gorev.ilerleme_ata(int(yuzde.group(1)) / 100)
            elif metin:
                son_satirlar = (son_satirlar + [metin])[-5:]
                gorev.durum_ata(metin[:80])
    surec.wait()
    yol = ffmpeg_yolu()
    if not yol:
        raise RuntimeError(_t("ffmpeg kurulamadı.") + "\n" + "\n".join(son_satirlar))
    return GorevSonucu(mesaj=_t("ffmpeg hazır:") + f"\n{yol}")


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
