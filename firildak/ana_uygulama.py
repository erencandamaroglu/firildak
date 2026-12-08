"""Uygulamanın çekirdeği: tepsi, kanca, bağlam → menü → görev akışı."""
from __future__ import annotations

import logging
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PyQt6.QtCore import QObject, QPoint, QProcess, Qt, QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import QAction, QCursor, QDesktopServices, QImage
from PyQt6.QtWidgets import QApplication, QFileDialog, QMenu, QMessageBox, QSystemTrayIcon

from . import kabuk_menusu
from .araclar import benzersiz_yol, ffmpeg_kur, ffmpeg_yolu, gezginde_goster, winget_var_mi, yolu_ac
from .arayuz.daire_menu import DaireMenu
from .arayuz.ilerleme import GorevPaneli
from .arayuz.pencereler import AyarlarPenceresi, QrPenceresi
from .arayuz.tema import uygulama_simgesi
from .ayarlar import ayarlar, otomatik_baslatma_acik_mi, otomatik_baslatma_ayarla
from .baglam import YOK, Baglam, kabuk_baglamini_coz, on_plan_penceresi, panodan_doldur, tam_ekran_mi
from .ceviri import _t
from .eylemler import kisayollar
from .eylemler.menu import Eylem, menu_kur, tanimla
from .isler import BASARISIZ, BITTI, Gorev, GorevYoneticisi
from .kisayol import ALT, ALT_CTRL, ALT_SHIFT, AltBasisKancasi
from .sistem import on_plani_geri_ver, one_getir

log = logging.getLogger(__name__)


def _com_baslat() -> None:
    """Bağlam çözücü iş parçacığında COM'u bir kez açar; iş parçacığı yaşadıkça açık kalır."""
    import pythoncom

    pythoncom.CoInitialize()


class _Kopru(QObject):
    """Kanca/işçi iş parçacıklarından ana iş parçacığına sinyal taşır."""

    basildi = pyqtSignal(str, int)  # kısayol türü (kisayol.ALT...), ön plan penceresi
    baglam_hazir = pyqtSignal(str, object, object)  # tür, Baglam, QPoint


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
        self._ffmpeg_soruldu = False
        # Bağlam çözücü: tek, kalıcı iş parçacığı; COM bir kez açılır (her Alt'ta yeniden kurulmaz)
        self._cozucu = ThreadPoolExecutor(max_workers=1, thread_name_prefix="BaglamCozucu",
                                          initializer=_com_baslat)
        self._isit()  # kanca kurulmadan önce: ilk Alt'ta yükleme yüzünden sistem takılmasın
        self.kanca = AltBasisKancasi(
            basilinca=lambda tur: self.kopru.basildi.emit(tur, int(on_plan_penceresi())),
            en_uzun_ms=lambda: int(ayarlar.al("alt_tap_max_ms", 400)),
            islensin_mi=self._islensin_mi,
        )
        self.kanca.baslat()

        # Gezgin sağ tık → "Fırıldak'a ekle"
        self._eklenecekler: list[str] = []
        self._ekleme_zamanlayici = QTimer(self, singleShot=True, interval=600)
        self._ekleme_zamanlayici.timeout.connect(self._eklemeleri_isle)
        kabuk_menusu.guncelle(bool(ayarlar.al("explorer_menu", True)))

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
        menu.addAction(_t("Menüyü göster"), lambda: self.kopru.basildi.emit(ALT, 0))
        menu.addAction(_t("Programlar (Alt+Shift)"), lambda: self.kopru.basildi.emit(ALT_SHIFT, 0))
        menu.addAction(_t("Klasörler (Alt+Ctrl)"), lambda: self.kopru.basildi.emit(ALT_CTRL, 0))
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

    def _isit(self) -> None:
        """Menünün ilk açılışta yüklediği modülleri (PyMuPDF, Pillow, eylemler...), Gezgin COM'unu ve
        menü çizimini (emoji yazı tipi) önceden hazırlar. Kanca kurulmadan yapılır: yükleme sırasında
        GIL tutulurken klavye kancası beklemez, ilk Alt da hızlı açılır."""
        baslangic = time.perf_counter()
        try:
            bos = Baglam(tur=YOK)
            ogeler = menu_kur(bos, self) + kisayollar.program_menusu(bos, self) + kisayollar.klasor_menusu(bos, self)
            self._cozucu.submit(kabuk_baglamini_coz, int(on_plan_penceresi())).result(10)
            self.menu.ogeler = ogeler[:8]
            self.menu.merkez = self.menu.rect().center().toPointF()
            self.menu.grab()
            self.menu.ogeler = []
            self.menu.winId()  # yerel pencereyi önceden oluştur (ilk show() hızlı olsun)
            panodan_doldur(bos)
        except Exception:  # noqa: BLE001  (ısınma başarısızsa program yine çalışır)
            log.exception("Isınma yapılamadı")
        log.info("Isınma: %.0f ms", (time.perf_counter() - baslangic) * 1000)

    # ------------------------------------------------------------ kanca → menü
    def _islensin_mi(self, tur: str = ALT) -> bool:
        """Kanca iş parçacığında çağrılır, hızlı olmalı."""
        if not ayarlar.al("enabled", True):
            return False
        if tur == ALT_SHIFT and not ayarlar.al("programs_hotkey", True):
            return False
        if tur == ALT_CTRL and not ayarlar.al("folders_hotkey", True):
            return False
        if self.menu.isVisible():
            return True
        if ayarlar.al("skip_fullscreen", True) and tam_ekran_mi(on_plan_penceresi()):
            return False
        return True

    def _basildi(self, tur: str, pencere: int) -> None:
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
                    baglam = kabuk_baglamini_coz(pencere, klasor_de=tur == ALT_CTRL)
            except Exception:  # noqa: BLE001
                log.exception("Bağlam çözülemedi")
            self.kopru.baglam_hazir.emit(tur, baglam, konum)

        self._cozucu.submit(coz)

    def _baglam_hazir(self, tur: str, baglam: Baglam, konum: QPoint) -> None:
        self._cozuluyor = False
        try:
            if tur == ALT_SHIFT:
                ogeler, baslik = kisayollar.program_menusu(baglam, self), _t("Programlar")
            elif tur == ALT_CTRL:
                ogeler, baslik = kisayollar.klasor_menusu(baglam, self), _t("Klasörler")
            else:
                baglam = panodan_doldur(baglam)
                ogeler, baslik = menu_kur(baglam, self), tanimla(baglam)
        except Exception:  # noqa: BLE001
            log.exception("Menü oluşturulamadı")
            return
        log.info("Menü %s · bağlam: %s (%s) %s", tur, baglam.tur, baglam.kaynak,
                 [str(d) for d in baglam.dosyalar][:5] or baglam.baglanti)
        self.baglam = baglam
        self.menu.ac(ogeler, baslik, konum)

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
            if "ffmpeg" in gorev.hata.lower() and not ffmpeg_yolu() and not self._ffmpeg_soruldu:
                self._ffmpeg_soruldu = True  # oturumda bir kez sor
                self.ffmpeg_kur(sor=True)

    def ffmpeg_kur(self, sor: bool = False) -> None:
        """ffmpeg'i winget ile arka planda kurar; winget yoksa indirme sayfasını açar."""
        if not winget_var_mi():
            cevap = QMessageBox.question(
                None, _t("Fırıldak"),
                _t("Ses/video dönüştürmek için ffmpeg gerekli ve bulunamadı.") + "\n\n"
                + _t("winget bulunamadı. İndirme sayfası açılsın mı? İndirdikten sonra Ayarlar'dan ffmpeg.exe "
                     "yolunu seçin."))
            if cevap == QMessageBox.StandardButton.Yes:
                QDesktopServices.openUrl(QUrl("https://www.gyan.dev/ffmpeg/builds/"))
            return
        if sor:
            cevap = QMessageBox.question(
                None, _t("Fırıldak"),
                _t("Ses/video dönüştürmek için ffmpeg gerekli ve bulunamadı.") + "\n\n"
                + _t("winget ile şimdi kurulsun mu? (yaklaşık 100 MB, yönetici izni gerekmez)"))
            if cevap != QMessageBox.StandardButton.Yes:
                return
        self.gorevler.baslat(_t("ffmpeg kur"), ffmpeg_kur)
        self.gorevleri_goster()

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

    def ayarlari_ac(self, sekme: str = "") -> None:
        """sekme: genel | hedefler | programlar | klasorler"""
        if self._ayarlar_penceresi and self._ayarlar_penceresi.isVisible():
            if sekme:
                self._ayarlar_penceresi.sekme_ac(sekme)
            self._ayarlar_penceresi.raise_()
            self._ayarlar_penceresi.activateWindow()
            return
        self._ayarlar_penceresi = AyarlarPenceresi(ffmpeg_kurucu=self.ffmpeg_kur)
        if sekme:
            self._ayarlar_penceresi.sekme_ac(sekme)
        self._ayarlar_penceresi.accepted.connect(self._ayarlar_kaydedildi)
        self._ayarlar_penceresi.show()
        self._ayarlar_penceresi.raise_()
        self._ayarlar_penceresi.activateWindow()

    def _ayarlar_kaydedildi(self) -> None:
        self.etkin_eylemi.setChecked(bool(ayarlar.al("enabled")))
        kabuk_menusu.guncelle(bool(ayarlar.al("explorer_menu", True)))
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

    def program_sec(self) -> list[tuple[str, str]]:
        """Başlat menüsünden ya da dosyadan program seçtirir: [(ad, yol)]."""
        from .arayuz.program_secici import ProgramSecici

        pencere = ProgramSecici()
        pencere.show()
        one_getir(int(pencere.winId()))
        return pencere.secilenler if pencere.exec() else []

    # ------------------------------------------------------------ sağ tık menüsünden ekleme
    def kabuktan_ekle(self, yol: str) -> None:
        """`main.py --ekle <yol>` (Gezgin sağ tık). Çoklu seçimde her öğe ayrı gelir: kısa süre biriktirilir."""
        self._eklenecekler.append(yol)
        self._ekleme_zamanlayici.start()

    def _eklemeleri_isle(self) -> None:
        yollar, self._eklenecekler = self._eklenecekler, []
        eklenen = {kisayollar.PROGRAMLAR: [], kisayollar.KLASORLER: []}
        zaten = []
        for metin in yollar:
            yol = Path(metin.strip().strip('"'))
            if not yol.exists():
                continue
            liste = kisayollar.KLASORLER if yol.is_dir() else kisayollar.PROGRAMLAR
            ad = kisayollar.program_adi(yol) if liste == kisayollar.PROGRAMLAR else (yol.name or str(yol))
            (eklenen[liste] if kisayollar.ekle(liste, yol, ad) else zaten).append(ad)
        satirlar = []
        if eklenen[kisayollar.PROGRAMLAR]:
            satirlar.append(_t("Programlar (Alt+Shift)") + ": " + ", ".join(eklenen[kisayollar.PROGRAMLAR][:5]))
        if eklenen[kisayollar.KLASORLER]:
            satirlar.append(_t("Klasörler (Alt+Ctrl)") + ": " + ", ".join(eklenen[kisayollar.KLASORLER][:5]))
        if zaten:
            satirlar.append(_t("Zaten ekli") + ": " + ", ".join(zaten[:5]))
        if satirlar:
            herhangi = any(eklenen.values())
            self.bildir(_t("Fırıldak'a eklendi") if herhangi else _t("Zaten ekli"), "\n".join(satirlar))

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
