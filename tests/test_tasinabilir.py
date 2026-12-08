"""Taşınabilir sürüm: exe'nin yanında portable.txt varsa ayarlar veri\\ klasörüne yazılır."""
import ortam  # noqa: F401  (APPDATA'yı yönlendirir)

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from firildak import ayarlar


class TasinabilirTestleri(unittest.TestCase):
    def setUp(self):
        self._gecici = tempfile.TemporaryDirectory()
        self.kok = Path(self._gecici.name).resolve()
        self.exe = self.kok / "Firildak.exe"
        self.exe.write_bytes(b"x")

    def tearDown(self):
        self._gecici.cleanup()

    def klasor(self, donmus=True):
        with mock.patch.object(sys, "frozen", donmus, create=True), \
                mock.patch.object(sys, "executable", str(self.exe)):
            return ayarlar._tasinabilir_klasor()

    def test_isaret_yoksa_appdata(self):
        self.assertIsNone(self.klasor())

    def test_isaret_varsa_veri_klasoru(self):
        (self.kok / ayarlar.TASINABILIR_ISARETI).write_text("x")
        self.assertEqual(self.klasor(), self.kok / "veri")
        self.assertTrue((self.kok / "veri").is_dir())
        self.assertEqual(list((self.kok / "veri").iterdir()), [])  # yazma denemesi silinir

    def test_kaynaktan_calisirken_kullanilmaz(self):
        (self.kok / ayarlar.TASINABILIR_ISARETI).write_text("x")
        self.assertIsNone(self.klasor(donmus=False))


if __name__ == "__main__":
    unittest.main()
