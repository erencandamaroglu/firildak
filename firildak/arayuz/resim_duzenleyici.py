"""Resim kırpma / yeniden boyutlandırma penceresi."""
from __future__ import annotations

from pathlib import Path
from typing import Callable

from PIL import Image, ImageOps
from PyQt6.QtCore import QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QCursor, QFont, QGuiApplication, QImage, QPainter, QPainterPath, QPen, QPixmap
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QDialog, QFormLayout, QGroupBox, QHBoxLayout, QLabel,
                             QMessageBox, QPushButton, QSpinBox, QVBoxLayout, QWidget)

from ..ceviri import _t, yuzde
from ..isler import GorevSonucu
from .tema import uygulama_simgesi

ONIZLEME_EN_BUYUK = 2000  # ekranda gösterilen önizlemenin en uzun kenarı
TUTAMAC = 9  # tutamaç yakalama mesafesi (px)
EN_KUCUK = 4  # en küçük kırpma (resim pikseli)

# (görünen ad, oran); görünen adlar _t() ile çevrilir. "orijinal": resmin kendi oranı
ORANLAR = [("Serbest", None), ("Orijinal", "orijinal"), ("1:1", 1.0), ("4:3", 4 / 3), ("3:4", 3 / 4),
           ("16:9", 16 / 9), ("9:16", 9 / 16), ("3:2", 3 / 2), ("2:3", 2 / 3)]
BICIMLER = [("Aynı format", ""), ("PNG", ".png"), ("JPG", ".jpg"), ("WEBP", ".webp")]

# Sürükleme kipleri: köşeler (sol_ust...), kenarlar, taşıma, yeni çerçeve
KOSELER = ("sol_ust", "sag_ust", "sol_alt", "sag_alt")


def resim_yukle(yol: Path) -> Image.Image:
    from ..eylemler import resim as _resim  # HEIC desteğini kaydeder

    _ = _resim
    resim = Image.open(yol)
    resim.load()
    return ImageOps.exif_transpose(resim)


def pil_den_qimage(resim: Image.Image) -> QImage:
    rgba = resim.convert("RGBA")
    veri = rgba.tobytes("raw", "RGBA")
    return QImage(veri, rgba.width, rgba.height, rgba.width * 4, QImage.Format.Format_RGBA8888).copy()


class KirpmaGorunumu(QWidget):
    """Resmi gösterir ve üzerinde sürüklenebilir kırpma çerçevesi çizer.

    Kırpma dikdörtgeni her zaman gerçek resim pikselleri cinsinden tutulur.
    """

    kirpma_degisti = pyqtSignal(QRectF)

    IMLECLER = {
        "sol_ust": Qt.CursorShape.SizeFDiagCursor, "sag_alt": Qt.CursorShape.SizeFDiagCursor,
        "sag_ust": Qt.CursorShape.SizeBDiagCursor, "sol_alt": Qt.CursorShape.SizeBDiagCursor,
        "sol": Qt.CursorShape.SizeHorCursor, "sag": Qt.CursorShape.SizeHorCursor,
        "ust": Qt.CursorShape.SizeVerCursor, "alt": Qt.CursorShape.SizeVerCursor,
        "tasi": Qt.CursorShape.SizeAllCursor,
    }

    def __init__(self, ust=None) -> None:
        super().__init__(ust)
        self.setMouseTracking(True)
        self.setMinimumSize(420, 320)
        self.onizleme = QPixmap()
        self.resim_gen = self.resim_yuk = 1
        self.kirpma = QRectF()
        self.oran: float | None = None
        self._surukleme: str | None = None  # köşe, kenar, tasi, yeni
        self._basis_noktasi = QPointF()
        self._basis_kirpmasi = QRectF()
        self._capa = QPointF()

    # ------------------------------------------------------------ kurulum
    def resim_ata(self, resim: Image.Image) -> None:
        self.resim_gen, self.resim_yuk = resim.size
        kucuk = resim.copy()
        kucuk.thumbnail((ONIZLEME_EN_BUYUK, ONIZLEME_EN_BUYUK))
        self.onizleme = QPixmap.fromImage(pil_den_qimage(kucuk))
        self.kirpmayi_sifirla()

    def kirpmayi_sifirla(self) -> None:
        self.kirpma = QRectF(0, 0, self.resim_gen, self.resim_yuk)
        if self.oran:
            self.oran_uygula(self.oran)
        else:
            self._bildir()

    def oran_uygula(self, oran: float | None) -> None:
        """Mevcut çerçevenin merkezinde, oranı tutan en büyük çerçeveyi kur."""
        self.oran = oran
        if oran:
            orta = (self.kirpma.center() if not self.kirpma.isEmpty()
                    else QPointF(self.resim_gen / 2, self.resim_yuk / 2))
            g = self.resim_gen
            y = g / oran
            if y > self.resim_yuk:
                y = self.resim_yuk
                g = y * oran
            sol = min(max(orta.x() - g / 2, 0), self.resim_gen - g)
            ust = min(max(orta.y() - y / 2, 0), self.resim_yuk - y)
            self.kirpma = QRectF(sol, ust, g, y)
        self._bildir()

    def kirpma_ata(self, dortgen: QRectF) -> None:
        self.kirpma = dortgen.intersected(QRectF(0, 0, self.resim_gen, self.resim_yuk))
        self._bildir()

    def _bildir(self) -> None:
        self.update()
        self.kirpma_degisti.emit(QRectF(self.kirpma))

    # ------------------------------------------------------------ koordinatlar
    def _resim_alani(self) -> QRectF:
        if self.resim_gen <= 0 or self.resim_yuk <= 0:
            return QRectF()
        kullanilabilir = QRectF(self.rect()).adjusted(12, 12, -12, -12)
        olcek = min(kullanilabilir.width() / self.resim_gen, kullanilabilir.height() / self.resim_yuk)
        g, y = self.resim_gen * olcek, self.resim_yuk * olcek
        return QRectF(kullanilabilir.center().x() - g / 2, kullanilabilir.center().y() - y / 2, g, y)

    def _olcek(self) -> float:
        alan = self._resim_alani()
        return alan.width() / self.resim_gen if self.resim_gen else 1.0

    def _ekrana(self, dortgen: QRectF) -> QRectF:
        alan, olcek = self._resim_alani(), self._olcek()
        return QRectF(alan.x() + dortgen.x() * olcek, alan.y() + dortgen.y() * olcek,
                      dortgen.width() * olcek, dortgen.height() * olcek)

    def _resme(self, nokta: QPointF, sinirla: bool = True) -> QPointF:
        alan, olcek = self._resim_alani(), self._olcek() or 1.0
        x, y = (nokta.x() - alan.x()) / olcek, (nokta.y() - alan.y()) / olcek
        if sinirla:
            x = min(max(x, 0.0), float(self.resim_gen))
            y = min(max(y, 0.0), float(self.resim_yuk))
        return QPointF(x, y)

    def _isabet(self, nokta: QPointF) -> str | None:
        c = self._ekrana(self.kirpma)
        yakin = lambda a, b: abs(a - b) <= TUTAMAC  # noqa: E731
        koseler = {"sol_ust": c.topLeft(), "sag_ust": c.topRight(), "sol_alt": c.bottomLeft(),
                   "sag_alt": c.bottomRight()}
        for ad, kose in koseler.items():
            if yakin(nokta.x(), kose.x()) and yakin(nokta.y(), kose.y()):
                return ad
        yatayda = c.left() - TUTAMAC < nokta.x() < c.right() + TUTAMAC
        dikeyde = c.top() - TUTAMAC < nokta.y() < c.bottom() + TUTAMAC
        if dikeyde and yakin(nokta.x(), c.left()):
            return "sol"
        if dikeyde and yakin(nokta.x(), c.right()):
            return "sag"
        if yatayda and yakin(nokta.y(), c.top()):
            return "ust"
        if yatayda and yakin(nokta.y(), c.bottom()):
            return "alt"
        if c.contains(nokta):
            return "tasi"
        return None

    # ------------------------------------------------------------ fare
    def mousePressEvent(self, olay) -> None:
        if olay.button() != Qt.MouseButton.LeftButton:
            return
        konum = olay.position()
        self._surukleme = self._isabet(konum)
        self._basis_noktasi = self._resme(konum)
        self._basis_kirpmasi = QRectF(self.kirpma)
        if self._surukleme is None and self._resim_alani().contains(konum):
            self._surukleme = "yeni"
            self._capa = self._basis_noktasi
        elif self._surukleme in KOSELER:
            karsi = {"sol_ust": "bottomRight", "sag_ust": "bottomLeft", "sol_alt": "topRight",
                     "sag_alt": "topLeft"}
            self._capa = getattr(self._basis_kirpmasi, karsi[self._surukleme])()

    def mouseMoveEvent(self, olay) -> None:
        konum = olay.position()
        if self._surukleme is None:
            isabet = self._isabet(konum)
            if isabet:
                self.setCursor(self.IMLECLER[isabet])
            elif self._resim_alani().contains(konum):
                self.setCursor(Qt.CursorShape.CrossCursor)
            else:
                self.unsetCursor()
            return
        nokta = self._resme(konum)
        if self._surukleme == "tasi":
            fark = nokta - self._basis_noktasi
            d = QRectF(self._basis_kirpmasi)
            sol = min(max(d.x() + fark.x(), 0), self.resim_gen - d.width())
            ust = min(max(d.y() + fark.y(), 0), self.resim_yuk - d.height())
            d.moveTo(sol, ust)
            self.kirpma = d
        elif self._surukleme in (*KOSELER, "yeni"):
            self.kirpma = self._capadan(self._capa, nokta)
        else:
            self.kirpma = self._kenardan(self._surukleme, nokta)
        self._bildir()

    def mouseReleaseEvent(self, olay) -> None:
        if self._surukleme == "yeni" and (self.kirpma.width() < EN_KUCUK or self.kirpma.height() < EN_KUCUK):
            self.kirpma = QRectF(self._basis_kirpmasi)  # yanlışlıkla tıklama: eski çerçeveye dön
            self._bildir()
        self._surukleme = None

    def _capadan(self, capa: QPointF, nokta: QPointF) -> QRectF:
        g, y = abs(nokta.x() - capa.x()), abs(nokta.y() - capa.y())
        if self.oran:
            if y == 0 or g / max(y, 1e-6) > self.oran:
                g = y * self.oran
            else:
                y = g / self.oran
        if self._surukleme != "yeni":  # köşe sürüklerken çerçeve kaybolmasın
            g, y = max(g, EN_KUCUK), max(y, EN_KUCUK)
        sol = capa.x() if nokta.x() >= capa.x() else capa.x() - g
        ust = capa.y() if nokta.y() >= capa.y() else capa.y() - y
        d = QRectF(sol, ust, g, y)
        # sınırlar dışına taşarsa (EN_KUCUK yüzünden) içeri it
        d.moveLeft(min(max(d.left(), 0), self.resim_gen - d.width()))
        d.moveTop(min(max(d.top(), 0), self.resim_yuk - d.height()))
        return d

    def _kenardan(self, kenar: str, nokta: QPointF) -> QRectF:
        d = QRectF(self._basis_kirpmasi)
        if kenar == "sol":
            d.setLeft(min(nokta.x(), d.right() - EN_KUCUK))
        elif kenar == "sag":
            d.setRight(max(nokta.x(), d.left() + EN_KUCUK))
        elif kenar == "ust":
            d.setTop(min(nokta.y(), d.bottom() - EN_KUCUK))
        elif kenar == "alt":
            d.setBottom(max(nokta.y(), d.top() + EN_KUCUK))
        if self.oran:
            if kenar in ("sol", "sag"):  # yükseklik genişliği takip eder, dikey merkez sabit
                y = d.width() / self.oran
                if y > self.resim_yuk:
                    y = self.resim_yuk
                    g = y * self.oran
                    if kenar == "sol":
                        d.setLeft(d.right() - g)
                    else:
                        d.setRight(d.left() + g)
                orta_y = min(max(self._basis_kirpmasi.center().y(), y / 2), self.resim_yuk - y / 2)
                d.setTop(orta_y - y / 2)
                d.setHeight(y)
            else:  # genişlik yüksekliği takip eder, yatay merkez sabit
                g = d.height() * self.oran
                if g > self.resim_gen:
                    g = self.resim_gen
                    y = g / self.oran
                    if kenar == "ust":
                        d.setTop(d.bottom() - y)
                    else:
                        d.setBottom(d.top() + y)
                orta_x = min(max(self._basis_kirpmasi.center().x(), g / 2), self.resim_gen - g / 2)
                d.setLeft(orta_x - g / 2)
                d.setWidth(g)
        return d.intersected(QRectF(0, 0, self.resim_gen, self.resim_yuk))

    # ------------------------------------------------------------ çizim
    def paintEvent(self, _olay) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.fillRect(self.rect(), QColor(40, 40, 44))
        alan = self._resim_alani()
        if self.onizleme.isNull() or alan.isEmpty():
            return
        p.drawPixmap(alan, self.onizleme, QRectF(self.onizleme.rect()))
        c = self._ekrana(self.kirpma)

        golge = QPainterPath()
        golge.addRect(alan)
        delik = QPainterPath()
        delik.addRect(c)
        p.fillPath(golge.subtracted(delik), QColor(0, 0, 0, 140))

        # üçte bir çizgileri
        p.setPen(QPen(QColor(255, 255, 255, 90), 1))
        for i in (1, 2):
            x = c.left() + c.width() * i / 3
            y = c.top() + c.height() * i / 3
            p.drawLine(QPointF(x, c.top()), QPointF(x, c.bottom()))
            p.drawLine(QPointF(c.left(), y), QPointF(c.right(), y))

        p.setPen(QPen(QColor(255, 255, 255), 1.5))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRect(c)
        p.setBrush(QColor(255, 255, 255))
        p.setPen(QPen(QColor(0, 0, 0, 120), 1))
        for kose in (c.topLeft(), c.topRight(), c.bottomLeft(), c.bottomRight()):
            p.drawRect(QRectF(kose.x() - 4.5, kose.y() - 4.5, 9, 9))
        for orta in (QPointF(c.center().x(), c.top()), QPointF(c.center().x(), c.bottom()),
                     QPointF(c.left(), c.center().y()), QPointF(c.right(), c.center().y())):
            p.drawRect(QRectF(orta.x() - 3.5, orta.y() - 3.5, 7, 7))

        metin = f"{round(self.kirpma.width())} × {round(self.kirpma.height())}"
        p.setFont(QFont("Segoe UI", 9, QFont.Weight.DemiBold))
        olcu = p.fontMetrics()
        mg, my = olcu.horizontalAdvance(metin) + 12, olcu.height() + 4
        ust = c.top() - my - 4 if c.top() - my - 4 > alan.top() else c.top() + 4
        kutu = QRectF(c.left(), ust, mg, my)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(0, 0, 0, 170))
        p.drawRoundedRect(kutu, 4, 4)
        p.setPen(QColor(255, 255, 255))
        p.drawText(kutu, Qt.AlignmentFlag.AlignCenter, metin)
        p.end()


class ResimDuzenleyici(QDialog):
    """Kırp / döndür / yeniden boyutlandır; her zaman yeni dosyaya kaydeder."""

    def __init__(self, dosyalar: list[Path], gorev_baslat: Callable, ust=None) -> None:
        super().__init__(ust)
        self.dosyalar = dosyalar
        self.kaynak = dosyalar[0]
        self.gorev_baslat = gorev_baslat
        self.donus = 0  # derece, saat yönü
        self.taban = resim_yukle(self.kaynak)
        self.resim = self.taban
        self._guncelleniyor = False

        self.setWindowTitle(_t("Kırp / Boyutlandır — {ad}", ad=self.kaynak.name))
        self.setWindowIcon(uygulama_simgesi())
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint)

        self.gorunum = KirpmaGorunumu()
        self.gorunum.kirpma_degisti.connect(self._kirpma_degisti)

        # --- kırpma
        kirpma_kutusu = QGroupBox(_t("Kırpma"))
        kf = QFormLayout(kirpma_kutusu)
        self.oran = QComboBox()
        for etiket, deger in ORANLAR:
            self.oran.addItem(_t(etiket) if deger in (None, "orijinal") else etiket, deger)
        self.oran.currentIndexChanged.connect(self._oran_degisti)
        kf.addRow(_t("Oran:"), self.oran)
        self.secim_etiketi = QLabel()
        kf.addRow(_t("Seçim:"), self.secim_etiketi)
        dondurme = QHBoxLayout()
        for metin, derece in ((_t("↺ Sola"), -90), (_t("↻ Sağa"), 90)):
            dugme = QPushButton(metin)
            dugme.clicked.connect(lambda _c, d=derece: self._dondur(d))
            dondurme.addWidget(dugme)
        kf.addRow(_t("Döndür:"), self._sar(dondurme))
        sifirla = QPushButton(_t("Kırpmayı sıfırla"))
        sifirla.clicked.connect(self.gorunum.kirpmayi_sifirla)
        kf.addRow("", sifirla)

        # --- boyut
        boyut_kutusu = QGroupBox(_t("Çıktı boyutu"))
        bf = QFormLayout(boyut_kutusu)
        self.cikti_gen = QSpinBox()
        self.cikti_yuk = QSpinBox()
        for kutu in (self.cikti_gen, self.cikti_yuk):
            kutu.setRange(1, 30000)
            kutu.setSuffix(" px")
            kutu.setKeyboardTracking(False)
        self.cikti_gen.valueChanged.connect(lambda d: self._boyut_degisti("gen", d))
        self.cikti_yuk.valueChanged.connect(lambda d: self._boyut_degisti("yuk", d))
        bf.addRow(_t("Genişlik:"), self.cikti_gen)
        bf.addRow(_t("Yükseklik:"), self.cikti_yuk)
        self.orani_koru = QCheckBox(_t("Oranı koru"))
        self.orani_koru.setChecked(True)
        bf.addRow("", self.orani_koru)
        olcekler = QHBoxLayout()
        for deger in (25, 50, 75, 100):
            dugme = QPushButton(yuzde(deger))
            dugme.setFixedWidth(44)
            dugme.clicked.connect(lambda _c, d=deger: self._yuzde_ata(d))
            olcekler.addWidget(dugme)
        bf.addRow(_t("Ölçek:"), self._sar(olcekler))

        # --- kayıt
        kayit_kutusu = QGroupBox(_t("Kaydet"))
        vf = QFormLayout(kayit_kutusu)
        self.bicim = QComboBox()
        for etiket, deger in BICIMLER:
            self.bicim.addItem(_t(etiket) if not deger else etiket, deger)
        vf.addRow(_t("Format:"), self.bicim)
        self.hepsine = QCheckBox(_t("Diğer {sayi} resme de aynı kırpma ve ölçeği uygula", sayi=len(dosyalar) - 1))
        self.hepsine.setVisible(len(dosyalar) > 1)
        self.hepsine.setChecked(len(dosyalar) > 1)
        vf.addRow(self.hepsine)
        not_etiketi = QLabel(_t("Orijinal dosya değişmez; yanına yeni dosya olarak kaydedilir."))
        not_etiketi.setWordWrap(True)
        not_etiketi.setStyleSheet("color: gray;")
        vf.addRow(not_etiketi)

        kaydet = QPushButton(_t("Kaydet"))
        kaydet.setDefault(True)
        kaydet.clicked.connect(self._kaydet)
        vazgec = QPushButton(_t("Vazgeç"))
        vazgec.clicked.connect(self.reject)
        dugmeler = QHBoxLayout()
        dugmeler.addStretch(1)
        dugmeler.addWidget(vazgec)
        dugmeler.addWidget(kaydet)

        yan = QVBoxLayout()
        yan.addWidget(kirpma_kutusu)
        yan.addWidget(boyut_kutusu)
        yan.addWidget(kayit_kutusu)
        yan.addStretch(1)
        yan.addLayout(dugmeler)
        yan_panel = QWidget()
        yan_panel.setLayout(yan)
        yan_panel.setFixedWidth(300)

        duzen = QHBoxLayout(self)
        duzen.addWidget(self.gorunum, 1)
        duzen.addWidget(yan_panel)

        self.gorunum.resim_ata(self.resim)
        ekran = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        alan = ekran.availableGeometry()
        self.resize(int(alan.width() * 0.8), int(alan.height() * 0.82))
        self.move(alan.center().x() - self.width() // 2, alan.center().y() - self.height() // 2)

    @staticmethod
    def _sar(duzen) -> QWidget:
        kap = QWidget()
        duzen.setContentsMargins(0, 0, 0, 0)
        kap.setLayout(duzen)
        return kap

    # ------------------------------------------------------------ olaylar
    def _oran_degisti(self) -> None:
        deger = self.oran.currentData()
        if deger == "orijinal":
            deger = self.resim.width / self.resim.height
        self.gorunum.oran_uygula(deger)

    def _dondur(self, derece: int) -> None:
        self.donus = (self.donus + derece) % 360
        # PIL rotate saat yönünün tersine döndürür
        self.resim = self.taban.rotate(-self.donus, expand=True) if self.donus else self.taban
        self.gorunum.resim_ata(self.resim)
        if self.oran.currentData() == "orijinal":
            self._oran_degisti()

    def _kirpma_degisti(self, d: QRectF) -> None:
        self.secim_etiketi.setText(f"{round(d.width())} × {round(d.height())} px  "
                                   f"(x {round(d.x())}, y {round(d.y())})")
        self._cikti_ata(round(d.width()), round(d.height()))

    def _cikti_ata(self, genislik: int, yukseklik: int) -> None:
        self._guncelleniyor = True
        self.cikti_gen.setValue(max(1, genislik))
        self.cikti_yuk.setValue(max(1, yukseklik))
        self._guncelleniyor = False

    def _boyut_degisti(self, hangisi: str, deger: int) -> None:
        if self._guncelleniyor or not self.orani_koru.isChecked():
            return
        c = self.gorunum.kirpma
        if c.width() <= 0 or c.height() <= 0:
            return
        if hangisi == "gen":
            self._cikti_ata(deger, round(deger * c.height() / c.width()))
        else:
            self._cikti_ata(round(deger * c.width() / c.height()), deger)

    def _yuzde_ata(self, oran: int) -> None:
        c = self.gorunum.kirpma
        self._cikti_ata(round(c.width() * oran / 100), round(c.height() * oran / 100))

    # ------------------------------------------------------------ kaydet
    def _kaydet(self) -> None:
        c = self.gorunum.kirpma
        if c.width() < 1 or c.height() < 1:
            QMessageBox.warning(self, _t("Kırp"), _t("Kırpma alanı çok küçük."))
            return
        G, Y = self.resim.size
        goreli = (c.x() / G, c.y() / Y, c.right() / G, c.bottom() / Y)
        olcek = (self.cikti_gen.value() / c.width(), self.cikti_yuk.value() / c.height())
        kutu = (round(c.x()), round(c.y()), round(c.right()), round(c.bottom()))
        cikti_boyutu = (self.cikti_gen.value(), self.cikti_yuk.value())
        bicim = self.bicim.currentData()
        donus = self.donus
        oran = self.gorunum.oran  # oran seçiliyse diğer resimler de bu oranda ve aynı boyutta çıkar
        goreli_gen, goreli_mx, goreli_my = c.width() / G, c.center().x() / G, c.center().y() / Y
        ilk = self.kaynak
        digerleri = self.dosyalar[1:] if self.hepsine.isChecked() else []

        def calis(gorev) -> GorevSonucu:
            from ..araclar import cikti_yolu
            from ..eylemler.resim import ayni_uzanti, resmi_kaydet

            ciktilar: list[Path] = []
            sira = [ilk, *digerleri]
            for i, dosya in enumerate(sira):
                gorev.denetle()
                gorev.durum_ata(f"{i + 1}/{len(sira)}: {dosya.name}")
                resim = resim_yukle(dosya)
                if donus:
                    resim = resim.rotate(-donus, expand=True)
                if dosya == ilk:
                    bolge, boyut = kutu, cikti_boyutu
                elif oran:  # aynı oran: göreli genişlik ve merkez, sabit çıktı boyutu
                    g, y = resim.size
                    kg = goreli_gen * g
                    ky = kg / oran
                    if ky > y:
                        ky, kg = y, y * oran
                    if kg > g:
                        kg, ky = g, g / oran
                    sol = min(max(goreli_mx * g - kg / 2, 0), g - kg)
                    ust = min(max(goreli_my * y - ky / 2, 0), y - ky)
                    bolge = (round(sol), round(ust), round(sol + kg), round(ust + ky))
                    boyut = cikti_boyutu
                else:  # serbest: aynı oransal kırpma + ölçek
                    g, y = resim.size
                    bolge = (round(goreli[0] * g), round(goreli[1] * y), round(goreli[2] * g), round(goreli[3] * y))
                    boyut = (max(1, round((bolge[2] - bolge[0]) * olcek[0])),
                             max(1, round((bolge[3] - bolge[1]) * olcek[1])))
                resim = resim.crop(bolge)
                if resim.size != boyut:
                    resim = resim.resize(boyut, Image.Resampling.LANCZOS)
                cikti = cikti_yolu(dosya, bicim or ayni_uzanti(dosya), "duzenlenmis")
                resmi_kaydet(resim, cikti)
                ciktilar.append(cikti)
                gorev.ilerleme_ata((i + 1) / len(sira))
            mesaj = _t("{sayi} resim kaydedildi", sayi=len(ciktilar))
            if len(ciktilar) == 1:
                mesaj += f" ({ciktilar[0].name})"
            return GorevSonucu(yollar=ciktilar, mesaj=mesaj)

        adet = 1 + len(digerleri)
        if adet > 1:
            baslik = _t("Kırp / boyutlandır ({sayi} resim)", sayi=adet)
        else:
            baslik = _t("Kırp / boyutlandır: {ad}", ad=ilk.name)
        self.gorev_baslat(baslik, calis)
        self.accept()
