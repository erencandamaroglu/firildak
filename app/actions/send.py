"""Seçili dosya/klasörleri kayıtlı hedef klasörlere taşıma veya kopyalama."""
from __future__ import annotations

import os
import shutil
from pathlib import Path

from ..config import config
from ..jobs import Job, JobResult
from ..tools import unique_path
from .registry import Action

CHUNK = 4 * 1024 * 1024
MAX_DESTINATIONS = 10


# ------------------------------------------------------------------ hedefler
def destinations(only_existing: bool = True) -> list[tuple[str, Path]]:
    out = []
    for d in config.get("destinations") or []:
        p = Path(d.get("path", ""))
        if not only_existing or p.is_dir():
            out.append((d.get("name") or p.name or str(p), p))
    return out


def _key(path) -> str:
    return os.path.normcase(str(Path(path).resolve()))


def is_destination(path: Path) -> bool:
    key = _key(path)
    return any(_key(d.get("path", "")) == key for d in config.get("destinations") or [])


def remove_destination(path: Path) -> bool:
    items = list(config.get("destinations") or [])
    key = _key(path)
    kept = [d for d in items if _key(d.get("path", "")) != key]
    if len(kept) == len(items):
        return False
    config.set("destinations", kept)
    return True


def add_destination(path: Path, name: str | None = None) -> bool:
    """Hedef ekler; zaten varsa False döner."""
    items = list(config.get("destinations") or [])
    if is_destination(path):
        return False
    items.append({"name": name or Path(path).name or str(path), "path": str(Path(path).resolve())})
    config.set("destinations", items)
    return True


# ------------------------------------------------------------------ aktarım
def _drive(p: Path) -> str:
    return os.path.splitdrive(str(p))[0].lower()


def _size(p: Path) -> int:
    if p.is_file():
        return p.stat().st_size
    total = 0
    for root, _dirs, files in os.walk(p):
        for f in files:
            try:
                total += (Path(root) / f).stat().st_size
            except OSError:
                pass
    return total


def _copy_file(src: Path, dst: Path, job: Job, tick) -> None:
    try:
        with open(src, "rb") as fi, open(dst, "xb") as fo:  # 'x': asla üzerine yazma
            while chunk := fi.read(CHUNK):
                job.check()
                fo.write(chunk)
                tick(len(chunk))
        shutil.copystat(src, dst)
    except BaseException:
        dst.unlink(missing_ok=True)
        raise


def _copy_tree(src: Path, dst: Path, job: Job, tick) -> None:
    dst.mkdir()  # unique_path sayesinde yeni klasör
    try:
        for root, _dirs, files in os.walk(src):
            rel = Path(root).relative_to(src)
            (dst / rel).mkdir(parents=True, exist_ok=True)
            for f in files:
                _copy_file(Path(root) / f, dst / rel / f, job, tick)
        shutil.copystat(src, dst)
    except BaseException:
        shutil.rmtree(dst, ignore_errors=True)  # yarım kopyayı temizle (kendi oluşturduğumuz klasör)
        raise


def transfer(files: list[Path], dest: Path, mode: str, job: Job) -> JobResult:
    """mode: 'move' veya 'copy'."""
    dest = Path(dest).resolve()
    if not dest.is_dir():
        raise RuntimeError(f"Hedef klasör bulunamadı:\n{dest}")

    plan: list[Path] = []
    skipped: list[str] = []
    for src in files:
        s = Path(src).resolve()
        if not s.exists():
            skipped.append(f"{s.name}: bulunamadı")
        elif mode == "move" and s.parent == dest:
            skipped.append(f"{s.name}: zaten bu klasörde")
        elif s.is_dir() and (dest == s or s in dest.parents):
            skipped.append(f"{s.name}: klasör kendi içine gönderilemez")
        else:
            plan.append(s)
    if not plan:
        raise RuntimeError("\n".join(skipped) or "Gönderilecek dosya yok")

    # aynı sürücüde taşıma anında olur; diğerleri bayt bayt kopyalanır
    def instant(s: Path) -> bool:
        return mode == "move" and _drive(s) == _drive(dest)

    job.set_status("Hazırlanıyor…")
    total = sum(_size(s) for s in plan if not instant(s))
    done = 0

    def tick(n: int) -> None:
        nonlocal done
        done += n
        if total:
            job.set_progress(done / total)

    outs: list[Path] = []
    for i, s in enumerate(plan):
        job.check()
        job.set_status(f"{i + 1}/{len(plan)}: {s.name}")
        target = unique_path(dest / s.name)
        moved = False
        if instant(s):
            try:
                os.rename(s, target)
                moved = True
            except OSError:
                moved = False  # farklı birim (bağlama noktası vb.): kopyala + sil
        if not moved:
            if s.is_dir():
                _copy_tree(s, target, job, tick)
            else:
                _copy_file(s, target, job, tick)
            if mode == "move":
                if s.is_dir():
                    shutil.rmtree(s)
                else:
                    s.unlink()
        outs.append(target)
        if not total:
            job.set_progress((i + 1) / len(plan))

    verb = "taşındı" if mode == "move" else "kopyalandı"
    msg = f"{len(outs)} öğe {verb} → {dest.name or dest}"
    if skipped:
        msg += "\nAtlananlar:\n" + "\n".join(skipped[:5])
    return JobResult(paths=outs, message=msg)


# ------------------------------------------------------------------ menü
def _pair(files: list[Path], name: str, dest: Path, default_mode: str) -> Action:
    """Tıklama varsayılan işlemi, Ctrl+tıklama diğerini yapar."""
    other = "copy" if default_mode == "move" else "move"
    verb = {"move": "taşı", "copy": "kopyala"}
    n = len(files)

    def mk(mode: str) -> Action:
        return Action(
            name, "📁",
            work=lambda j, m=mode: transfer(files, dest, m, j),
            title=f"{n} öğe → {name} ({verb[mode]})",
            hint=f"{verb[mode].capitalize()}\nCtrl: {verb['copy' if mode == 'move' else 'move']}",
        )

    a = mk(default_mode)
    a.ctrl = mk(other)
    return a


def build_group(ctx, svc) -> Action:
    files = ctx.files
    mode = config.get("send_default", "move")
    other = "copy" if mode == "move" else "move"
    children = [_pair(files, name, path, mode) for name, path in destinations()[:MAX_DESTINATIONS]]

    def browse(m: str):
        def run():
            folder = svc.pick_folder("Hedef klasörü seçin")
            if folder:
                verb = "taşı" if m == "move" else "kopyala"
                svc.submit(f"{len(files)} öğe → {folder.name or folder} ({verb})",
                           lambda j: transfer(files, folder, m, j))
        return run

    def add():
        folder = svc.pick_folder("Kısayol olarak eklenecek klasör")
        if folder:
            if add_destination(folder):
                svc.notify("Hedef eklendi", f"{folder}\nArtık Gönder menüsünde görünecek.")
            else:
                svc.notify("Zaten ekli", str(folder))

    gozat = Action("Gözat…", "🔍", instant=browse(mode),
                   hint="Klasör seç ve gönder\nCtrl: " + ("kopyala" if mode == "move" else "taşı"))
    gozat.ctrl = Action("Gözat…", "🔍", instant=browse(other),
                        hint="Klasör seç ve " + ("kopyala" if other == "copy" else "taşı"))
    children.append(gozat)
    children.append(Action("Hedef ekle", "➕", instant=add, hint="Kısayol klasör ekle"))
    children.append(Action("Düzenle", "⚙️", instant=svc.open_settings,
                           hint="Hedefleri sil,\nyeniden adlandır, sırala"))
    verb = "Taşı" if mode == "move" else "Kopyala"
    return Action("Gönder", "📤", children=children,
                  hint=f"Kayıtlı klasöre {verb.lower()}\nCtrl: " + ("kopyala" if mode == "move" else "taşı"))


def pin_action(ctx, svc) -> Action | None:
    """Tek klasör seçiliyse: listede değilse 'Hedef yap', listedeyse 'Hedefi kaldır'."""
    if len(ctx.files) != 1 or not ctx.files[0].is_dir():
        return None
    folder = ctx.files[0]

    if is_destination(folder):
        def unpin():
            remove_destination(folder)
            svc.notify("Hedef kaldırıldı", f"{folder}\nArtık Gönder menüsünde görünmeyecek.")

        return Action("Hedefi\nkaldır", "✖️", instant=unpin, hint="Bu klasörü Gönder\nlistesinden çıkar")

    def run():
        if add_destination(folder):
            svc.notify("Hedef eklendi", f"{folder}\nArtık Gönder menüsünde görünecek.")
        else:
            svc.notify("Zaten ekli", str(folder))

    return Action("Hedef yap", "📌", instant=run, hint="Bu klasörü Gönder\nlistesine ekle")
