import ortam  # noqa: F401  (APPDATA'yı yönlendirir)

import tempfile
import unittest
from pathlib import Path

from firildak.araclar import benzersiz_yol, cikti_yolu
from firildak.baglam import platform_bul
from firildak.eylemler.indirme import baglantiyi_temizle
from firildak.eylemler.menu import kategori


class YolTestleri(unittest.TestCase):
    def setUp(self):
        self._gecici = tempfile.TemporaryDirectory()
        self.klasor = Path(self._gecici.name)

    def tearDown(self):
        self._gecici.cleanup()

    def test_benzersiz_yol_uzerine_yazmaz(self):
        yol = self.klasor / "a.txt"
        self.assertEqual(benzersiz_yol(yol), yol)
        yol.write_text("x")
        self.assertEqual(benzersiz_yol(yol), self.klasor / "a (1).txt")
        (self.klasor / "a (1).txt").write_text("x")
        self.assertEqual(benzersiz_yol(yol), self.klasor / "a (2).txt")

    def test_cikti_yolu(self):
        kaynak = self.klasor / "foto.png"
        kaynak.write_text("x")
        self.assertEqual(cikti_yolu(kaynak, "jpg"), self.klasor / "foto.jpg")
        self.assertEqual(cikti_yolu(kaynak, ".png", "kucuk"), self.klasor / "foto_kucuk.png")
        self.assertEqual(cikti_yolu(kaynak, ".png"), self.klasor / "foto (1).png")

    def test_kategori(self):
        k = self.klasor
        self.assertEqual(kategori([k / "a.JPG", k / "b.heic"]), "resim")
        self.assertEqual(kategori([k / "a.mp3"]), "ses")
        self.assertEqual(kategori([k / "a.mkv"]), "video")
        self.assertEqual(kategori([k / "a.pdf"]), "pdf")
        self.assertEqual(kategori([k / "a.zip"]), "zip")
        self.assertEqual(kategori([k / "a.png", k / "b.txt"]), "karisik")
        self.assertEqual(kategori([k]), "klasor")


class BaglantiTestleri(unittest.TestCase):
    def test_platform(self):
        self.assertEqual(platform_bul("https://youtu.be/abc")[0], "youtube")
        self.assertEqual(platform_bul("https://m.youtube.com/watch?v=1")[0], "youtube")
        self.assertEqual(platform_bul("https://x.com/a/status/1")[0], "twitter")
        self.assertEqual(platform_bul("https://notyoutube.com/a")[:2], ("web", "notyoutube.com"))

    def test_takip_parametreleri_silinir(self):
        self.assertEqual(
            baglantiyi_temizle("https://www.youtube.com/watch?v=abc&si=XYZ&utm_source=tw&t=10"),
            "https://www.youtube.com/watch?v=abc&t=10")
        self.assertEqual(baglantiyi_temizle("https://www.instagram.com/p/1/?igsh=abc"),
                         "https://www.instagram.com/p/1/")


if __name__ == "__main__":
    unittest.main()
