"""Resim işlemleri (Pillow)."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageOps, features

from ..config import config
from ..jobs import JobResult, per_file
from ..tools import output_for, unique_path
from .registry import Action

try:
    from pillow_heif import register_heif_opener

    register_heif_opener()
    HEIF_OK = True
except Exception:  # noqa: BLE001
    HEIF_OK = False

AVIF_OK = bool(features.check("avif"))

PIL_FORMAT = {
    ".png": "PNG", ".jpg": "JPEG", ".webp": "WEBP", ".bmp": "BMP", ".gif": "GIF",
    ".tiff": "TIFF", ".ico": "ICO", ".avif": "AVIF", ".heic": "HEIF",
}
NO_ALPHA = {".jpg", ".bmp"}
ANIMATED_OK = {".gif", ".webp", ".png"}


def _open(src: Path) -> Image.Image:
    im = Image.open(src)
    im.load()
    return im


def _flatten(im: Image.Image, bg=(255, 255, 255)) -> Image.Image:
    if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
        im = im.convert("RGBA")
        base = Image.new("RGB", im.size, bg)
        base.paste(im, mask=im.getchannel("A"))
        return base
    if im.mode not in ("RGB", "L"):
        return im.convert("RGB")
    return im


def _save(im: Image.Image, out: Path, quality: int | None = None, src_im: Image.Image | None = None) -> None:
    ext = out.suffix.lower()
    fmt = PIL_FORMAT.get(ext, ext.lstrip(".").upper())
    q = quality or int(config.get("jpg_quality", 90))
    params: dict = {}
    if ext in NO_ALPHA:
        im = _flatten(im)
    if ext == ".jpg":
        params = {"quality": q, "optimize": True, "progressive": True}
    elif ext == ".webp":
        params = {"quality": q, "method": 6}
    elif ext == ".avif":
        params = {"quality": q}
    elif ext == ".png":
        params = {"optimize": True}
    elif ext == ".ico":
        side = min(max(im.size), 256)
        sizes = [(s, s) for s in (16, 24, 32, 48, 64, 128, 256) if s <= side] or [(side, side)]
        im = ImageOps.contain(im.convert("RGBA"), (256, 256))
        canvas = Image.new("RGBA", (max(im.size),) * 2, (0, 0, 0, 0))
        canvas.paste(im, ((canvas.width - im.width) // 2, (canvas.height - im.height) // 2))
        im = canvas
        params = {"sizes": sizes}
    elif ext == ".gif" and im.mode not in ("P", "L"):
        im = im.convert("RGBA") if "A" in im.mode else im.convert("RGB")
    elif ext == ".tiff":
        params = {"compression": "tiff_lzw"}

    # animasyonlu kaynak → animasyon destekleyen hedef
    if src_im is not None and getattr(src_im, "n_frames", 1) > 1 and ext in ANIMATED_OK:
        frames = []
        durations = []
        for i in range(src_im.n_frames):
            src_im.seek(i)
            frames.append(src_im.convert("RGBA"))
            durations.append(src_im.info.get("duration", 100))
        frames[0].save(out, format=fmt, save_all=True, append_images=frames[1:],
                       duration=durations, loop=src_im.info.get("loop", 0), disposal=2, **params)
        return
    im.save(out, format=fmt, **params)


def convert(src: Path, ext: str) -> Path:
    im = _open(src)
    out = output_for(src, ext)
    oriented = ImageOps.exif_transpose(im)
    _save(oriented, out, src_im=im)
    return out


def resize(src: Path, percent: int | None = None, max_side: int | None = None) -> Path:
    im = ImageOps.exif_transpose(_open(src))
    w, h = im.size
    if percent:
        scale = percent / 100
        tag = f"%{percent}"
    else:
        scale = min(1.0, max_side / max(w, h))
        tag = f"{max_side}px"
    nw, nh = max(1, round(w * scale)), max(1, round(h * scale))
    if (nw, nh) != (w, h):
        im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    ext = _same_ext(src)
    out = output_for(src, ext, tag)
    _save(im, out)
    return out


def compress(src: Path, ext: str, quality: int) -> Path:
    im = ImageOps.exif_transpose(_open(src))
    out = output_for(src, ext, "kucuk")
    _save(im, out, quality=quality)
    return out


def rotate(src: Path, degrees: int) -> Path:
    im = ImageOps.exif_transpose(_open(src))
    im = im.rotate(degrees, expand=True)
    out = output_for(src, _same_ext(src), "dondurulmus")
    _save(im, out)
    return out


def flip(src: Path, horizontal: bool) -> Path:
    im = ImageOps.exif_transpose(_open(src))
    im = ImageOps.mirror(im) if horizontal else ImageOps.flip(im)
    out = output_for(src, _same_ext(src), "ayna")
    _save(im, out)
    return out


def strip_metadata(src: Path) -> Path:
    im = ImageOps.exif_transpose(_open(src))
    clean = im.copy()
    clean.info = {}
    out = output_for(src, _same_ext(src), "temiz")
    _save(clean, out)
    return out


def grayscale(src: Path) -> Path:
    im = ImageOps.exif_transpose(_open(src))
    g = ImageOps.grayscale(im) if "A" not in im.mode else im.convert("LA")
    out = output_for(src, _same_ext(src), "gri")
    _save(g, out)
    return out


def to_pdf(files: list[Path], job) -> JobResult:
    pages = []
    for i, f in enumerate(files):
        job.check()
        job.set_status(f"{i + 1}/{len(files)}: {f.name}")
        pages.append(_flatten(ImageOps.exif_transpose(_open(f))))
        job.set_progress((i + 1) / (len(files) + 1))
    name = files[0].stem if len(files) == 1 else "birlesik_resimler"
    out = unique_path(files[0].with_name(name + ".pdf"))
    pages[0].save(out, "PDF", save_all=True, append_images=pages[1:], resolution=150)
    return JobResult(paths=[out])


def _same_ext(src: Path) -> str:
    ext = src.suffix.lower()
    if ext in (".jpeg", ".jfif"):
        return ".jpg"
    if ext == ".tif":
        return ".tiff"
    if ext in (".heic", ".heif", ".tga", ".ppm"):
        return ".jpg"
    return ext


# ------------------------------------------------------------------ menü
def build(ctx, svc) -> list[Action]:
    files = ctx.files
    n = len(files)

    def job(title, fn):
        return per_file(files, lambda src, j, p: fn(src))

    formats = [("PNG", ".png"), ("JPG", ".jpg"), ("WEBP", ".webp"), ("ICO", ".ico"),
               ("BMP", ".bmp"), ("GIF", ".gif"), ("TIFF", ".tiff")]
    if AVIF_OK:
        formats.append(("AVIF", ".avif"))
    src_exts = {_same_ext(f) for f in files}
    conv = [
        Action(label, work=job(label, lambda s, e=ext: convert(s, e)), title=f"{label} formatına dönüştür")
        for label, ext in formats
        if not (len(src_exts) == 1 and ext in src_exts)
    ]

    sizes = [
        Action("%25", work=job("", lambda s: resize(s, percent=25)), title="%25 küçült"),
        Action("%50", work=job("", lambda s: resize(s, percent=50)), title="%50 küçült"),
        Action("%75", work=job("", lambda s: resize(s, percent=75)), title="%75 küçült"),
        Action("1920px", work=job("", lambda s: resize(s, max_side=1920)), title="Uzun kenar 1920 px"),
        Action("1280px", work=job("", lambda s: resize(s, max_side=1280)), title="Uzun kenar 1280 px"),
        Action("800px", work=job("", lambda s: resize(s, max_side=800)), title="Uzun kenar 800 px"),
        Action("512px", work=job("", lambda s: resize(s, max_side=512)), title="Uzun kenar 512 px"),
        Action("Özel…", "📏", instant=lambda: svc.open_image_editor(files)),
    ]

    comp = [
        Action("JPG %80", work=job("", lambda s: compress(s, ".jpg", 80)), title="JPG kalite 80"),
        Action("JPG %60", work=job("", lambda s: compress(s, ".jpg", 60)), title="JPG kalite 60"),
        Action("WEBP %80", work=job("", lambda s: compress(s, ".webp", 80)), title="WEBP kalite 80"),
        Action("WEBP %60", work=job("", lambda s: compress(s, ".webp", 60)), title="WEBP kalite 60"),
    ]

    edit = [
        Action("Kırp /\nBoyut…", "✂️", instant=lambda: svc.open_image_editor(files)),
        Action("Sağa 90°", "↻", work=job("", lambda s: rotate(s, -90)), title="Sağa döndür"),
        Action("Sola 90°", "↺", work=job("", lambda s: rotate(s, 90)), title="Sola döndür"),
        Action("180°", "⟲", work=job("", lambda s: rotate(s, 180)), title="180° döndür"),
        Action("Yatay ayna", "⇋", work=job("", lambda s: flip(s, True)), title="Yatay çevir"),
        Action("Dikey ayna", "⇵", work=job("", lambda s: flip(s, False)), title="Dikey çevir"),
        Action("Siyah-beyaz", "◐", work=job("", grayscale), title="Gri tonlama"),
    ]

    pdf_label = "PDF'e birleştir" if n > 1 else "PDF yap"
    return [
        Action("Dönüştür", "🔄", children=conv, hint="Format seç"),
        Action("Boyutlandır", "📐", children=sizes, hint="Yeni boyut"),
        Action("Sıkıştır", "🗜️", children=comp, hint="Dosya boyutunu küçült"),
        Action("Düzenle", "✏️", children=edit, hint="Kırp, döndür, çevir"),
        Action("Bilgileri sil", "🧹", work=job("", strip_metadata), title="EXIF/konum bilgisini temizle",
               hint="EXIF ve konum verisini temizler"),
        Action(pdf_label, "📄", work=lambda j: to_pdf(files, j), title=pdf_label),
    ]
