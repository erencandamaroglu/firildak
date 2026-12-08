"""Kanca durum makinesi: gerçek kanca kurulmadan, sahte tuş olaylarıyla."""
import ortam  # noqa: F401  (APPDATA'yı yönlendirir)

import unittest
from unittest import mock

from firildak import kisayol
from firildak.kisayol import (ALT, ALT_CTRL, ALT_SHIFT, VK_LCONTROL, VK_LMENU, VK_LSHIFT, VK_RCONTROL, WM_KEYDOWN,
                              WM_KEYUP, WM_LBUTTONDOWN, WM_SYSKEYDOWN, WM_SYSKEYUP, AltBasisKancasi)

VK_A = 0x41
VK_RMENU = 0xA5


class KancaTestleri(unittest.TestCase):
    def setUp(self):
        self.tetiklenen = []
        self.izin = True
        self.kanca = AltBasisKancasi(basilinca=self.tetiklenen.append, en_uzun_ms=lambda: 400,
                                     islensin_mi=lambda tur: self.izin)
        self.maskelenen = []
        yamalar = [
            mock.patch.object(kisayol, "_maskeli_birak", self.maskelenen.append),
            mock.patch.object(kisayol, "_basili_mi", lambda vk: False),
        ]
        for yama in yamalar:
            yama.start()
            self.addCleanup(yama.stop)

    def bas(self, vk, sistem=False):
        return self.kanca._tus_isle(vk, WM_SYSKEYDOWN if sistem else WM_KEYDOWN)

    def birak(self, vk, sistem=False):
        return self.kanca._tus_isle(vk, WM_SYSKEYUP if sistem else WM_KEYUP)

    def test_alt_tek_basis(self):
        self.assertFalse(self.bas(VK_LMENU, True))
        self.assertTrue(self.birak(VK_LMENU, True))  # gerçek bırakma engellenir
        self.assertEqual(self.tetiklenen, [ALT])
        self.assertEqual(self.maskelenen, [VK_LMENU])

    def test_fare_kancasi_yalniz_tus_basiliyken(self):
        istekler = []
        with mock.patch.object(self.kanca, "_fare_kancasi_iste", istekler.append):
            self.bas(VK_A)  # kısayol tuşu değil: fare kancası istenmez
            self.bas(VK_LMENU, True)
            self.bas(VK_LSHIFT, True)  # aynı hareket: ikinci kez istenmez
            self.birak(VK_LSHIFT, True)
            self.assertEqual(istekler, [True])
            self.birak(VK_LMENU, True)
        self.assertEqual(istekler, [True, False])

    def test_alt_shift_once_shift_birakilir(self):
        self.bas(VK_LMENU, True)
        self.bas(VK_LSHIFT, True)
        self.assertTrue(self.birak(VK_LSHIFT, True))  # ilk bırakış maskelenir
        self.assertEqual(self.tetiklenen, [])
        self.assertFalse(self.birak(VK_LMENU, True))
        self.assertEqual(self.tetiklenen, [ALT_SHIFT])
        self.assertEqual(self.maskelenen, [VK_LSHIFT])

    def test_shift_alt_once_alt_birakilir(self):
        self.bas(VK_LSHIFT)
        self.bas(VK_LMENU, True)
        self.assertTrue(self.birak(VK_LMENU, True))
        self.assertFalse(self.birak(VK_LSHIFT))
        self.assertEqual(self.tetiklenen, [ALT_SHIFT])

    def test_ctrl_alt_sag_ctrl_ile(self):
        self.bas(VK_RCONTROL)
        self.bas(VK_LMENU, True)
        self.birak(VK_RCONTROL, True)
        self.birak(VK_LMENU, True)
        self.assertEqual(self.tetiklenen, [ALT_CTRL])

    def test_tus_tekrari_sayilmaz(self):
        for _ in range(5):
            self.bas(VK_LMENU, True)
        self.birak(VK_LMENU, True)
        self.assertEqual(self.tetiklenen, [ALT])

    def test_arada_tus_basilirsa_tetiklenmez(self):
        self.bas(VK_LMENU, True)
        self.bas(VK_A, True)
        self.birak(VK_A, True)
        self.assertFalse(self.birak(VK_LMENU, True))
        self.bas(VK_LCONTROL)
        self.bas(VK_LMENU, True)
        self.bas(VK_A, True)  # Ctrl+Alt+A
        self.birak(VK_A, True)
        self.birak(VK_LMENU, True)
        self.birak(VK_LCONTROL)
        self.assertEqual(self.tetiklenen, [])
        self.assertEqual(self.maskelenen, [])

    def test_ucu_birden_tetiklenmez(self):
        self.bas(VK_LCONTROL)
        self.bas(VK_LSHIFT)
        self.bas(VK_LMENU, True)
        self.birak(VK_LMENU, True)
        self.birak(VK_LSHIFT)
        self.birak(VK_LCONTROL)
        self.assertEqual(self.tetiklenen, [])

    def test_alt_olmadan_tetiklenmez(self):
        self.bas(VK_LCONTROL)
        self.bas(VK_LSHIFT)
        self.assertFalse(self.birak(VK_LSHIFT))
        self.birak(VK_LCONTROL)
        self.assertEqual(self.tetiklenen, [])

    def test_altgr_tetiklenmez(self):
        # AltGr = sahte sol Ctrl + sağ Alt
        self.bas(VK_LCONTROL, True)
        self.bas(VK_RMENU, True)
        self.birak(VK_RMENU, True)
        self.birak(VK_LCONTROL, True)
        self.assertEqual(self.tetiklenen, [])

    def test_fare_tiklamasi_bozar(self):
        self.bas(VK_LMENU, True)
        with mock.patch.object(kisayol.user32, "CallNextHookEx", lambda *a: 0):
            self.kanca._fare_geri_cagrisi(0, WM_LBUTTONDOWN, 0)
        self.assertFalse(self.birak(VK_LMENU, True))
        self.assertEqual(self.tetiklenen, [])

    def test_sure_asilirsa_tetiklenmez(self):
        with mock.patch.object(kisayol.time, "monotonic", side_effect=[0.0, 0.5]):
            self.bas(VK_LMENU, True)
            self.assertFalse(self.birak(VK_LMENU, True))
        self.assertEqual(self.tetiklenen, [])
        # iki tuşlu kısayolda süre iki katı
        with mock.patch.object(kisayol.time, "monotonic", side_effect=[0.0, 0.7]):
            self.bas(VK_LMENU, True)
            self.bas(VK_LSHIFT, True)
            self.birak(VK_LSHIFT, True)
            self.birak(VK_LMENU, True)
        self.assertEqual(self.tetiklenen, [ALT_SHIFT])

    def test_izin_yoksa_tetiklenmez(self):
        self.izin = False
        self.bas(VK_LMENU, True)
        self.assertFalse(self.birak(VK_LMENU, True))
        self.assertEqual(self.tetiklenen, [])

    def test_onceden_basili_degistirici(self):
        """Kanca kurulmadan önce basılmış Shift (görmediğimiz) Alt'ı kombinasyon yapar."""
        with mock.patch.object(kisayol, "_basili_mi", lambda vk: vk == kisayol.VK_SHIFT):
            self.bas(VK_LMENU, True)
        self.assertFalse(self.birak(VK_LMENU, True))
        self.assertEqual(self.tetiklenen, [])


if __name__ == "__main__":
    unittest.main()
