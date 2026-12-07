import ortam  # noqa: F401  (APPDATA'yı yönlendirir)

import hashlib
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from firildak.eylemler import dosyalar, resim
from firildak.isler import dosya_basina
from test_gonder import SahteGorev


class DosyaTestleri(unittest.TestCase):
    def setUp(self):
        self._gecici = tempfile.TemporaryDirectory()
        self.kok = Path(self._gecici.name)

    def tearDown(self):
        self._gecici.cleanup()

    def test_zip_gidis_donus(self):
        klasor = self.kok / "paket"
        (klasor / "alt").mkdir(parents=True)
        (klasor / "alt" / "a.txt").write_text("merhaba", encoding="utf-8")
        arsiv = dosyalar.zip_olustur([klasor], SahteGorev()).yollar[0]
        self.assertEqual(arsiv, self.kok / "paket.zip")
        acilan = dosyalar.zip_ac([arsiv], SahteGorev()).yollar[0]
        self.assertEqual((acilan / "paket" / "alt" / "a.txt").read_text(encoding="utf-8"), "merhaba")

    def test_sha256(self):
        dosya = self.kok / "a.bin"
        dosya.write_bytes(b"abc")
        sonuc = dosyalar.sha256_hesapla([dosya], SahteGorev())
        self.assertEqual(sonuc.pano, hashlib.sha256(b"abc").hexdigest())

    def test_boyut_metni(self):
        self.assertEqual(dosyalar.boyut_metni(1572864, 3), "3 dosya · 1.50 MB (1.572.864 bayt)")

    def test_resim_donustur_ve_boyutlandir(self):
        kaynak = self.kok / "seffaf.png"
        Image.new("RGBA", (400, 200), (255, 0, 0, 0)).save(kaynak)
        jpg = resim.donustur(kaynak, ".jpg")
        with Image.open(jpg) as acik:
            self.assertEqual((acik.format, acik.mode, acik.size), ("JPEG", "RGB", (400, 200)))
        kucuk = resim.boyutlandir(kaynak, uzun_kenar=100)
        self.assertEqual(kucuk.name, "seffaf_100px.png")
        with Image.open(kucuk) as acik:
            self.assertEqual(acik.size, (100, 50))
        self.assertEqual(resim.ayni_uzanti(self.kok / "x.JPEG"), ".jpg")
        self.assertEqual(resim.ayni_uzanti(self.kok / "x.heic"), ".jpg")

    def test_dosya_basina_hatalari_toplar(self):
        a, b = self.kok / "a.txt", self.kok / "b.txt"

        def islev(kaynak, _g, _i):
            if kaynak == b:
                raise ValueError("bozuk")
            return kaynak

        sonuc = dosya_basina([a, b], islev)(SahteGorev())
        self.assertEqual(sonuc.yollar, [a])
        self.assertIn("b.txt: bozuk", sonuc.mesaj)
        with self.assertRaises(RuntimeError):
            dosya_basina([b, b], islev)(SahteGorev())


if __name__ == "__main__":
    unittest.main()
