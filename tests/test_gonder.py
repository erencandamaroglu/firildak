import ortam  # noqa: F401  (APPDATA'yı yönlendirir)

import tempfile
import unittest
from pathlib import Path

from firildak.ayarlar import AYAR_DOSYASI, ayarlar
from firildak.eylemler import gonder


class SahteGorev:
    iptal_istendi = False

    def denetle(self):
        pass

    def durum_ata(self, _metin):
        pass

    def ilerleme_ata(self, _oran):
        pass


class GonderTestleri(unittest.TestCase):
    def setUp(self):
        self._gecici = tempfile.TemporaryDirectory()
        self.kok = Path(self._gecici.name).resolve()
        self.kaynak = self.kok / "kaynak"
        self.hedef = self.kok / "hedef"
        self.kaynak.mkdir()
        self.hedef.mkdir()
        self._eski = list(ayarlar.al("destinations") or [])

    def tearDown(self):
        ayarlar.veri["destinations"] = self._eski
        self._gecici.cleanup()

    def test_ayarlar_gecici_klasorde(self):
        self.assertTrue(str(AYAR_DOSYASI).startswith(ortam.GECICI_APPDATA))

    def test_kopyala_ve_ad_cakismasi(self):
        dosya = self.kaynak / "a.txt"
        dosya.write_text("yeni", encoding="utf-8")
        (self.hedef / "a.txt").write_text("eski", encoding="utf-8")
        sonuc = gonder.aktar([dosya], self.hedef, gonder.KOPYALA, SahteGorev())
        self.assertTrue(dosya.exists())
        self.assertEqual(sonuc.yollar, [self.hedef / "a (1).txt"])
        self.assertEqual((self.hedef / "a.txt").read_text(encoding="utf-8"), "eski")
        self.assertEqual((self.hedef / "a (1).txt").read_text(encoding="utf-8"), "yeni")

    def test_klasor_tasi(self):
        alt = self.kaynak / "klasor"
        (alt / "ic").mkdir(parents=True)
        (alt / "ic" / "b.txt").write_text("b", encoding="utf-8")
        gonder.aktar([alt], self.hedef, gonder.TASI, SahteGorev())
        self.assertFalse(alt.exists())
        self.assertEqual((self.hedef / "klasor" / "ic" / "b.txt").read_text(encoding="utf-8"), "b")

    def test_atlanacaklar(self):
        dosya = self.hedef / "zaten.txt"
        dosya.write_text("x")
        with self.assertRaises(RuntimeError):
            gonder.aktar([dosya], self.hedef, gonder.TASI, SahteGorev())  # zaten bu klasörde
        with self.assertRaises(RuntimeError):
            gonder.aktar([self.kok], self.hedef, gonder.KOPYALA, SahteGorev())  # kendi içine
        with self.assertRaises(RuntimeError):
            gonder.aktar([self.kok / "yok.txt"], self.hedef, gonder.KOPYALA, SahteGorev())

    def test_hedef_ekle_kaldir(self):
        ayarlar.veri["destinations"] = []
        self.assertTrue(gonder.hedef_ekle(self.hedef))
        self.assertFalse(gonder.hedef_ekle(self.hedef))
        self.assertTrue(gonder.hedef_mi(self.hedef))
        self.assertEqual(gonder.hedefler(), [("hedef", self.hedef.resolve())])
        self.assertTrue(gonder.hedef_kaldir(self.hedef))
        self.assertFalse(gonder.hedef_mi(self.hedef))


if __name__ == "__main__":
    unittest.main()
