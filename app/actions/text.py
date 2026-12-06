"""Panodaki metin ve resim için işlemler."""
from __future__ import annotations

import re

from .registry import Action

_TR_UP = str.maketrans({"i": "İ", "ı": "I"})
_TR_LO = str.maketrans({"I": "ı", "İ": "i"})


def tr_upper(s: str) -> str:
    return s.translate(_TR_UP).upper()


def tr_lower(s: str) -> str:
    return s.translate(_TR_LO).lower()


def tr_title(s: str) -> str:
    return re.sub(r"\w+", lambda m: tr_upper(m.group(0)[0]) + tr_lower(m.group(0)[1:]), s)


def sentence_case(s: str) -> str:
    s = tr_lower(s)
    return re.sub(r"(^\s*\w|[.!?]\s+\w)", lambda m: tr_upper(m.group(0)), s)


def squeeze(s: str) -> str:
    lines = [re.sub(r"[ \t ]+", " ", ln).strip() for ln in s.splitlines()]
    out = "\n".join(lines)
    return re.sub(r"\n{3,}", "\n\n", out).strip()


def one_line(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def slugify(s: str) -> str:
    table = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
    s = s.translate(table).lower()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-")


def stats(s: str) -> str:
    words = len(re.findall(r"\w+", s))
    lines = s.count("\n") + 1
    return f"{len(s)} karakter · {len(s.replace(' ', ''))} boşluksuz · {words} kelime · {lines} satır"


def build(ctx, svc) -> list[Action]:
    text = ctx.text

    def apply(fn, label):
        def run():
            svc.set_clipboard(fn(text))
            svc.notify(label, "Sonuç panoya kopyalandı. Ctrl+V ile yapıştırabilirsiniz.")
        return run

    case = [
        Action("BÜYÜK", instant=apply(tr_upper, "BÜYÜK HARF")),
        Action("küçük", instant=apply(tr_lower, "küçük harf")),
        Action("Baş Harf", instant=apply(tr_title, "Baş Harfler Büyük")),
        Action("Cümle", instant=apply(sentence_case, "Cümle düzeni")),
    ]
    clean = [
        Action("Boşluk\ntemizle", instant=apply(squeeze, "Boşluklar temizlendi")),
        Action("Tek satır", instant=apply(one_line, "Tek satıra indirildi")),
        Action("slug", instant=apply(slugify, "URL dostu metin")),
    ]
    return [
        Action("Harf", "🔠", children=case, hint="Büyük/küçük harf"),
        Action("Temizle", "🧹", children=clean, hint="Metni düzenle"),
        Action("QR kod", "🔳", instant=lambda: svc.show_qr(text), hint="Metnin QR kodu"),
        Action("Say", "🔢", instant=lambda: svc.notify("Metin istatistiği", stats(text)),
               hint="Karakter / kelime say"),
    ]


def build_image_clip(ctx, svc) -> list[Action]:
    return [
        Action("PNG kaydet", "💾", instant=lambda: svc.save_clipboard_image("png"),
               hint="Panodaki resmi kaydet"),
        Action("JPG kaydet", "🖼️", instant=lambda: svc.save_clipboard_image("jpg"),
               hint="Panodaki resmi kaydet"),
    ]
