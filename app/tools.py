"""Yardımcılar: ffmpeg bulma, benzersiz dosya adı, süreç çalıştırma."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from .config import config

CREATE_NO_WINDOW = 0x08000000


def app_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parent.parent


def _find_exe(name: str) -> str | None:
    custom = (config.get("ffmpeg_path") or "").strip().strip('"')
    if custom:
        p = Path(custom)
        if p.is_file():
            # ffmpeg yolu verilmişse ffprobe da aynı klasördedir
            cand = p.with_name(f"{name}.exe")
            if cand.is_file():
                return str(cand)
        elif p.is_dir() and (p / f"{name}.exe").is_file():
            return str(p / f"{name}.exe")
    found = shutil.which(name)
    if found:
        return found
    for base in (app_dir() / "bin", Path(sys.executable).parent / "bin"):
        cand = base / f"{name}.exe"
        if cand.is_file():
            return str(cand)
    return None


def ffmpeg_path() -> str | None:
    return _find_exe("ffmpeg")


def ffprobe_path() -> str | None:
    return _find_exe("ffprobe")


def require_ffmpeg() -> str:
    p = ffmpeg_path()
    if not p:
        raise RuntimeError(
            "ffmpeg bulunamadı. Ayarlardan ffmpeg.exe yolunu belirtin veya PATH'e ekleyin."
        )
    return p


def unique_path(path: Path) -> Path:
    """Var olan dosyanın üzerine yazmamak için 'ad (1).uz' biçiminde yol üretir."""
    path = Path(path)
    if not path.exists():
        return path
    stem, suffix, parent = path.stem, path.suffix, path.parent
    i = 1
    while True:
        cand = parent / f"{stem} ({i}){suffix}"
        if not cand.exists():
            return cand
        i += 1


def output_for(src: Path, new_ext: str, tag: str = "") -> Path:
    src = Path(src)
    ext = new_ext if new_ext.startswith(".") else "." + new_ext
    name = src.stem + (f"_{tag}" if tag else "")
    return unique_path(src.with_name(name + ext))


def popen(args: list[str], **kw) -> subprocess.Popen:
    kw.setdefault("creationflags", CREATE_NO_WINDOW)
    return subprocess.Popen(args, **kw)


def run(args: list[str], **kw) -> subprocess.CompletedProcess:
    kw.setdefault("creationflags", CREATE_NO_WINDOW)
    kw.setdefault("capture_output", True)
    return subprocess.run(args, **kw)


def reveal_in_explorer(path: str | Path) -> None:
    path = Path(path)
    if path.is_dir():
        os.startfile(str(path))
    else:
        subprocess.Popen(["explorer", "/select,", str(path)])


def open_path(path: str | Path) -> None:
    os.startfile(str(path))
