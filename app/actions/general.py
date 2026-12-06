"""Hiçbir bağlam yokken gösterilen menü."""
from __future__ import annotations

from ..tools import open_path
from .registry import Action


def build(ctx, svc) -> list[Action]:
    def open_downloads():
        d = svc.download_dir()
        d.mkdir(parents=True, exist_ok=True)
        open_path(d)

    return [
        Action("İndirilenler", "📥", instant=open_downloads, hint="İndirme klasörünü aç"),
        Action("İşler", "📊", instant=svc.show_jobs, hint="Son işler ve ilerleme"),
        Action("Ayarlar", "⚙️", instant=svc.open_settings, hint="Fırıldak ayarları"),
        Action("Nasıl?", "❔", instant=lambda: svc.notify(
            "Fırıldak nasıl kullanılır",
            "Bir dosya seçip Alt'a basın: dönüştürme menüsü açılır.\n"
            "Bir video linki kopyalayıp Alt'a basın: indirme menüsü açılır."),
            hint="Kısa kullanım bilgisi"),
    ]
