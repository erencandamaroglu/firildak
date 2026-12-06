"""Eylem ağacı ve bağlama göre menü kurma."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable, Protocol

if TYPE_CHECKING:
    from ..context import Context
    from ..jobs import Job

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".jfif", ".webp", ".bmp", ".gif", ".tif", ".tiff",
             ".ico", ".heic", ".heif", ".avif", ".tga", ".ppm"}
AUDIO_EXT = {".mp3", ".wav", ".flac", ".ogg", ".oga", ".m4a", ".aac", ".opus", ".wma",
             ".aiff", ".aif", ".m4r", ".amr", ".ac3", ".mka"}
VIDEO_EXT = {".mp4", ".mkv", ".webm", ".avi", ".mov", ".wmv", ".flv", ".m4v", ".mpg",
             ".mpeg", ".3gp", ".ts", ".mts", ".m2ts", ".ogv", ".vob"}
PDF_EXT = {".pdf"}
ZIP_EXT = {".zip"}


@dataclass
class Action:
    label: str
    icon: str = ""
    children: list["Action"] = field(default_factory=list)
    work: Callable[["Job"], Any] | None = None  # arka planda çalışır
    instant: Callable[[], Any] | None = None  # UI thread'inde hemen çalışır
    title: str = ""  # iş listesinde görünen ad
    hint: str = ""  # menü ortasında gösterilen açıklama
    ctrl: "Action | None" = None  # Ctrl basılıyken tıklanınca bunun yerine çalışır


class Services(Protocol):
    def notify(self, title: str, message: str) -> None: ...
    def set_clipboard(self, text: str) -> None: ...
    def show_qr(self, text: str) -> None: ...
    def open_settings(self) -> None: ...
    def show_jobs(self) -> None: ...
    def download_dir(self) -> Path: ...
    def save_clipboard_image(self, fmt: str) -> None: ...
    def pick_folder(self, title: str) -> Path | None: ...
    def open_image_editor(self, files: list[Path]) -> None: ...
    def submit(self, title: str, work: Callable[["Job"], Any]) -> None: ...


def category(files: list[Path]) -> str:
    """Seçili dosyaların ortak türü: image | audio | video | pdf | zip | mixed | folder."""
    if any(f.is_dir() for f in files):
        return "folder"
    exts = {f.suffix.lower() for f in files}
    for name, group in (("image", IMAGE_EXT), ("audio", AUDIO_EXT), ("video", VIDEO_EXT),
                        ("pdf", PDF_EXT), ("zip", ZIP_EXT)):
        if exts and exts <= group:
            return name
    return "mixed"


def describe(ctx: "Context") -> str:
    if ctx.kind == "files":
        n = len(ctx.files)
        cat = category(ctx.files)
        names = {"image": "resim", "audio": "ses", "video": "video", "pdf": "PDF",
                 "zip": "arşiv", "folder": "öğe", "mixed": "dosya"}
        if n == 1:
            name = ctx.files[0].name
            return name if len(name) <= 22 else name[:19] + "…"
        return f"{n} {names[cat]}"
    if ctx.kind == "url":
        return ctx.platform[1]
    if ctx.kind == "text":
        return "Panodaki metin"
    if ctx.kind == "image_clip":
        return "Panodaki resim"
    return "Fırıldak"


def build_menu(ctx: "Context", svc: Services) -> list[Action]:
    from . import download, general, send, text

    if ctx.kind == "files":
        items = _file_menu(ctx, svc)
        pin = send.pin_action(ctx, svc)  # tek klasör seçiliyse "Hedef yap"
        if pin:
            items.append(pin)
        items.append(send.build_group(ctx, svc))
        return items
    if ctx.kind == "url":
        return download.build(ctx, svc)
    if ctx.kind == "text":
        return text.build(ctx, svc)
    if ctx.kind == "image_clip":
        return text.build_image_clip(ctx, svc) + general.build(ctx, svc)
    return general.build(ctx, svc)


def _file_menu(ctx: "Context", svc: Services) -> list[Action]:
    from . import audio, files, image, pdf, video

    builders = {"image": image.build, "audio": audio.build, "video": video.build, "pdf": pdf.build}
    build = builders.get(category(ctx.files))
    items: list[Action] = build(ctx, svc) if build else []
    group = files.build_group(ctx, svc)
    if not items:  # klasör, zip, karışık: genel işlemleri doğrudan göster
        return list(group.children)
    items.append(group)
    return items
