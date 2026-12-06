"""Her dosya türünde kullanılabilen genel işlemler."""
from __future__ import annotations

import hashlib
import os
import zipfile
from pathlib import Path

from ..jobs import JobResult
from ..tools import unique_path
from .registry import Action, ZIP_EXT


def _walk(paths: list[Path]) -> list[tuple[Path, str]]:
    """(dosya, arşiv içi ad) listesi."""
    items = []
    for p in paths:
        if p.is_dir():
            for root, _dirs, files in os.walk(p):
                for f in files:
                    full = Path(root) / f
                    items.append((full, str(full.relative_to(p.parent))))
        else:
            items.append((p, p.name))
    return items


def make_zip(paths: list[Path], job) -> JobResult:
    first = paths[0]
    if len(paths) == 1:
        base = first.stem if first.is_file() else first.name
    else:
        base = first.parent.name or "arsiv"
    out = unique_path(first.parent / f"{base}.zip")
    items = _walk(paths)
    total = sum(f.stat().st_size for f, _ in items) or 1
    done = 0
    try:
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            for f, arc in items:
                job.check()
                job.set_status(arc)
                z.write(f, arc)
                done += f.stat().st_size
                job.set_progress(done / total)
    except BaseException:
        out.unlink(missing_ok=True)
        raise
    return JobResult(paths=[out])


def extract_zip(paths: list[Path], job) -> JobResult:
    outs = []
    for i, p in enumerate(paths):
        job.check()
        dest = unique_path(p.with_suffix(""))
        with zipfile.ZipFile(p) as z:
            members = z.infolist()
            n = len(members) or 1
            for k, m in enumerate(members):
                job.check()
                z.extract(m, dest)  # zipfile '..' ve mutlak yolları temizler
                job.set_progress((i + (k + 1) / n) / len(paths))
        outs.append(dest)
    return JobResult(paths=outs)


def hashes(paths: list[Path], job) -> JobResult:
    files = [p for p in paths if p.is_file()]
    total = sum(p.stat().st_size for p in files) or 1
    done = 0
    lines = []
    for p in files:
        h = hashlib.sha256()
        with open(p, "rb") as fh:
            while chunk := fh.read(1024 * 1024):
                job.check()
                h.update(chunk)
                done += len(chunk)
                job.set_progress(done / total)
        lines.append(f"{h.hexdigest()}  {p.name}" if len(files) > 1 else h.hexdigest())
    text = "\n".join(lines)
    return JobResult(clipboard=text, message="SHA-256 panoya kopyalandı:\n" + text[:200])


def folder_size(paths: list[Path], job) -> JobResult:
    total = 0
    count = 0
    for f, _ in _walk(paths):
        job.check()
        try:
            total += f.stat().st_size
            count += 1
        except OSError:
            pass
    size = total
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024 or unit == "TB":
            break
        size /= 1024
    return JobResult(message=f"{count} dosya · {size:.2f} {unit} ({total:,} bayt)".replace(",", "."))


def build_group(ctx, svc) -> Action:
    paths = ctx.files

    def copy(text: str, what: str):
        svc.set_clipboard(text)
        svc.notify("Kopyalandı", what)

    children = [
        Action("Yolu\nkopyala", "📋", instant=lambda: copy("\n".join(str(p) for p in paths), "Dosya yolu panoya kopyalandı.")),
        Action("Adı\nkopyala", "🏷️", instant=lambda: copy("\n".join(p.name for p in paths), "Dosya adı panoya kopyalandı.")),
        Action("ZIP'le", "📦", work=lambda j: make_zip(paths, j), title="ZIP arşivi oluştur"),
        Action("SHA-256", "#️⃣", work=lambda j: hashes(paths, j), title="SHA-256 hesapla"),
        Action("Boyut", "📏", work=lambda j: folder_size(paths, j), title="Toplam boyut"),
    ]
    if all(p.suffix.lower() in ZIP_EXT for p in paths):
        children.insert(0, Action("Çıkar", "📂", work=lambda j: extract_zip(paths, j), title="ZIP'ten çıkar"))
    return Action("Dosya", "📁", children=children, hint="Genel dosya işlemleri")
