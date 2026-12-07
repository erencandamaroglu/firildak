"""Ayarlar ve QR kod pencereleri."""
from __future__ import annotations

import io
import time
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog,
                             QFormLayout, QGroupBox, QHBoxLayout, QInputDialog, QLabel, QLineEdit,
                             QListWidget, QListWidgetItem, QMessageBox, QPushButton, QSpinBox, QVBoxLayout,
                             QWidget)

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


class AyarlarPenceresi(QDialog):
    def __init__(self, ust=None) -> None:
        super().__init__(ust)
        self.dil_degisti = False  # kaydedilince arayüz dili değiştiyse program yeniden başlar
        self.setWindowTitle(_t("Fırıldak ayarları"))
        self.setWindowIcon(uygulama_simgesi())
        self.setMinimumWidth(520)
        form = QFormLayout()
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.DontWrapRows)

        self.otomatik_baslat = QCheckBox(_t("Windows açılınca başlat"))
        self.otomatik_baslat.setChecked(otomatik_baslatma_acik_mi())
        form.addRow(_t("Başlangıç:"), self.otomatik_baslat)

        self.etkin = QCheckBox(_t("Alt tuşu menüyü açsın"))
        self.etkin.setChecked(bool(ayarlar.al("enabled")))
        form.addRow(_t("Kısayol:"), self.etkin)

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
        form.addRow("ffmpeg.exe:", self._satir(self.ffmpeg, ffmpeg_sec))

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

        hedef_kutusu = self._hedefleri_kur()

        dugmeler = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        dugmeler.button(QDialogButtonBox.StandardButton.Save).setText(_t("Kaydet"))
        dugmeler.button(QDialogButtonBox.StandardButton.Cancel).setText(_t("Vazgeç"))
        dugmeler.accepted.connect(self._kaydet)
        dugmeler.rejected.connect(self.reject)

        duzen = QVBoxLayout(self)
        duzen.addLayout(form)
        duzen.addWidget(hedef_kutusu)
        bilgi = QLabel(_t("Fırıldak {surum} · Dosya seçip ya da link kopyalayıp sol Alt'a bir kez basın.",
                          surum=SURUM))
        bilgi.setStyleSheet("color: gray;")
        bilgi.setWordWrap(True)
        duzen.addWidget(bilgi)
        duzen.addWidget(dugmeler)

    # ------------------------------------------------------------ Gönder hedefleri
    def _hedefleri_kur(self) -> QGroupBox:
        kutu = QGroupBox(_t("Gönder hedefleri (toplu seçip Alt → Gönder)"))
        dikey = QVBoxLayout(kutu)
        self.gonderme_kipi = QComboBox()
        self.gonderme_kipi.addItem(_t("Tıklayınca taşı, Ctrl+tıklayınca kopyala"), "move")
        self.gonderme_kipi.addItem(_t("Tıklayınca kopyala, Ctrl+tıklayınca taşı"), "copy")
        self.gonderme_kipi.setCurrentIndex(
            max(0, self.gonderme_kipi.findData(ayarlar.al("send_default", "move"))))
        dikey.addWidget(self.gonderme_kipi)

        self.hedef_listesi = QListWidget()
        self.hedef_listesi.setMinimumHeight(120)
        self.hedef_listesi.itemDoubleClicked.connect(lambda _o: self._hedefi_adlandir())
        for kayit in ayarlar.al("destinations") or []:
            self._hedef_ogesi(kayit.get("name", ""), kayit.get("path", ""))
        dikey.addWidget(self.hedef_listesi)

        satir = QHBoxLayout()
        for metin, islev in ((_t("Ekle…"), self._hedef_ekle), (_t("Yeniden adlandır"), self._hedefi_adlandir),
                             (_t("Sil"), self._hedefi_sil), ("▲", lambda: self._hedefi_tasi(-1)),
                             ("▼", lambda: self._hedefi_tasi(1))):
            dugme = QPushButton(metin)
            dugme.clicked.connect(islev)
            satir.addWidget(dugme)
        satir.addStretch(1)
        dikey.addLayout(satir)
        ipucu = QLabel(_t("İpucu: Gezgin'de bir klasör seçip Alt → \"Hedef yap\" ile de ekleyebilirsiniz."))
        ipucu.setStyleSheet("color: gray;")
        ipucu.setWordWrap(True)
        dikey.addWidget(ipucu)
        return kutu

    def _hedef_ogesi(self, ad: str, yol: str) -> None:
        var = Path(yol).is_dir()
        oge = QListWidgetItem(f"{ad}    —    {yol}" + ("" if var else "   " + _t("(bulunamadı)")))
        oge.setData(Qt.ItemDataRole.UserRole, {"name": ad, "path": yol})
        oge.setToolTip(yol)
        self.hedef_listesi.addItem(oge)

    def _hedef_ekle(self) -> None:
        klasor = QFileDialog.getExistingDirectory(self, _t("Hedef klasör"), str(Path.home()))
        if not klasor:
            return
        klasor = str(Path(klasor))
        if any(self.hedef_listesi.item(i).data(Qt.ItemDataRole.UserRole)["path"].lower() == klasor.lower()
               for i in range(self.hedef_listesi.count())):
            QMessageBox.information(self, _t("Hedef"), _t("Bu klasör zaten listede."))
            return
        self._hedef_ogesi(Path(klasor).name or klasor, klasor)
        self.hedef_listesi.setCurrentRow(self.hedef_listesi.count() - 1)

    def _hedefi_adlandir(self) -> None:
        oge = self.hedef_listesi.currentItem()
        if not oge:
            return
        veri = oge.data(Qt.ItemDataRole.UserRole)
        ad, tamam = QInputDialog.getText(self, _t("Yeniden adlandır"), _t("Menüde görünecek ad:"),
                                         text=veri["name"])
        if tamam and ad.strip():
            sira = self.hedef_listesi.row(oge)
            self.hedef_listesi.takeItem(sira)
            self._hedef_ogesi(ad.strip(), veri["path"])
            self.hedef_listesi.insertItem(sira, self.hedef_listesi.takeItem(self.hedef_listesi.count() - 1))
            self.hedef_listesi.setCurrentRow(sira)

    def _hedefi_sil(self) -> None:
        sira = self.hedef_listesi.currentRow()
        if sira >= 0:
            self.hedef_listesi.takeItem(sira)

    def _hedefi_tasi(self, fark: int) -> None:
        sira = self.hedef_listesi.currentRow()
        yeni = sira + fark
        if sira < 0 or not 0 <= yeni < self.hedef_listesi.count():
            return
        oge = self.hedef_listesi.takeItem(sira)
        self.hedef_listesi.insertItem(yeni, oge)
        self.hedef_listesi.setCurrentRow(yeni)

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
            "destinations": [self.hedef_listesi.item(i).data(Qt.ItemDataRole.UserRole)
                             for i in range(self.hedef_listesi.count())],
        })
        ayarlar.kaydet()
        try:
            otomatik_baslatma_ayarla(self.otomatik_baslat.isChecked())
        except OSError as hata:
            QMessageBox.warning(self, _t("Başlangıç"), _t("Otomatik başlatma ayarlanamadı:") + f"\n{hata}")
        self.accept()
