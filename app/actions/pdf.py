"""PDF işlemleri (PyMuPDF)."""
from __future__ import annotations

from pathlib import Path

import pymupdf

from ..jobs import JobResult, per_file
from ..tools import output_for, unique_path
from .registry import Action


def to_images(src: Path, ext: str, dpi: int, job, progress) -> Path:
    folder = unique_path(src.with_name(src.stem + "_sayfalar"))
    folder.mkdir()
    with pymupdf.open(src) as doc:
        n = doc.page_count
        width = max(2, len(str(n)))
        for i, page in enumerate(doc):
            job.check()
            pix = page.get_pixmap(dpi=dpi, alpha=False)
            out = folder / f"{src.stem}_{i + 1:0{width}d}{ext}"
            if ext == ".jpg":
                pix.save(out, jpg_quality=90)
            else:
                pix.save(out)
            progress((i + 1) / n)
    return folder


def split(src: Path, job, progress) -> Path:
    folder = unique_path(src.with_name(src.stem + "_parcalar"))
    folder.mkdir()
    with pymupdf.open(src) as doc:
        n = doc.page_count
        for i in range(n):
            job.check()
            with pymupdf.open() as one:
                one.insert_pdf(doc, from_page=i, to_page=i)
                one.save(folder / f"{src.stem}_{i + 1:03d}.pdf")
            progress((i + 1) / n)
    return folder


def compress(src: Path, job, progress) -> Path:
    out = output_for(src, ".pdf", "kucuk")
    with pymupdf.open(src) as doc:
        try:
            doc.rewrite_images(dpi_threshold=200, dpi_target=150, quality=75)
        except Exception:  # noqa: BLE001 - eski PyMuPDF sürümleri
            pass
        doc.save(out, garbage=4, deflate=True, clean=True, deflate_images=True, deflate_fonts=True)
    return out


def merge(files: list[Path], job) -> JobResult:
    out = unique_path(files[0].with_name("birlesik.pdf"))
    with pymupdf.open() as dst:
        for i, f in enumerate(files):
            job.check()
            job.set_status(f"{i + 1}/{len(files)}: {f.name}")
            with pymupdf.open(f) as src:
                dst.insert_pdf(src)
            job.set_progress((i + 1) / len(files))
        dst.save(out, garbage=3, deflate=True)
    return JobResult(paths=[out])


def extract_text(src: Path, job, progress) -> Path:
    out = output_for(src, ".txt")
    with pymupdf.open(src) as doc:
        n = doc.page_count
        parts = []
        for i, page in enumerate(doc):
            job.check()
            parts.append(page.get_text())
            progress((i + 1) / n)
    out.write_text("\n\f\n".join(parts), encoding="utf-8")
    return out


def build(ctx, svc) -> list[Action]:
    files = ctx.files

    def w(fn):
        return per_file(files, fn)

    imgs = [
        Action("PNG\n150 dpi", work=w(lambda s, j, p: to_images(s, ".png", 150, j, p)), title="PDF → PNG"),
        Action("JPG\n150 dpi", work=w(lambda s, j, p: to_images(s, ".jpg", 150, j, p)), title="PDF → JPG"),
        Action("PNG\n300 dpi", work=w(lambda s, j, p: to_images(s, ".png", 300, j, p)), title="PDF → PNG 300dpi"),
    ]
    items = [
        Action("Resme çevir", "🖼️", children=imgs, hint="Her sayfa bir resim"),
        Action("Sayfalara\nayır", "✂️", work=w(split), title="PDF'i sayfalara ayır"),
        Action("Sıkıştır", "🗜️", work=w(compress), title="PDF'i sıkıştır"),
        Action("Metni çıkar", "📝", work=w(extract_text), title="PDF metnini TXT'ye çıkar"),
    ]
    if len(files) > 1:
        items.insert(0, Action("Birleştir", "📚", work=lambda j: merge(files, j),
                               title=f"{len(files)} PDF'i birleştir"))
    return items
