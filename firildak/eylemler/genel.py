"""Hiçbir bağlam yokken gösterilen menü."""
from __future__ import annotations

from ..araclar import yolu_ac
from ..ceviri import _t
from .menu import Eylem


def kur(baglam, hizmet) -> list[Eylem]:
    def indirilenleri_ac():
        klasor = hizmet.indirme_klasoru()
        klasor.mkdir(parents=True, exist_ok=True)
        yolu_ac(klasor)

    return [
        Eylem(_t("İndirilenler"), "📥", aninda=indirilenleri_ac, ipucu=_t("İndirme klasörünü aç")),
        Eylem(_t("İşler"), "📊", aninda=hizmet.gorevleri_goster, ipucu=_t("Son işler ve ilerleme")),
        Eylem(_t("Ayarlar"), "⚙️", aninda=hizmet.ayarlari_ac, ipucu=_t("Fırıldak ayarları")),
        Eylem(_t("Nasıl?"), "❔", aninda=lambda: hizmet.bildir(
            _t("Fırıldak nasıl kullanılır"),
            _t("Bir dosya seçip Alt'a basın: dönüştürme menüsü açılır.\n"
               "Bir video linki kopyalayıp Alt'a basın: indirme menüsü açılır.")),
            ipucu=_t("Kısa kullanım bilgisi")),
    ]
