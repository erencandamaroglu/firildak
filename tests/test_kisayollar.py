"""Sık kullanılan programlar (Alt+Shift) ve klasörler (Alt+Ctrl) menüleri."""
import ortam  # noqa: F401  (APPDATA'yı yönlendirir)

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from firildak import ceviri
from firildak.ayarlar import ayarlar
from firildak.baglam import DOSYALAR, YOK, Baglam
from firildak.eylemler import kisayollar
from firildak.eylemler.kisayollar import KLASORLER, PROGRAMLAR


class SahteHizmetler:
    def __init__(self):
        self.cagrilar = []

    def __getattr__(self, ad):
        return lambda *a, **k: self.cagrilar.append((ad, a))


class KisayolMenuTestleri(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ortam.qt_uygulamasi()

    def setUp(self):
        self._eski = dict(ayarlar.veri)
        self._gecici = tempfile.TemporaryDirectory()
        self.kok = Path(self._gecici.name).resolve()
        for ad in ("Proje", "Fotolar", "Yeni"):
            (self.kok / ad).mkdir()
        for ad in ("araba.exe", "not.txt"):
            (self.kok / ad).write_bytes(b"x")
        ayarlar.veri[PROGRAMLAR] = []
        ayarlar.veri[KLASORLER] = []
        self.hizmet = SahteHizmetler()
        kaydet = mock.patch.object(ayarlar, "kaydet", lambda: None)  # testte diske yazma
        kaydet.start()
        self.addCleanup(kaydet.stop)

    def tearDown(self):
        ayarlar.veri.clear()
        ayarlar.veri.update(self._eski)
        ceviri.dil_ayarla("tr")
        self._gecici.cleanup()

    def etiketler(self, ogeler):
        return [o.etiket for o in ogeler]

    def test_ekle_kaldir(self):
        self.assertTrue(kisayollar.ekle(KLASORLER, self.kok / "Proje"))
        self.assertFalse(kisayollar.ekle(KLASORLER, self.kok / "Proje"))
        self.assertTrue(kisayollar.kayitli_mi(KLASORLER, self.kok / "proje"))  # büyük/küçük harf duyarsız
        self.assertEqual(kisayollar.kayitlar(KLASORLER), [("Proje", self.kok / "Proje")])
        self.assertTrue(kisayollar.kaldir(KLASORLER, self.kok / "Proje"))
        self.assertFalse(kisayollar.kaldir(KLASORLER, self.kok / "Proje"))

    def test_olmayan_kayit_menude_yok(self):
        ayarlar.veri[KLASORLER] = [{"name": "Silinmiş", "path": str(self.kok / "yok")},
                                   {"name": "Proje", "path": str(self.kok / "Proje")}]
        ogeler = kisayollar.klasor_menusu(Baglam(tur=YOK), self.hizmet)
        self.assertEqual(self.etiketler(ogeler), ["Proje", "Ekle…", "Düzenle"])

    def test_program_menusu(self):
        kisayollar.ekle(PROGRAMLAR, self.kok / "araba.exe", "Araba")
        ogeler = kisayollar.program_menusu(Baglam(tur=YOK), self.hizmet)
        self.assertEqual(self.etiketler(ogeler), ["Araba", "Ekle…", "Düzenle"])
        self.assertIsNotNone(ogeler[0].resim)  # Windows simgesi
        self.assertIsNotNone(ogeler[0].ctrl_ile)  # yönetici olarak
        with mock.patch.object(kisayollar.os, "startfile") as baslat:
            ogeler[0].aninda()
            ogeler[0].ctrl_ile.aninda()
        self.assertEqual(baslat.call_args_list[0].args[1], "open")
        self.assertEqual(baslat.call_args_list[1].args[1], "runas")
        ogeler[-1].aninda()
        self.assertIn(("ayarlari_ac", ("programlar",)), self.hizmet.cagrilar)

    def test_secili_dosyalar_programlara_eklenir(self):
        baglam = Baglam(tur=DOSYALAR, dosyalar=[self.kok / "araba.exe", self.kok / "not.txt"], kaynak="gezgin")
        ogeler = kisayollar.program_menusu(baglam, self.hizmet)
        self.assertEqual(ogeler[0].etiket, "Ekle:\n2 dosya")
        ogeler[0].aninda()
        self.assertEqual(len(kisayollar.kayitlar(PROGRAMLAR)), 2)
        ogeler = kisayollar.program_menusu(baglam, self.hizmet)  # artık eklenecek yok
        self.assertEqual(self.etiketler(ogeler)[-2:], ["Ekle…", "Düzenle"])

    def test_gezginde_acik_klasor_eklenir_ve_cikarilir(self):
        kisayollar.ekle(KLASORLER, self.kok / "Proje")
        baglam = Baglam(tur=YOK, pencere=123, kaynak="gezgin", klasor=self.kok / "Yeni")
        ogeler = kisayollar.klasor_menusu(baglam, self.hizmet)
        self.assertEqual(self.etiketler(ogeler), ["Proje", "Ekle:\nYeni", "Düzenle"])
        ogeler[1].aninda()
        self.assertTrue(kisayollar.kayitli_mi(KLASORLER, self.kok / "Yeni"))
        ogeler = kisayollar.klasor_menusu(baglam, self.hizmet)
        self.assertEqual(self.etiketler(ogeler), ["Proje", "Yeni", "Ekle…", "Çıkar", "Düzenle"])
        self.assertEqual(ogeler[1].simge, "📂")  # açık klasör işaretli
        ogeler[3].aninda()
        self.assertFalse(kisayollar.kayitli_mi(KLASORLER, self.kok / "Yeni"))

    def test_klasor_gezginde_ayni_pencerede_acilir(self):
        kisayollar.ekle(KLASORLER, self.kok / "Proje")
        gezgin = Baglam(tur=YOK, pencere=123, kaynak="gezgin", klasor=self.kok / "Yeni")
        with mock.patch.object(kisayollar, "klasoru_ac") as ac:
            ogeler = kisayollar.klasor_menusu(gezgin, self.hizmet)
            ogeler[0].aninda()
            ogeler[0].ctrl_ile.aninda()
            ac.assert_any_call(self.kok / "Proje", 123)
            ac.assert_any_call(self.kok / "Proje", yeni_pencere=True)
            ac.reset_mock()
            ogeler = kisayollar.klasor_menusu(Baglam(tur=YOK), self.hizmet)  # Gezgin dışında
            self.assertIsNone(ogeler[0].ctrl_ile)
            ogeler[0].aninda()
            ac.assert_called_once_with(self.kok / "Proje")

    def test_kalabalik_menu_diger_halkasina_tasar(self):
        for i in range(20):
            (self.kok / f"K{i:02d}").mkdir()
            kisayollar.ekle(KLASORLER, self.kok / f"K{i:02d}")
        ogeler = kisayollar.klasor_menusu(Baglam(tur=YOK), self.hizmet)
        self.assertEqual(len(ogeler), kisayollar.EN_COK_ANA_HALKA)
        diger = ogeler[-3]
        self.assertEqual(diger.etiket, "Diğer")
        self.assertEqual(len(diger.alt), kisayollar.EN_COK_ALT_HALKA)

    def test_ingilizce(self):
        ceviri.dil_ayarla("en")
        kisayollar.ekle(KLASORLER, self.kok / "Proje")
        ogeler = kisayollar.klasor_menusu(Baglam(tur=YOK), self.hizmet)
        self.assertEqual(self.etiketler(ogeler), ["Proje", "Add…", "Edit"])

    def test_magaza_uygulamasi(self):
        yol = Path(kisayollar.KABUK_ONEKI + "Microsoft.WindowsCalculator_8wekyb3d8bbwe!App")
        self.assertTrue(kisayollar.ekle(PROGRAMLAR, yol, "Hesap Makinesi"))
        self.assertFalse(kisayollar.ekle(PROGRAMLAR, yol))
        self.assertEqual(kisayollar.kayitlar(PROGRAMLAR), [("Hesap Makinesi", yol)])
        self.assertTrue(str(kisayollar.kayitlar(PROGRAMLAR)[0][1]).startswith("shell:AppsFolder\\"))
        ogeler = kisayollar.program_menusu(Baglam(tur=YOK), self.hizmet)
        self.assertIsNone(ogeler[0].resim)  # simge yok: emoji çizilir
        with mock.patch.object(kisayollar.os, "startfile") as baslat:
            ogeler[0].aninda()
        baslat.assert_called_once_with(str(yol))

    def test_program_secimi_menu_ekle(self):
        self.hizmet.program_sec = lambda: [("Araba", str(self.kok / "araba.exe"))]
        ogeler = kisayollar.program_menusu(Baglam(tur=YOK), self.hizmet)
        ogeler[0].aninda()  # "Ekle…"
        self.assertEqual(kisayollar.kayitlar(PROGRAMLAR), [("Araba", self.kok / "araba.exe")])

    def test_baslat_menusu_programlari(self):
        kullanici, ortak = self.kok / "kullanici", self.kok / "ortak"
        (kullanici / "Adobe").mkdir(parents=True)
        ortak.mkdir()
        for yol in (kullanici / "Adobe" / "Adobe Photoshop 2026.lnk", kullanici / "Uninstall Araba.lnk",
                    ortak / "Not Defteri.lnk", ortak / "adobe photoshop 2026.lnk", ortak / "beni-oku.txt"):
            yol.write_bytes(b"x")
        sonuc = kisayollar.baslat_menusu_programlari([kullanici, ortak, self.kok / "yok"], magaza=False)
        self.assertEqual([ad for ad, _y in sonuc], ["Adobe Photoshop 2026", "Not Defteri"])

    def test_program_adi(self):
        self.assertEqual(kisayollar.program_adi(self.kok / "not.txt"), "not")
        gezgin = Path(r"C:\Windows\explorer.exe")
        if gezgin.exists():  # exe'de dosya açıklaması okunur (Windows diline göre: "Windows Gezgini/Explorer")
            self.assertIn("windows", kisayollar.program_adi(gezgin).lower())


if __name__ == "__main__":
    unittest.main()
