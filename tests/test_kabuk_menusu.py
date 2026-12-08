"""Gezgin sağ tık komutları: gerçek Software\\Classes yerine geçici bir test anahtarına yazılır."""
import ortam  # noqa: F401  (APPDATA'yı yönlendirir)

import unittest
import winreg

import main
from firildak import kabuk_menusu

TEST_KOKU = r"Software\FirildakTest"
TEST_TABANI = TEST_KOKU + r"\Classes"


def _agaci_sil(yol: str) -> None:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, yol) as anahtar:
            while True:
                try:
                    alt = winreg.EnumKey(anahtar, 0)
                except OSError:
                    break
                _agaci_sil(yol + "\\" + alt)
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, yol)
    except FileNotFoundError:
        pass


def _oku(yol: str, ad: str = "") -> str:
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, yol) as anahtar:
        return winreg.QueryValueEx(anahtar, ad)[0]


class KabukMenusuTestleri(unittest.TestCase):
    def tearDown(self):
        _agaci_sil(TEST_KOKU)

    def test_kaydet_ve_kaldir(self):
        self.assertFalse(kabuk_menusu.kayitli_mi(TEST_TABANI))
        kabuk_menusu.kaydet(TEST_TABANI)
        self.assertTrue(kabuk_menusu.kayitli_mi(TEST_TABANI))
        klasor = TEST_TABANI + r"\Directory\shell\Firildak.Ekle"
        self.assertIn("Alt+Ctrl", _oku(klasor))
        self.assertTrue(_oku(klasor + r"\command").endswith('main.py" --ekle "%1"'))
        arka_plan = TEST_TABANI + r"\Directory\Background\shell\Firildak.Ekle\command"
        self.assertTrue(_oku(arka_plan).endswith('--ekle "%V"'))
        program = TEST_TABANI + r"\lnkfile\shell\Firildak.Ekle"
        self.assertIn("Alt+Shift", _oku(program))
        self.assertEqual(_oku(program, "MultiSelectModel"), "Player")
        kabuk_menusu.kaydet(TEST_TABANI)  # ikinci kez yazmak sorun değil
        kabuk_menusu.kaldir(TEST_TABANI)
        self.assertFalse(kabuk_menusu.kayitli_mi(TEST_TABANI))
        kabuk_menusu.kaldir(TEST_TABANI)  # yokken kaldırmak hata vermez

    def test_eklenecek_yol(self):
        self.assertEqual(main.eklenecek_yol(["main.py"]), "")
        self.assertEqual(main.eklenecek_yol(["main.py", "--ekle"]), "")
        self.assertEqual(main.eklenecek_yol(["main.py", "--ekle", r"D:\Is\Proje"]), r"D:\Is\Proje")
        # "C:\" argümanı Windows'ta C:" olarak gelir
        self.assertEqual(main.eklenecek_yol(["main.py", "--ekle", 'C:"']), "C:\\")


if __name__ == "__main__":
    unittest.main()
