import ortam  # noqa: F401  (APPDATA'yı yönlendirir)

import ast
import string
import unittest

from firildak import ceviri
from firildak.arayuz import pencereler, resim_duzenleyici
from firildak.ceviri_en import INGILIZCE

# _t()'ye değişkenle verilen metinler (sabit seçim listeleri)
DOLAYLI = {
    *(etiket for etiket, _d in pencereler.TARAYICILAR),
    *(etiket for etiket, _d in pencereler.TEMALAR),
    *(etiket for etiket, deger in ceviri.DILLER if not deger),
    *(etiket for etiket, deger in resim_duzenleyici.ORANLAR if deger in (None, "orijinal")),
    *(etiket for etiket, deger in resim_duzenleyici.BICIMLER if not deger),
}


def koddaki_anahtarlar() -> set[str]:
    anahtarlar = set()
    for dosya in [*(ortam.KOK / "firildak").rglob("*.py"), ortam.KOK / "main.py"]:
        for dugum in ast.walk(ast.parse(dosya.read_text(encoding="utf-8"))):
            if isinstance(dugum, ast.Call) and getattr(dugum.func, "id", None) == "_t" and dugum.args:
                arg = dugum.args[0]
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    anahtarlar.add(arg.value)
    return anahtarlar


def yer_tutucular(metin: str) -> set[str]:
    return {ad for _metin, ad, _bicim, _donusum in string.Formatter().parse(metin) if ad}


class CeviriTestleri(unittest.TestCase):
    def tearDown(self):
        ceviri.dil_ayarla("tr")

    def test_tum_metinlerin_ingilizcesi_var(self):
        eksik = sorted((koddaki_anahtarlar() | DOLAYLI) - set(INGILIZCE))
        self.assertEqual(eksik, [], "ceviri_en.py içinde eksik çeviri")

    def test_kullanilmayan_ceviri_yok(self):
        fazla = sorted(set(INGILIZCE) - koddaki_anahtarlar() - DOLAYLI)
        self.assertEqual(fazla, [], "ceviri_en.py içinde kodda kullanılmayan anahtar")

    def test_yer_tutucular_ayni(self):
        for tr, en in INGILIZCE.items():
            self.assertEqual(yer_tutucular(tr), yer_tutucular(en), tr)

    def test_satir_sayisi_ayni(self):
        """Dilim etiketlerindeki satır kırılımı korunmalı (menü düzeni bozulmasın)."""
        for tr, en in INGILIZCE.items():
            if len(tr) < 40:
                self.assertEqual(tr.count("\n"), en.count("\n"), tr)

    def test_dil_secimi(self):
        self.assertEqual(ceviri._t("{sayi} resim kaydedildi", sayi=3), "3 resim kaydedildi")
        self.assertEqual(ceviri.yuzde(25), "%25")
        ceviri.dil_ayarla("en")
        self.assertEqual(ceviri._t("{sayi} resim kaydedildi", sayi=3), "3 image(s) saved")
        self.assertEqual(ceviri.yuzde(25), "25%")
        ceviri.dil_ayarla("fr")
        self.assertEqual(ceviri.dil_kodu(), "tr")
        ceviri.dil_ayarla("")
        self.assertIn(ceviri.dil_kodu(), ("tr", "en"))


if __name__ == "__main__":
    unittest.main()
