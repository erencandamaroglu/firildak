"""Uygulamanın çekirdeği: tepsi, kanca, bağlam → menü → görev akışı."""
from __future__ import annotations

import logging
import sys
import threading
import time
from pathlib import Path

from PyQt6.QtCore import QObject, QPoint, QProcess, Qt, pyqtSignal
from PyQt6.QtGui import QAction, QCursor, QImage
from PyQt6.QtWidgets import QApplication, QFileDialog, QMenu, QMessageBox, QSystemTrayIcon

from .araclar import benzersiz_yol, gezginde_goster, yolu_ac
from .arayuz.daire_menu import DaireMenu
from .arayuz.ilerleme import GorevPaneli
from .arayuz.pencereler import AyarlarPenceresi, QrPenceresi
from .arayuz.tema import uygulama_simgesi
from .ayarlar import ayarlar, otomatik_baslatma_acik_mi, otomatik_baslatma_ayarla
from .baglam import Baglam, kabuk_baglamini_coz, on_plan_penceresi, panodan_doldur, tam_ekran_mi
from .ceviri import _t
from .eylemler.menu import Eylem, menu_kur, tanimla
from .isler import BASARISIZ, BITTI, Gorev, GorevYoneticisi
from .kisayol import AltBasisKancasi
from .sistem import on_plani_geri_ver, one_getir

log = logging.getLogger(__name__)


class _Kopru(QObject):
    """Kanca/işçi iş parçacıklarından ana iş parçacığına sinyal taşır."""

    basildi = pyqtSignal(int)
    baglam_hazir = pyqtSignal(object, object)  # Baglam, QPoint


class FirildakUygulamasi(QObject):
    def __init__(self, uygulama: QApplication) -> None:
        super().__init__()
        self.uygulama = uygulama
        self.kopru = _Kopru()
        self.gorevler = GorevYoneticisi()
        self.panel = GorevPaneli(self.gorevler)
        self.menu = DaireMenu()
        self.baglam: Baglam | None = None
        self._cozuluyor = False
        self._ayarlar_penceresi: AyarlarPenceresi | None = None
        self._acik_pencereler: list = []  # QR ve resim düzenleyici pencerelerini canlı tutar
        self._son_cikti: Path | None = None

        self.kopru.basildi.connect(self._basildi, Qt.ConnectionType.QueuedConnection)
        self.kopru.baglam_hazir.connect(self._baglam_hazir, Qt.ConnectionType.QueuedConnection)
        self.menu.secildi.connect(self._eylemi_calistir)
        self.menu.kapandi.connect(self._odagi_geri_ver)
        self.gorevler.gorev_bitti.connect(self._gorev_bitti)

        self._tepsiyi_kur()
        self.kanca = AltBasisKancasi(
            basilinca=lambda: self.kopru.basildi.emit(int(on_plan_penceresi())),
            en_uzun_ms=lambda: int(ayarlar.al("alt_tap_max_ms", 400)),
            islensin_mi=self._islensin_mi,
        )
        self.kanca.baslat()

        if ayarlar.al("first_run", True):
            ayarlar.ata("first_run", False)
            try:
                if not otomatik_baslatma_acik_mi():
                    otomatik_baslatma_ayarla(True)
            except OSError:
                pass
            self.bildir(_t("Fırıldak çalışıyor"),
                        _t("Bir dosya seçip ya da bir video linki kopyalayıp sol Alt'a bir kez basın."))

    # ------------------------------------------------------------ tepsi
    def _tepsiyi_kur(self) -> None:
        self.tepsi = QSystemTrayIcon(uygulama_simgesi(), self)
        self.tepsi.setToolTip(_t("Fırıldak · Alt'a basın"))
        menu = QMenu()
        baslik = menu.addAction(_t("Fırıldak"))
        baslik.setEnabled(False)
        menu.addSeparator()
        self.etkin_eylemi = QAction(_t("Alt kısayolu etkin"), menu, checkable=True)
        self.etkin_eylemi.setChecked(bool(ayarlar.al("enabled")))
        self.etkin_eylemi.toggled.connect(lambda acik: ayarlar.ata("enabled", acik))
        menu.addAction(self.etkin_eylemi)
        menu.addAction(_t("Menüyü göster"), lambda: self.kopru.basildi.emit(0))
        menu.addAction(_t("İşler"), self.gorevleri_goster)
        menu.addAction(_t("İndirilenler klasörü"), self._indirilenleri_ac)
        menu.addAction(_t("Ayarlar…"), self.ayarlari_ac)
        menu.addSeparator()
        menu.addAction(_t("Çıkış"), self.cikis)
        self.tepsi.setContextMenu(menu)
        self._tepsi_menusu = menu
        self.tepsi.activated.connect(self._tepsi_tiklandi)
        self.tepsi.messageClicked.connect(self._bildirim_tiklandi)
        self.tepsi.show()

    def _tepsi_tiklandi(self, neden) -> None:
        if neden == QSystemTrayIcon.ActivationReason.Trigger:
            self.gorevleri_goster()
        elif neden == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.ayarlari_ac()

    def _bildirim_tiklandi(self) -> None:
        if self._son_cikti and self._son_cikti.exists():
            gezginde_goster(self._son_cikti)

    # ------------------------------------------------------------ kanca → menü
    def _islensin_mi(self) -> bool:
        """Kanca iş parçacığında çağrılır, hızlı olmalı."""
        if not ayarlar.al("enabled", True):
            return False
        if self.menu.isVisible():
            return True
        if ayarlar.al("skip_fullscreen", True) and tam_ekran_mi(on_plan_penceresi()):
            return False
        return True

    def _basildi(self, pencere: int) -> None:
        if self.menu.isVisible():
            self.menu.kapat()
            return
        if self._cozuluyor:
            return
        self._cozuluyor = True
        konum = QCursor.pos()

        def coz() -> None:
            baglam = Baglam(pencere=pencere)
            try:
                if pencere:
                    baglam = kabuk_baglamini_coz(pencere)
            except Exception:  # noqa: BLE001
                log.exception("Bağlam çözülemedi")
            self.kopru.baglam_hazir.emit(baglam, konum)

        threading.Thread(target=coz, name="BaglamCozucu", daemon=True).start()

    def _baglam_hazir(self, baglam: Baglam, konum: QPoint) -> None:
        self._cozuluyor = False
        try:
            baglam = panodan_doldur(baglam)
            ogeler = menu_kur(baglam, self)
        except Exception:  # noqa: BLE001
            log.exception("Menü oluşturulamadı")
            return
        log.info("Bağlam: %s (%s) %s", baglam.tur, baglam.kaynak,
                 [str(d) for d in baglam.dosyalar][:5] or baglam.baglanti)
        self.baglam = baglam
        self.menu.ac(ogeler, tanimla(baglam), konum)

    def _odagi_geri_ver(self) -> None:
        if self.baglam and self.baglam.pencere:
            on_plani_geri_ver(self.baglam.pencere)

    def _eylemi_calistir(self, eylem: Eylem) -> None:
        self._odagi_geri_ver()
        try:
            if eylem.aninda:
                eylem.aninda()
            elif eylem.islem:
                self.gorevler.baslat(eylem.baslik or eylem.etiket.replace("\n", " "), eylem.islem)
        except Exception as hata:  # noqa: BLE001
            log.exception("Eylem hatası")
            self.bildir(_t("Hata"), str(hata))

    def _gorev_bitti(self, gorev: Gorev) -> None:
        if gorev.durum == BITTI:
            sonuc = gorev.sonuc
            if sonuc and sonuc.pano:
                self.panoya_yaz(sonuc.pano)
            if sonuc and sonuc.yollar:
                self._son_cikti = sonuc.yollar[0]
                adlar = "\n".join(y.name for y in sonuc.yollar[:3])
                self.bildir("✓ " + gorev.baslik, (sonuc.mesaj or adlar)[:250])
                if ayarlar.al("open_folder_after_download") and ":" in gorev.baslik and \
                        str(sonuc.yollar[0]).startswith(str(self.indirme_klasoru())):
                    gezginde_goster(sonuc.yollar[0])
            elif sonuc and sonuc.mesaj:
                self.bildir("✓ " + gorev.baslik, sonuc.mesaj)
            ayarlar.son_ise_ekle({"title": gorev.baslik, "time": time.strftime("%Y-%m-%d %H:%M"),
                                  "paths": [str(y) for y in (sonuc.yollar if sonuc else [])][:5]})
        elif gorev.durum == BASARISIZ:
            self.bildir("✕ " + gorev.baslik, gorev.hata[:250])

    # ------------------------------------------------------------ Hizmetler (eylemler/menu.py)
    def bildir(self, baslik: str, mesaj: str) -> None:
        self.tepsi.showMessage(baslik, mesaj, uygulama_simgesi(), 4000)

    def panoya_yaz(self, metin: str) -> None:
        QApplication.clipboard().setText(metin)

    def _pencereyi_canli_tut(self, pencere) -> None:
        self._acik_pencereler.append(pencere)
        pencere.destroyed.connect(
            lambda *_: self._acik_pencereler.remove(pencere) if pencere in self._acik_pencereler else None)

    def qr_goster(self, metin: str) -> None:
        pencere = QrPenceresi(metin, self.indirme_klasoru())
        self._pencereyi_canli_tut(pencere)
        pencere.show()
        pencere.raise_()
        pencere.activateWindow()

    def ayarlari_ac(self) -> None:
        if self._ayarlar_penceresi and self._ayarlar_penceresi.isVisible():
            self._ayarlar_penceresi.raise_()
            self._ayarlar_penceresi.activateWindow()
            return
        self._ayarlar_penceresi = AyarlarPenceresi()
        self._ayarlar_penceresi.accepted.connect(self._ayarlar_kaydedildi)
        self._ayarlar_penceresi.show()
        self._ayarlar_penceresi.raise_()
        self._ayarlar_penceresi.activateWindow()

    def _ayarlar_kaydedildi(self) -> None:
        self.etkin_eylemi.setChecked(bool(ayarlar.al("enabled")))
        if self._ayarlar_penceresi and self._ayarlar_penceresi.dil_degisti:
            self.yeniden_baslat()

    def gorevleri_goster(self) -> None:
        self.panel.goster()

    def indirme_klasoru(self) -> Path:
        return Path(ayarlar.al("download_dir"))

    def _indirilenleri_ac(self) -> None:
        klasor = self.indirme_klasoru()
        klasor.mkdir(parents=True, exist_ok=True)
        yolu_ac(klasor)

    def klasor_sec(self, baslik: str) -> Path | None:
        baslangic = ayarlar.al("last_browse_dir") or str(Path.home())
        if self.baglam and self.baglam.dosyalar:
            baslangic = ayarlar.al("last_browse_dir") or str(self.baglam.dosyalar[0].parent)
        klasor = QFileDialog.getExistingDirectory(None, baslik, baslangic)
        if not klasor:
            return None
        ayarlar.ata("last_browse_dir", klasor)
        return Path(klasor)

    def gorev_baslat(self, baslik: str, islem) -> None:
        self.gorevler.baslat(baslik, islem)

    def resim_duzenleyiciyi_ac(self, dosyalar: list[Path]) -> None:
        from .arayuz.resim_duzenleyici import ResimDuzenleyici

        try:
            pencere = ResimDuzenleyici(dosyalar, self.gorev_baslat)
        except Exception as hata:  # noqa: BLE001 - açılamayan/bozuk resim
            log.exception("Resim açılamadı")
            self.bildir(_t("Resim açılamadı"), str(hata)[:200])
            return
        self._pencereyi_canli_tut(pencere)
        pencere.show()
        pencere.raise_()
        pencere.activateWindow()
        one_getir(int(pencere.winId()))

    def pano_resmini_kaydet(self, bicim: str) -> None:
        resim: QImage = QApplication.clipboard().image()
        if resim.isNull():
            self.bildir(_t("Pano"), _t("Panoda resim yok."))
            return
        klasor = self.indirme_klasoru()
        klasor.mkdir(parents=True, exist_ok=True)
        cikti = benzersiz_yol(klasor / f"pano_{time.strftime('%Y%m%d_%H%M%S')}.{bicim}")
        if bicim == "jpg":
            resim = resim.convertToFormat(QImage.Format.Format_RGB32)
        if resim.save(str(cikti), bicim.upper(), 92 if bicim == "jpg" else -1):
            self._son_cikti = cikti
            self.bildir(_t("Resim kaydedildi"), cikti.name)
        else:
            self.bildir(_t("Hata"), _t("Resim kaydedilemedi."))

    # ------------------------------------------------------------ çıkış
    def cikis(self, zorla: bool = False) -> bool:
        """zorla=True: soru sormadan kapat (kurulum/güncelleme betiklerinden gelen istek).

        Kullanıcı vazgeçerse False döner.
        """
        if self.gorevler.etkinler():
            if not zorla:
                cevap = QMessageBox.question(None, _t("Fırıldak"), _t("Devam eden işler var. Yine de çıkılsın mı?"))
                if cevap != QMessageBox.StandardButton.Yes:
                    return False
            self.gorevler.hepsini_iptal_et()
            self.gorevler.havuz.waitForDone(5000)  # iptal edilen görevler yarım dosyaları temizlesin
        self.kanca.durdur()
        self.tepsi.hide()
        self.uygulama.quit()
        return True

    def yeniden_baslat(self) -> None:
        """Arayüz dili gibi açılışta okunan ayarlar için programı yeniden açar."""
        if getattr(sys, "frozen", False):
            program, argumanlar = sys.executable, ["--yeniden"]
        else:
            program = sys.executable
            argumanlar = [str(Path(__file__).resolve().parent.parent / "main.py"), "--yeniden"]
        if self.cikis():
            QProcess.startDetached(program, argumanlar)
