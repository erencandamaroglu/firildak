import ortam  # noqa: F401  (APPDATA'yı yönlendirir)

import json
import re
import unittest

from firildak import ceviri
from menu_dokumu import REFERANS, menu_dokumu

TURKCE_HARF = re.compile(r"[çğıöşüÇĞİÖŞÜ]")
# İngilizce menüde Türkçe harf içerebilecek özel adlar
OZEL_ADLAR = ("Fırıldak", "İkinci")


def metinler(dugum):
    """Döküm ağacındaki tüm görünen metinler (etiket, ipucu, başlık)."""
    if isinstance(dugum, dict):
        for anahtar in ("etiket", "ipucu", "baslik", "aciklama"):
            if isinstance(dugum.get(anahtar), str):
                yield dugum[anahtar]
        for deger in dugum.values():
            if isinstance(deger, (dict, list)):
                yield from metinler(deger)
    elif isinstance(dugum, list):
        for oge in dugum:
            yield from metinler(oge)


class MenuTestleri(unittest.TestCase):
    def tearDown(self):
        ceviri.dil_ayarla("tr")

    def test_menu_referansla_ayni(self):
        """Menü ağacı referansla aynı olmalı. Bilerek değiştirildiyse: python tests/menu_dokumu.py"""
        ceviri.dil_ayarla("tr")
        beklenen = json.loads(REFERANS.read_text(encoding="utf-8"))
        gercek = menu_dokumu()
        for ad in beklenen:
            self.assertEqual(gercek.get(ad), beklenen[ad], ad)
        self.assertEqual(sorted(gercek), sorted(beklenen))

    def test_ingilizce_menude_turkce_kalmadi(self):
        ceviri.dil_ayarla("en")
        for ad, bolum in menu_dokumu().items():
            for metin in metinler(bolum):
                temiz = metin
                for ozel in OZEL_ADLAR:
                    temiz = temiz.replace(ozel, "")
                self.assertIsNone(TURKCE_HARF.search(temiz), f"{ad}: {metin!r}")

    def test_ingilizce_menu_ayni_yapida(self):
        """Dil değişince yalnızca metinler değişir; dilim sayısı ve türleri aynı kalır."""
        def iskelet(dugum):
            if isinstance(dugum, dict):
                return {k: iskelet(v) for k, v in dugum.items() if k not in ("etiket", "ipucu", "baslik", "aciklama")}
            if isinstance(dugum, list):
                return [iskelet(o) for o in dugum]
            return dugum

        ceviri.dil_ayarla("tr")
        turkce = iskelet(menu_dokumu())
        ceviri.dil_ayarla("en")
        self.assertEqual(iskelet(menu_dokumu()), turkce)


if __name__ == "__main__":
    unittest.main()
