import ortam  # noqa: F401  (APPDATA'yı yönlendirir)

import tempfile
import unittest
from pathlib import Path

from PIL import Image
from PyQt6.QtCore import QRectF

from firildak import ceviri
from firildak.isler import GorevYoneticisi
from test_gonder import SahteGorev


class ArayuzTestleri(unittest.TestCase):
    """Pencereler iki dilde de hatasız kurulmalı (ekransız)."""

    @classmethod
    def setUpClass(cls):
        cls.uygulama = ortam.qt_uygulamasi()

    def setUp(self):
        self._gecici = tempfile.TemporaryDirectory()
        self.kok = Path(self._gecici.name).resolve()

    def tearDown(self):
        ceviri.dil_ayarla("tr")
        self._gecici.cleanup()

    def test_pencereler_iki_dilde_kurulur(self):
        from firildak.arayuz.daire_menu import DaireMenu
        from firildak.arayuz.ilerleme import GorevPaneli
        from firildak.arayuz.pencereler import AyarlarPenceresi, QrPenceresi
        from firildak.eylemler.menu import Eylem

        for dil, baslik in (("tr", "Fırıldak ayarları"), ("en", "Fırıldak settings")):
            ceviri.dil_ayarla(dil)
            ayarlar_penceresi = AyarlarPenceresi()
            self.assertEqual(ayarlar_penceresi.windowTitle(), baslik)
            ayarlar_penceresi.grab()
            QrPenceresi("https://example.com", self.kok).grab()
            panel = GorevPaneli(GorevYoneticisi())
            panel._yeniden_yerlestir()
            panel.grab()
            menu = DaireMenu()
            menu.ogeler = [Eylem("A", "🔄", alt=[Eylem("B"), Eylem("C")]), Eylem("D", "📁")]
            menu.merkez = menu.rect().center().toPointF()
            menu.acik_dilim = 0
            menu.grab()

    def test_resim_duzenleyici_kirpar(self):
        from firildak.arayuz.resim_duzenleyici import ResimDuzenleyici

        kaynak = self.kok / "foto.png"
        Image.new("RGB", (400, 300), (0, 128, 255)).save(kaynak)
        baslatilan = []
        pencere = ResimDuzenleyici([kaynak], lambda baslik, islev: baslatilan.append((baslik, islev)))
        pencere.gorunum.kirpma_ata(QRectF(100, 50, 200, 100))
        self.assertEqual((pencere.cikti_gen.value(), pencere.cikti_yuk.value()), (200, 100))
        pencere._yuzde_ata(50)
        pencere._kaydet()
        self.assertEqual(len(baslatilan), 1)
        sonuc = baslatilan[0][1](SahteGorev())
        self.assertEqual(sonuc.yollar[0].name, "foto_duzenlenmis.png")
        with Image.open(sonuc.yollar[0]) as acik:
            self.assertEqual(acik.size, (100, 50))


if __name__ == "__main__":
    unittest.main()
