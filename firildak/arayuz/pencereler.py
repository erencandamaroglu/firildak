"""Ayarlar ve QR kod pencereleri."""
from __future__ import annotations

import io
import time
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog,
                             QFormLayout, QGroupBox, QHBoxLayout, QInputDialog, QLabel, QLineEdit,
                             QListWidget, QListWidgetItem, QMessageBox, QPushButton, QSpinBox, QTabWidget,
                             QVBoxLayout, QWidget)

from .. import SURUM
from ..araclar import ffmpeg_yolu, yolu_ac
from ..ayarlar import ayarlar, otomatik_baslatma_acik_mi, otomatik_baslatma_ayarla
from ..ceviri import DILLER, _t
from .tema import uygulama_simgesi

# (görünen ad, değer); görünen adlar _t() ile çevrilir
TARAYICILAR = [("Kullanma", ""), ("Chrome", "chrome"), ("Edge", "edge"), ("Firefox", "firefox"),
               ("Brave", "brave"), ("Opera", "opera"), ("Vivaldi", "vivaldi")]
TEMALAR = [("Sistem", "auto"), ("Koyu", "dark"), ("Açık", "light")]


def qr_resmi(metin: str, kutu: int = 8) -> QPixmap:
    import qrcode

    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=kutu, border=3)
    qr.add_data(metin)
    qr.make(fit=True)
    resim = qr.make_image(fill_color="black", back_color="white")
    tampon = io.BytesIO()
    resim.save(tampon, format="PNG")
    sonuc = QPixmap()
    sonuc.loadFromData(tampon.getvalue(), "PNG")
    return sonuc


class QrPenceresi(QDialog):
    def __init__(self, metin: str, indirme_klasoru: Path, ust=None) -> None:
        super().__init__(ust)
        self.setWindowTitle(_t("QR kod"))
        self.setWindowIcon(uygulama_simgesi())
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint)
        self.indirme_klasoru = indirme_klasoru
        try:
            self.resim = qr_resmi(metin)
        except Exception as hata:  # noqa: BLE001 - çok uzun metin
            QMessageBox.warning(self, _t("QR kod"), _t("QR kod oluşturulamadı:") + f"\n{hata}")
            self.resim = QPixmap()
        if self.resim.width() > 520:
            self.resim = self.resim.scaled(520, 520, Qt.AspectRatioMode.KeepAspectRatio,
                                           Qt.TransformationMode.SmoothTransformation)
        duzen = QVBoxLayout(self)
        resim_etiketi = QLabel()
        resim_etiketi.setPixmap(self.resim)
        resim_etiketi.setAlignment(Qt.AlignmentFlag.AlignCenter)
        duzen.addWidget(resim_etiketi)
        aciklama = QLabel(metin if len(metin) < 90 else metin[:87] + "…")
        aciklama.setWordWrap(True)
        aciklama.setAlignment(Qt.AlignmentFlag.AlignCenter)
        aciklama.setStyleSheet("color: gray;")
        duzen.addWidget(aciklama)
        satir = QHBoxLayout()
        kopyala = QPushButton(_t("Resmi kopyala"))
        kaydet = QPushButton(_t("Kaydet"))
        kapat = QPushButton(_t("Kapat"))
        kopyala.clicked.connect(lambda: QApplication.clipboard().setPixmap(self.resim))
        kaydet.clicked.connect(self._kaydet)
        kapat.clicked.connect(self.close)
        for dugme in (kopyala, kaydet, kapat):
            satir.addWidget(dugme)
        duzen.addLayout(satir)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)

    def _kaydet(self) -> None:
        self.indirme_klasoru.mkdir(parents=True, exist_ok=True)
        cikti = self.indirme_klasoru / f"qr_{time.strftime('%Y%m%d_%H%M%S')}.png"
        self.resim.save(str(cikti), "PNG")
        QMessageBox.information(self, _t("QR kod"), _t("Kaydedildi:") + f"\n{cikti}")


class _BirakmaListesi(QListWidget):
    """Gezgin'den sürüklenen dosya/klasörleri kabul eden liste."""

    def __init__(self, birakinca) -> None:
        super().__init__()
        self.birakinca = birakinca
        self.setAcceptDrops(True)

    def dragEnterEvent(self, olay) -> None:
        if olay.mimeData().hasUrls():
            olay.acceptProposedAction()
        else:
            super().dragEnterEvent(olay)

    def dragMoveEvent(self, olay) -> None:
        if olay.mimeData().hasUrls():
            olay.acceptProposedAction()
        else:
            super().dragMoveEvent(olay)

    def dropEvent(self, olay) -> None:
        if olay.mimeData().hasUrls():
            self.birakinca([u.toLocalFile() for u in olay.mimeData().urls() if u.isLocalFile()])
            olay.acceptProposedAction()
        else:
            super().dropEvent(olay)


def _programlari_sec(ust) -> list[tuple[str, str]]:
    from .program_secici import ProgramSecici

    pencere = ProgramSecici(ust)
    return pencere.secilenler if pencere.exec() else []


class KayitListesi(QWidget):
    """Ad + yol kayıtlarından oluşan düzenlenebilir liste (Gönder hedefleri, programlar, klasörler).

    Gezgin'den dosya/klasör sürükleyip bırakarak da eklenir.
    """

    def __init__(self, kayitlar: list[dict], klasor_mu: bool, ekle_basligi: str, ipucu: str = "",
                 ad_bul=None, simgeli: bool = False, secici=None, ust=None) -> None:
        """secici(ust) -> [(ad, yol)]: verilirse "Ekle…" dosya iletişim kutusu yerine onu açar."""
        super().__init__(ust)
        self.secici = secici
        self.klasor_mu = klasor_mu
        self.ekle_basligi = ekle_basligi
        self.ad_bul = ad_bul or (lambda yol: Path(yol).name or str(yol))
        self.simgeli = simgeli
        dikey = QVBoxLayout(self)
        dikey.setContentsMargins(0, 0, 0, 0)
        self.liste = _BirakmaListesi(self.yollari_ekle)
        self.liste.setMinimumHeight(150)
        self.liste.itemDoubleClicked.connect(lambda _o: self.adlandir())
        for kayit in kayitlar or []:
            self.oge_ekle(kayit.get("name", ""), kayit.get("path", ""))
        dikey.addWidget(self.liste)

        satir = QHBoxLayout()
        for metin, islev in ((_t("Ekle…"), self.ekle), (_t("Yeniden adlandır"), self.adlandir),
                             (_t("Sil"), self.sil), ("▲", lambda: self.tasi(-1)), ("▼", lambda: self.tasi(1))):
            dugme = QPushButton(metin)
            dugme.clicked.connect(islev)
            satir.addWidget(dugme)
        satir.addStretch(1)
        dikey.addLayout(satir)
        if ipucu:
            etiket = QLabel(ipucu)
            etiket.setStyleSheet("color: gray;")
            etiket.setWordWrap(True)
            dikey.addWidget(etiket)

    # ------------------------------------------------------------ kayıtlar
    def kayitlar(self) -> list[dict]:
        return [self.liste.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.liste.count())]

    def _var_mi(self, yol: str) -> bool:
        return any(k["path"].lower() == yol.lower() for k in self.kayitlar())

    def _gecerli_mi(self, yol: str) -> bool:
        if yol.lower().startswith("shell:"):  # mağaza uygulaması
            return not self.klasor_mu
        return Path(yol).is_dir() if self.klasor_mu else Path(yol).exists()

    def oge_ekle(self, ad: str, yol: str, sira: int | None = None) -> None:
        oge = QListWidgetItem(f"{ad}    —    {yol}" + ("" if self._gecerli_mi(yol) else "   " + _t("(bulunamadı)")))
        oge.setData(Qt.ItemDataRole.UserRole, {"name": ad, "path": yol})
        oge.setToolTip(yol)
        if self.simgeli:
            from ..eylemler.kisayollar import program_simgesi

            simge = program_simgesi(Path(yol))
            if simge is not None:
                oge.setIcon(simge)
        if sira is None:
            self.liste.addItem(oge)
        else:
            self.liste.insertItem(sira, oge)

    def yollari_ekle(self, yollar: list[str]) -> int:
        eklenen = 0
        for yol in yollar:
            yol = str(Path(yol))
            if not self._gecerli_mi(yol) or self._var_mi(yol):
                continue
            if self.klasor_mu != Path(yol).is_dir():
                continue
            self.oge_ekle(self.ad_bul(Path(yol)), yol)
            eklenen += 1
        if eklenen:
            self.liste.setCurrentRow(self.liste.count() - 1)
        return eklenen

    # ------------------------------------------------------------ düğmeler
    def ekle(self) -> None:
        if self.secici is not None:
            for ad, yol in self.secici(self):
                if not self._var_mi(yol):
                    self.oge_ekle(ad, yol)
                    self.liste.setCurrentRow(self.liste.count() - 1)
            return
        if self.klasor_mu:
            klasor = QFileDialog.getExistingDirectory(self, self.ekle_basligi, str(Path.home()))
            yollar = [klasor] if klasor else []
        else:
            yollar, _ = QFileDialog.getOpenFileNames(
                self, self.ekle_basligi, str(Path.home() / "Desktop"),
                _t("Programlar ve kısayollar") + " (*.exe *.lnk *.bat *.cmd *.url *.msc);;"
                + _t("Tüm dosyalar") + " (*)")
        if yollar and not self.yollari_ekle(yollar):
            QMessageBox.information(self, self.ekle_basligi, _t("Bu klasör zaten listede.") if self.klasor_mu
                                    else _t("Bu dosya zaten listede."))

    def adlandir(self) -> None:
        oge = self.liste.currentItem()
        if not oge:
            return
        veri = oge.data(Qt.ItemDataRole.UserRole)
        ad, tamam = QInputDialog.getText(self, _t("Yeniden adlandır"), _t("Menüde görünecek ad:"),
                                         text=veri["name"])
        if tamam and ad.strip():
            sira = self.liste.row(oge)
            self.liste.takeItem(sira)
            self.oge_ekle(ad.strip(), veri["path"], sira)
            self.liste.setCurrentRow(sira)

    def sil(self) -> None:
        sira = self.liste.currentRow()
        if sira >= 0:
            self.liste.takeItem(sira)

    def tasi(self, fark: int) -> None:
        sira = self.liste.currentRow()
        yeni = sira + fark
        if sira < 0 or not 0 <= yeni < self.liste.count():
            return
        oge = self.liste.takeItem(sira)
        self.liste.insertItem(yeni, oge)
        self.liste.setCurrentRow(yeni)


class AyarlarPenceresi(QDialog):
    SEKMELER = ("genel", "hedefler", "programlar", "klasorler")

    def __init__(self, ust=None, ffmpeg_kurucu=None) -> None:
        super().__init__(ust)
        self.dil_degisti = False  # kaydedilince arayüz dili değiştiyse program yeniden başlar
        self.ffmpeg_kurucu = ffmpeg_kurucu
        self.setWindowTitle(_t("Fırıldak ayarları"))
        self.setWindowIcon(uygulama_simgesi())
        self.setMinimumWidth(560)

        self.sekmeler = QTabWidget()
        self.sekmeler.addTab(self._genel_kur(), _t("Genel"))
        self.sekmeler.addTab(self._hedefleri_kur(), _t("Gönder hedefleri"))
        self.sekmeler.addTab(self._programlari_kur(), _t("Programlar"))
        self.sekmeler.addTab(self._klasorleri_kur(), _t("Klasörler"))

        dugmeler = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        dugmeler.button(QDialogButtonBox.StandardButton.Save).setText(_t("Kaydet"))
        dugmeler.button(QDialogButtonBox.StandardButton.Cancel).setText(_t("Vazgeç"))
        dugmeler.accepted.connect(self._kaydet)
        dugmeler.rejected.connect(self.reject)

        duzen = QVBoxLayout(self)
        duzen.addWidget(self.sekmeler)
        bilgi = QLabel(_t("Fırıldak {surum} · Alt: dosya/link menüsü · Alt+Shift: programlar · Alt+Ctrl: klasörler",
                          surum=SURUM))
        bilgi.setStyleSheet("color: gray;")
        bilgi.setWordWrap(True)
        duzen.addWidget(bilgi)
        duzen.addWidget(dugmeler)

    def sekme_ac(self, ad: str) -> None:
        if ad in self.SEKMELER:
            self.sekmeler.setCurrentIndex(self.SEKMELER.index(ad))

    # ------------------------------------------------------------ Genel
    def _genel_kur(self) -> QWidget:
        sayfa = QWidget()
        form = QFormLayout(sayfa)
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.DontWrapRows)

        self.otomatik_baslat = QCheckBox(_t("Windows açılınca başlat"))
        self.otomatik_baslat.setChecked(otomatik_baslatma_acik_mi())
        form.addRow(_t("Başlangıç:"), self.otomatik_baslat)

        self.etkin = QCheckBox(_t("Alt tuşu menüyü açsın"))
        self.etkin.setChecked(bool(ayarlar.al("enabled")))
        form.addRow(_t("Kısayol:"), self.etkin)
        self.programlar_kisayolu = QCheckBox(_t("Alt+Shift programları açsın"))
        self.programlar_kisayolu.setChecked(bool(ayarlar.al("programs_hotkey", True)))
        self.programlar_kisayolu.setToolTip(_t("Windows'ta klavye dili Alt+Shift ile değişiyorsa bu kısayol onun "
                                               "yerine geçer."))
        form.addRow("", self.programlar_kisayolu)
        self.klasorler_kisayolu = QCheckBox(_t("Alt+Ctrl klasörleri açsın"))
        self.klasorler_kisayolu.setChecked(bool(ayarlar.al("folders_hotkey", True)))
        form.addRow("", self.klasorler_kisayolu)
        self.gezgin_menusu = QCheckBox(_t("Gezgin sağ tık menüsünde \"Fırıldak'a ekle\""))
        self.gezgin_menusu.setChecked(bool(ayarlar.al("explorer_menu", True)))
        self.gezgin_menusu.setToolTip(_t("Windows 11'de \"Daha fazla seçenek göster\" (Shift+sağ tık) menüsünde "
                                         "görünür."))
        form.addRow("", self.gezgin_menusu)

        self.alt_suresi = QSpinBox()
        self.alt_suresi.setRange(150, 1500)
        self.alt_suresi.setSingleStep(50)
        self.alt_suresi.setSuffix(" ms")
        self.alt_suresi.setValue(int(ayarlar.al("alt_tap_max_ms")))
        self.alt_suresi.setToolTip(_t("Alt bu süreden uzun basılı tutulursa menü açılmaz."))
        form.addRow(_t("Alt basış süresi:"), self.alt_suresi)

        self.tam_ekrani_atla = QCheckBox(_t("Tam ekran uygulamalarda (oyun, video) devre dışı"))
        self.tam_ekrani_atla.setChecked(bool(ayarlar.al("skip_fullscreen", True)))
        form.addRow("", self.tam_ekrani_atla)

        self.indirme_klasoru = QLineEdit(ayarlar.al("download_dir"))
        sec = QPushButton(_t("Seç…"))
        sec.clicked.connect(self._klasor_sec)
        ac = QPushButton(_t("Aç"))
        ac.clicked.connect(lambda: (Path(self.indirme_klasoru.text()).mkdir(parents=True, exist_ok=True),
                                    yolu_ac(self.indirme_klasoru.text())))
        form.addRow(_t("İndirme klasörü:"), self._satir(self.indirme_klasoru, sec, ac))

        self.cerezler = QComboBox()
        for etiket, deger in TARAYICILAR:
            self.cerezler.addItem(_t(etiket), deger)
        self.cerezler.setCurrentIndex(max(0, self.cerezler.findData(ayarlar.al("cookies_browser") or "")))
        self.cerezler.setToolTip(_t("Instagram/Facebook gibi giriş gerektiren içerikler için, giriş yaptığınız "
                                    "tarayıcının çerezleri kullanılır. Chrome/Edge açıkken çerezler okunamayabilir."))
        form.addRow(_t("Çerezleri tarayıcıdan al:"), self.cerezler)

        self.ffmpeg = QLineEdit(ayarlar.al("ffmpeg_path") or "")
        self.ffmpeg.setPlaceholderText(ffmpeg_yolu() or _t("bulunamadı — ffmpeg.exe yolunu seçin"))
        ffmpeg_sec = QPushButton(_t("Seç…"))
        ffmpeg_sec.clicked.connect(self._ffmpeg_sec)
        bilesenler = [self.ffmpeg, ffmpeg_sec]
        if self.ffmpeg_kurucu is not None and not ffmpeg_yolu():
            kur = QPushButton(_t("Kur"))
            kur.setToolTip(_t("ffmpeg'i winget ile kurar (yönetici izni gerekmez)."))
            kur.clicked.connect(lambda: (kur.setEnabled(False), self.ffmpeg_kurucu()))
            bilesenler.append(kur)
        form.addRow("ffmpeg.exe:", self._satir(*bilesenler))

        self.jpg_kalitesi = QSpinBox()
        self.jpg_kalitesi.setRange(40, 100)
        self.jpg_kalitesi.setValue(int(ayarlar.al("jpg_quality")))
        form.addRow(_t("JPG/WEBP kalitesi:"), self.jpg_kalitesi)

        self.tema = QComboBox()
        for etiket, deger in TEMALAR:
            self.tema.addItem(_t(etiket), deger)
        self.tema.setCurrentIndex(max(0, self.tema.findData(ayarlar.al("theme"))))
        form.addRow(_t("Tema:"), self.tema)

        self.dil = QComboBox()
        for etiket, deger in DILLER:
            self.dil.addItem(_t(etiket) if not deger else etiket, deger)  # dil adları kendi dilinde yazılır
        self.dil.setCurrentIndex(max(0, self.dil.findData(ayarlar.al("language") or "")))
        self.dil.setToolTip(_t("Değiştirince Fırıldak yeniden başlar."))
        form.addRow(_t("Arayüz dili:"), self.dil)

        self.indirince_ac = QCheckBox(_t("İndirme bitince klasörü aç"))
        self.indirince_ac.setChecked(bool(ayarlar.al("open_folder_after_download")))
        form.addRow("", self.indirince_ac)
        return sayfa

    # ------------------------------------------------------------ listeler
    def _hedefleri_kur(self) -> QWidget:
        sayfa = QWidget()
        dikey = QVBoxLayout(sayfa)
        dikey.addWidget(QLabel(_t("Toplu seçip Alt → Gönder ile bu klasörlere taşıyın ya da kopyalayın.")))
        self.gonderme_kipi = QComboBox()
        self.gonderme_kipi.addItem(_t("Tıklayınca taşı, Ctrl+tıklayınca kopyala"), "move")
        self.gonderme_kipi.addItem(_t("Tıklayınca kopyala, Ctrl+tıklayınca taşı"), "copy")
        self.gonderme_kipi.setCurrentIndex(
            max(0, self.gonderme_kipi.findData(ayarlar.al("send_default", "move"))))
        dikey.addWidget(self.gonderme_kipi)
        self.hedefler = KayitListesi(
            ayarlar.al("destinations") or [], klasor_mu=True, ekle_basligi=_t("Hedef klasör"),
            ipucu=_t("İpucu: Gezgin'de bir klasör seçip Alt → \"Hedef yap\" ile de ekleyebilirsiniz."))
        dikey.addWidget(self.hedefler)
        return sayfa

    def _programlari_kur(self) -> QWidget:
        from ..eylemler.kisayollar import program_adi

        sayfa = QWidget()
        dikey = QVBoxLayout(sayfa)
        dikey.addWidget(QLabel(_t("Alt+Shift'e kısa basınca bu programlar dairesel menüde açılır.")))
        self.programlar = KayitListesi(
            ayarlar.al("favorite_programs") or [], klasor_mu=False, ekle_basligi=_t("Eklenecek programlar"),
            ipucu=_t("\"Ekle…\" Başlat menüsündeki uygulamaları arayarak seçtirir. Gezgin'den buraya sürükleyip "
                     "bırakabilir, dosyaya sağ tıklayıp \"Fırıldak programlarına ekle\" diyebilir ya da dosyaları "
                     "seçip Alt+Shift → Ekle diyebilirsiniz. Menüde Ctrl+tıklama yönetici olarak açar."),
            ad_bul=program_adi, simgeli=True, secici=_programlari_sec)
        dikey.addWidget(self.programlar)
        return sayfa

    def _klasorleri_kur(self) -> QWidget:
        sayfa = QWidget()
        dikey = QVBoxLayout(sayfa)
        dikey.addWidget(QLabel(_t("Alt+Ctrl'ye kısa basınca bu klasörler dairesel menüde açılır.")))
        self.klasorler = KayitListesi(
            ayarlar.al("favorite_folders") or [], klasor_mu=True,
            ekle_basligi=_t("Sık kullanılanlara eklenecek klasör"),
            ipucu=_t("Gezgin açıkken seçilen klasör aynı pencerede açılır (Ctrl+tıklama: yeni pencere). Eklemek "
                     "için klasöre sağ tıklayıp \"Fırıldak klasörlerine ekle\" deyin, Gezgin'de Alt+Ctrl → Ekle "
                     "deyin ya da klasörü buraya sürükleyin."))
        dikey.addWidget(self.klasorler)
        return sayfa

    @staticmethod
    def _satir(*bilesenler) -> QWidget:
        kap = QWidget()
        yatay = QHBoxLayout(kap)
        yatay.setContentsMargins(0, 0, 0, 0)
        for i, bilesen in enumerate(bilesenler):
            yatay.addWidget(bilesen, 1 if i == 0 else 0)
        return kap

    def _klasor_sec(self) -> None:
        klasor = QFileDialog.getExistingDirectory(self, _t("İndirme klasörü"), self.indirme_klasoru.text())
        if klasor:
            self.indirme_klasoru.setText(klasor)

    def _ffmpeg_sec(self) -> None:
        dosya, _ = QFileDialog.getOpenFileName(self, "ffmpeg.exe", "",
                                               "ffmpeg (ffmpeg.exe);;" + _t("Programlar") + " (*.exe)")
        if dosya:
            self.ffmpeg.setText(dosya)

    def _kaydet(self) -> None:
        self.dil_degisti = (self.dil.currentData() or "") != (ayarlar.al("language") or "")
        ayarlar.veri.update({
            "enabled": self.etkin.isChecked(),
            "programs_hotkey": self.programlar_kisayolu.isChecked(),
            "folders_hotkey": self.klasorler_kisayolu.isChecked(),
            "explorer_menu": self.gezgin_menusu.isChecked(),
            "alt_tap_max_ms": self.alt_suresi.value(),
            "skip_fullscreen": self.tam_ekrani_atla.isChecked(),
            "download_dir": self.indirme_klasoru.text().strip() or ayarlar.al("download_dir"),
            "cookies_browser": self.cerezler.currentData(),
            "ffmpeg_path": self.ffmpeg.text().strip(),
            "jpg_quality": self.jpg_kalitesi.value(),
            "theme": self.tema.currentData(),
            "language": self.dil.currentData() or "",
            "open_folder_after_download": self.indirince_ac.isChecked(),
            "send_default": self.gonderme_kipi.currentData(),
            "destinations": self.hedefler.kayitlar(),
            "favorite_programs": self.programlar.kayitlar(),
            "favorite_folders": self.klasorler.kayitlar(),
        })
        ayarlar.kaydet()
        try:
            otomatik_baslatma_ayarla(self.otomatik_baslat.isChecked())
        except OSError as hata:
            QMessageBox.warning(self, _t("Başlangıç"), _t("Otomatik başlatma ayarlanamadı:") + f"\n{hata}")
        self.accept()
