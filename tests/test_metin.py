import ortam  # noqa: F401  (APPDATA'yı yönlendirir)

import unittest

from firildak.eylemler import metin


class MetinTestleri(unittest.TestCase):
    def test_turkce_buyuk_kucuk(self):
        self.assertEqual(metin.tr_buyuk("istanbul ılık"), "İSTANBUL ILIK")
        self.assertEqual(metin.tr_kucuk("IŞIK İZİ"), "ışık izi")

    def test_bas_harf_ve_cumle(self):
        self.assertEqual(metin.tr_bas_harf("iyi ılık günler"), "İyi Ilık Günler")
        self.assertEqual(metin.cumle_duzeni("MERHABA. İYİ GÜNLER! nasılsın?"), "Merhaba. İyi günler! Nasılsın?")

    def test_bosluk_ve_tek_satir(self):
        self.assertEqual(metin.bosluk_temizle("  a \t b  c \n\n\n\n d  "), "a b c\n\nd")
        self.assertEqual(metin.tek_satir(" a\n b\t c "), "a b c")

    def test_slug(self):
        self.assertEqual(metin.slug_yap("Çağrı Öğün: Şişli & İzmir!"), "cagri-ogun-sisli-izmir")

    def test_istatistik(self):
        self.assertEqual(metin.istatistik("iki kelime\nüç"),
                         "13 karakter · 12 boşluksuz · 3 kelime · 2 satır")


if __name__ == "__main__":
    unittest.main()
