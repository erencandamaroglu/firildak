"""Sağ altta çıkan görev listesi."""
from __future__ import annotations

from PyQt6.QtCore import QEvent, Qt, QTimer
from PyQt6.QtGui import QColor, QGuiApplication, QPainter, QPainterPath
from PyQt6.QtWidgets import (QHBoxLayout, QLabel, QMessageBox, QProgressBar, QPushButton, QScrollArea,
                             QVBoxLayout, QWidget)

from ..araclar import gezginde_goster, yolu_ac
from ..ceviri import _t
from ..isler import BASARISIZ, BITTI, CALISIYOR, IPTAL, SIRADA, Gorev, GorevYoneticisi
from .tema import gecerli_tema

EN_COK_SATIR = 8


class GorevSatiri(QWidget):
    def __init__(self, gorev: Gorev, ust=None) -> None:
        super().__init__(ust)
        self.gorev = gorev
        duzen = QVBoxLayout(self)
        duzen.setContentsMargins(10, 8, 10, 8)
        duzen.setSpacing(4)

        ust_satir = QHBoxLayout()
        self.baslik = QLabel(gorev.baslik)
        self.baslik.setObjectName("satirBasligi")
        self.baslik.setMinimumWidth(10)
        ust_satir.addWidget(self.baslik, 1)
        self.ac_dugmesi = QPushButton(_t("Aç"))
        self.goster_dugmesi = QPushButton(_t("Göster"))
        self.iptal_dugmesi = QPushButton(_t("İptal"))
        self.hata_dugmesi = QPushButton(_t("Ayrıntı"))
        for dugme in (self.ac_dugmesi, self.goster_dugmesi, self.iptal_dugmesi, self.hata_dugmesi):
            dugme.setCursor(Qt.CursorShape.PointingHandCursor)
            dugme.setObjectName("satirDugmesi")
            ust_satir.addWidget(dugme)
        duzen.addLayout(ust_satir)

        self.cubuk = QProgressBar()
        self.cubuk.setTextVisible(False)
        self.cubuk.setFixedHeight(5)
        self.cubuk.setRange(0, 1000)
        duzen.addWidget(self.cubuk)

        self.durum = QLabel(gorev.durum_metni)
        self.durum.setObjectName("satirDurumu")
        duzen.addWidget(self.durum)

        self.iptal_dugmesi.clicked.connect(gorev.iptal_et)
        self.goster_dugmesi.clicked.connect(self._goster)
        self.ac_dugmesi.clicked.connect(self._ac)
        self.hata_dugmesi.clicked.connect(self._hata)
        gorev.ilerleme_degisti.connect(self._ilerleme)
        gorev.durum_degisti.connect(self._durum_ata)
        gorev.bitti.connect(lambda _s: self.yenile())
        gorev.basarisiz.connect(lambda _h: self.yenile())
        gorev.iptal_edildi.connect(self.yenile)
        self.yenile()

    def _kisalt(self, etiket: QLabel, metin: str) -> None:
        olcu = etiket.fontMetrics()
        etiket.setText(olcu.elidedText(metin, Qt.TextElideMode.ElideMiddle, 300))
        etiket.setToolTip(metin)

    def _ilerleme(self, deger: float) -> None:
        self.cubuk.setRange(0, 1000)
        self.cubuk.setValue(int(deger * 1000))

    def _durum_ata(self, metin: str) -> None:
        if self.gorev.durum == CALISIYOR:
            self._kisalt(self.durum, metin)

    def yenile(self) -> None:
        g = self.gorev
        self._kisalt(self.baslik, g.baslik)
        suruyor = g.durum in (SIRADA, CALISIYOR)
        ciktisi_var = bool(g.sonuc and g.sonuc.yollar)
        self.iptal_dugmesi.setVisible(suruyor)
        self.goster_dugmesi.setVisible(g.durum == BITTI and ciktisi_var)
        self.ac_dugmesi.setVisible(g.durum == BITTI and ciktisi_var and len(g.sonuc.yollar) == 1)
        self.hata_dugmesi.setVisible(g.durum == BASARISIZ)
        if suruyor:
            if g.ilerleme < 0:
                self.cubuk.setRange(0, 0)  # belirsiz
            self._kisalt(self.durum, g.durum_metni)
        else:
            self.cubuk.setRange(0, 1000)
            self.cubuk.setValue(1000 if g.durum == BITTI else 0)
        if g.durum == BITTI:
            sonuc = g.sonuc
            if sonuc and sonuc.yollar:
                adlar = ", ".join(y.name for y in sonuc.yollar[:3])
                if len(sonuc.yollar) > 3:
                    adlar += f" +{len(sonuc.yollar) - 3}"
                self._kisalt(self.durum, "✓ " + adlar)
            else:
                metin = (sonuc.mesaj if sonuc and sonuc.mesaj else _t("Tamamlandı"))
                self._kisalt(self.durum, "✓ " + metin.split("\n")[0])
        elif g.durum == BASARISIZ:
            self._kisalt(self.durum, "✕ " + g.hata.split("\n")[0])
        elif g.durum == IPTAL:
            self._kisalt(self.durum, _t("İptal edildi"))
        self.setProperty("durum", g.durum)
        self.style().unpolish(self)
        self.style().polish(self)
        self.durum.style().unpolish(self.durum)
        self.durum.style().polish(self.durum)

    def _goster(self) -> None:
        if self.gorev.sonuc and self.gorev.sonuc.yollar:
            gezginde_goster(self.gorev.sonuc.yollar[0])

    def _ac(self) -> None:
        if self.gorev.sonuc and self.gorev.sonuc.yollar:
            yolu_ac(self.gorev.sonuc.yollar[0])

    def _hata(self) -> None:
        QMessageBox.warning(self, self.gorev.baslik, self.gorev.hata)


class GorevPaneli(QWidget):
    def __init__(self, yonetici: GorevYoneticisi) -> None:
        super().__init__(None)
        self.yonetici = yonetici
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool
                            | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setFixedWidth(380)

        dis = QVBoxLayout(self)
        dis.setContentsMargins(12, 10, 12, 12)
        dis.setSpacing(6)
        ust = QHBoxLayout()
        baslik = QLabel(_t("Fırıldak · İşler"))
        baslik.setObjectName("panelBasligi")
        ust.addWidget(baslik, 1)
        temizle = QPushButton(_t("Temizle"))
        temizle.setObjectName("satirDugmesi")
        temizle.clicked.connect(self.bitenleri_temizle)
        kapat = QPushButton("✕")
        kapat.setObjectName("satirDugmesi")
        kapat.clicked.connect(self.hide)
        ust.addWidget(temizle)
        ust.addWidget(kapat)
        dis.addLayout(ust)

        self.liste_tasiyici = QWidget()
        self.liste_duzeni = QVBoxLayout(self.liste_tasiyici)
        self.liste_duzeni.setContentsMargins(0, 0, 0, 0)
        self.liste_duzeni.setSpacing(6)
        self.liste_duzeni.addStretch(1)
        self.kaydirma = QScrollArea()
        self.kaydirma.setWidgetResizable(True)
        self.kaydirma.setFrameShape(QScrollArea.Shape.NoFrame)
        self.kaydirma.setWidget(self.liste_tasiyici)
        self.kaydirma.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        dis.addWidget(self.kaydirma)

        self.bos = QLabel(_t("Henüz bir iş yok. Bir dosya seçip Alt'a basın."))
        self.bos.setObjectName("satirDurumu")
        self.bos.setWordWrap(True)
        dis.addWidget(self.bos)

        self.satirlar: list[GorevSatiri] = []
        self._gizleme_zamanlayicisi = QTimer(self, singleShot=True, interval=6000)
        self._gizleme_zamanlayicisi.timeout.connect(self._kendiliginden_gizle)

        yonetici.gorev_eklendi.connect(self.gorev_ekle)
        yonetici.gorev_bitti.connect(lambda _g: self._gizlemeyi_planla())
        self.temayi_uygula()

    def temayi_uygula(self) -> None:
        t = gecerli_tema()
        self._zemin = t.zemin
        self._kenar = t.kenar
        yazi = t.yazi.name()
        soluk = t.soluk_yazi.name()
        vurgu = t.vurgu.name()
        satir = t.zemin2.name(QColor.NameFormat.HexArgb)
        iz = "rgba(255,255,255,30)" if t.koyu else "rgba(0,0,0,25)"
        self.setStyleSheet(f"""
            QLabel#panelBasligi {{ color:{yazi}; font: 600 10pt 'Segoe UI'; }}
            QLabel#satirBasligi {{ color:{yazi}; font: 600 9pt 'Segoe UI'; }}
            QLabel#satirDurumu {{ color:{soluk}; font: 8pt 'Segoe UI'; }}
            GorevSatiri[durum="{BASARISIZ}"] QLabel#satirDurumu {{ color:#e5484d; }}
            GorevSatiri {{ background:{satir}; border-radius:8px; }}
            QPushButton#satirDugmesi {{ color:{vurgu}; background:transparent; border:none;
                                        font: 600 8pt 'Segoe UI'; padding:2px 6px; }}
            QPushButton#satirDugmesi:hover {{ text-decoration: underline; }}
            QProgressBar {{ background:{iz}; border:none; border-radius:2px; }}
            QProgressBar::chunk {{ background:{vurgu}; border-radius:2px; }}
            QScrollArea, QScrollArea > QWidget > QWidget {{ background: transparent; }}
        """)
        for satir_ogesi in self.satirlar:
            satir_ogesi.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

    def paintEvent(self, _olay) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        yol = QPainterPath()
        yol.addRoundedRect(self.rect().adjusted(1, 1, -1, -1).toRectF(), 12, 12)
        p.fillPath(yol, self._zemin)
        p.setPen(self._kenar)
        p.drawPath(yol)

    def gorev_ekle(self, gorev: Gorev) -> None:
        satir = GorevSatiri(gorev)
        satir.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.liste_duzeni.insertWidget(0, satir)
        self.satirlar.insert(0, satir)
        while len(self.satirlar) > EN_COK_SATIR * 3:
            eski = self.satirlar.pop()
            eski.setParent(None)
            eski.deleteLater()
        self.goster()

    def bitenleri_temizle(self) -> None:
        for satir in list(self.satirlar):
            if satir.gorev.durum not in (SIRADA, CALISIYOR):
                self.satirlar.remove(satir)
                satir.setParent(None)
                satir.deleteLater()
        self._yeniden_yerlestir()
        if not self.satirlar:
            self.hide()

    def _yeniden_yerlestir(self) -> None:
        self.bos.setVisible(not self.satirlar)
        self.kaydirma.setVisible(bool(self.satirlar))
        gorunen = min(len(self.satirlar), EN_COK_SATIR) or 1
        satir_yuksekligi = self.satirlar[0].sizeHint().height() if self.satirlar else 60
        self.kaydirma.setFixedHeight(gorunen * (satir_yuksekligi + 6))
        self.adjustSize()
        ekran = QGuiApplication.primaryScreen().availableGeometry()
        self.move(ekran.right() - self.width() - 12, ekran.bottom() - self.height() - 12)

    def goster(self) -> None:
        self._gizleme_zamanlayicisi.stop()
        self.temayi_uygula()
        self._yeniden_yerlestir()
        self.show()
        self.raise_()
        self._gizlemeyi_planla()

    def _gizlemeyi_planla(self) -> None:
        if not self.yonetici.etkinler():
            self._gizleme_zamanlayicisi.start()

    def _kendiliginden_gizle(self) -> None:
        if self.underMouse() or self.yonetici.etkinler():
            self._gizleme_zamanlayicisi.start()
            return
        self.hide()

    def event(self, olay) -> bool:
        if olay.type() == QEvent.Type.Leave:
            self._gizlemeyi_planla()
        return super().event(olay)
