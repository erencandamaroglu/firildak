"""İmleç etrafında açılan iki halkalı dairesel menü."""
from __future__ import annotations

import math

from PyQt6.QtCore import (QEasingCurve, QEvent, QPoint, QPointF, QRectF, QSize, Qt, QTimer, QVariantAnimation,
                          pyqtSignal)
from PyQt6.QtGui import (QBrush, QColor, QCursor, QFont, QFontMetrics, QGuiApplication, QKeyEvent,
                         QPainter, QPainterPath, QPen, QRadialGradient)
from PyQt6.QtWidgets import QWidget

from ..eylemler.menu import Eylem
from ..sistem import one_getir
from .tema import Tema, gecerli_tema

R0 = 40  # orta daire
R1_IC, R1_DIS = 46, 150  # ana halka
R2_IC, R2_DIS = 156, 236  # alt halka
ARALIK_DERECE = 1.6
ALT_DILIM_ACISI = 32.0

# İsabet bölgeleri
MERKEZ, HALKA1, HALKA2 = "merkez", "halka1", "halka2"


def _kutupsal(r: float, derece: float) -> QPointF:
    """Saat yönünde, tepe 0° olacak şekilde kutupsal → kartezyen (merkez 0,0)."""
    a = math.radians(derece)
    return QPointF(r * math.sin(a), -r * math.cos(a))


def _dilim(r_ic: float, r_dis: float, baslangic: float, aci: float) -> QPainterPath:
    qt_baslangic = 90.0 - baslangic
    dis = QRectF(-r_dis, -r_dis, 2 * r_dis, 2 * r_dis)
    ic = QRectF(-r_ic, -r_ic, 2 * r_ic, 2 * r_ic)
    yol = QPainterPath()
    yol.arcMoveTo(dis, qt_baslangic)
    yol.arcTo(dis, qt_baslangic, -aci)
    yol.arcTo(ic, qt_baslangic - aci, aci)
    yol.closeSubpath()
    return yol


def _aci_icinde(a: float, baslangic: float, aci: float) -> bool:
    return (a - baslangic) % 360.0 <= aci


class DaireMenu(QWidget):
    secildi = pyqtSignal(object)  # Eylem
    kapandi = pyqtSignal()

    def __init__(self) -> None:
        super().__init__(None)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.NoDropShadowWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        self.ogeler: list[Eylem] = []
        self.baslik = ""
        self.merkez = QPointF()
        self.uzerinde: tuple[str, int] | None = None
        self.acik_dilim: int | None = None
        self.tema: Tema = gecerli_tema()
        self._acilis = 1.0
        self._alt_acilis = 1.0

        self._animasyon = QVariantAnimation(self, duration=150, startValue=0.0, endValue=1.0)
        self._animasyon.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._animasyon.valueChanged.connect(self._animasyon_adimi)
        self._alt_animasyon = QVariantAnimation(self, duration=120, startValue=0.0, endValue=1.0)
        self._alt_animasyon.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._alt_animasyon.valueChanged.connect(self._alt_animasyon_adimi)

        self.etiket_yazi_tipi = QFont("Segoe UI", 9)
        self.kalin_etiket_yazi_tipi = QFont("Segoe UI", 9, QFont.Weight.DemiBold)
        self.simge_yazi_tipi = QFont("Segoe UI Emoji", 16)
        self.baslik_yazi_tipi = QFont("Segoe UI", 8, QFont.Weight.DemiBold)
        self.ipucu_yazi_tipi = QFont("Segoe UI", 8)
        QTimer.singleShot(300, self._isit)

    def _isit(self) -> None:
        """İlk açılış gecikmesin diye yazı tiplerini/emojileri önceden yükle."""
        from PyQt6.QtGui import QPixmap

        self.ogeler = [Eylem("Isınma", simge) for simge in ("🔄", "📐", "🎵", "⬇️", "📁", "🖼️")]
        self.merkez = QPointF(R2_DIS, R2_DIS)
        self.resize(2 * R2_DIS, 2 * R2_DIS)
        resim = QPixmap(self.size())
        resim.fill(Qt.GlobalColor.transparent)
        self.render(resim)
        self.ogeler = []

    # ------------------------------------------------------------ açma/kapama
    def ac(self, ogeler: list[Eylem], baslik: str, ekran_konumu: QPoint) -> None:
        self.ogeler = ogeler
        self.baslik = baslik
        self.uzerinde = None
        self.acik_dilim = None
        self.tema = gecerli_tema()
        ekran = QGuiApplication.screenAt(ekran_konumu) or QGuiApplication.primaryScreen()
        alan = ekran.geometry()
        # tam ekran algılanmasın diye 1 px kısa tut (görev çubuğu saklanmasın)
        self.setGeometry(alan.x(), alan.y(), alan.width(), alan.height() - 1)
        yerel = QPointF(ekran_konumu - alan.topLeft())
        kenar_payi = (R2_DIS if any(e.alt for e in ogeler) else R1_DIS) + 12
        mx = min(max(yerel.x(), kenar_payi), alan.width() - kenar_payi)
        my = min(max(yerel.y(), kenar_payi), alan.height() - kenar_payi)
        self.merkez = QPointF(mx, my)
        self._acilis = 0.0
        self._alt_acilis = 1.0
        self.show()
        self.raise_()
        self.activateWindow()
        one_getir(int(self.winId()))
        self.setFocus()
        self._animasyon.stop()
        self._animasyon.start()
        # açıldığı anda imleç bir dilim üzerindeyse vurgula
        self._uzerindeyi_guncelle(QPointF(self.mapFromGlobal(QCursor.pos())))

    def kapat(self) -> None:
        if self.isVisible():
            self.hide()
            self.kapandi.emit()

    @staticmethod
    def _ctrl_basili() -> bool:
        return bool(QGuiApplication.queryKeyboardModifiers() & Qt.KeyboardModifier.ControlModifier)

    def _sec(self, eylem: Eylem) -> None:
        if eylem.ctrl_ile is not None and self._ctrl_basili():
            eylem = eylem.ctrl_ile  # Ctrl+tıklama: alternatif işlem (örn. taşı yerine kopyala)
        self.hide()
        QTimer.singleShot(0, lambda: self.secildi.emit(eylem))

    def _animasyon_adimi(self, deger) -> None:
        self._acilis = float(deger)
        self.update()

    def _alt_animasyon_adimi(self, deger) -> None:
        self._alt_acilis = float(deger)
        self.update()

    # ------------------------------------------------------------ geometri
    @property
    def dilim_acisi(self) -> float:
        return 360.0 / max(1, len(self.ogeler))

    def _alt_yerlesim(self) -> tuple[float, float, list[Eylem]]:
        """(başlangıç açısı, dilim genişliği, alt öğeler)"""
        if self.acik_dilim is None:
            return 0.0, 0.0, []
        alt = self.ogeler[self.acik_dilim].alt
        adet = len(alt)
        genislik = min(ALT_DILIM_ACISI, 360.0 / adet)
        toplam = genislik * adet
        orta = self.acik_dilim * self.dilim_acisi
        return orta - toplam / 2.0, genislik, alt

    def _isabet(self, konum: QPointF) -> tuple[str, int] | None:
        fark = konum - self.merkez
        r = math.hypot(fark.x(), fark.y())
        a = math.degrees(math.atan2(fark.x(), -fark.y())) % 360.0
        if r < R1_IC:
            return (MERKEZ, 0)
        sira1 = int(((a + self.dilim_acisi / 2.0) % 360.0) // self.dilim_acisi) if self.ogeler else -1
        if r <= R1_DIS:
            return (HALKA1, sira1)
        if self.acik_dilim is not None:
            baslangic, genislik, alt = self._alt_yerlesim()
            if r <= R2_DIS + 40 and _aci_icinde(a, baslangic, genislik * len(alt)):
                j = int(((a - baslangic) % 360.0) // genislik)
                return (HALKA2, min(j, len(alt) - 1))
            return None
        if r <= R1_DIS + 90:
            return (HALKA1, sira1)
        return None

    def _uzerindeyi_guncelle(self, konum: QPointF) -> None:
        isabet = self._isabet(konum)
        if isabet and isabet[0] == HALKA1 and 0 <= isabet[1] < len(self.ogeler):
            fark = konum - self.merkez
            halkada = math.hypot(fark.x(), fark.y()) <= R1_DIS
            oge = self.ogeler[isabet[1]]
            if halkada and oge.alt and self.acik_dilim != isabet[1]:
                self._alt_ac(isabet[1])
            elif halkada and not oge.alt and self.acik_dilim is not None:
                self.acik_dilim = None
        if isabet != self.uzerinde:
            self.uzerinde = isabet
            self.update()

    def _alt_ac(self, sira: int | None) -> None:
        self.acik_dilim = sira
        self._alt_animasyon.stop()
        self._alt_acilis = 0.0
        self._alt_animasyon.start()

    # ------------------------------------------------------------ olaylar
    def mouseMoveEvent(self, olay) -> None:
        self._uzerindeyi_guncelle(olay.position())

    def mousePressEvent(self, olay) -> None:
        if olay.button() == Qt.MouseButton.RightButton:
            if self.acik_dilim is not None:
                self.acik_dilim = None
                self.update()
            else:
                self.kapat()

    def mouseReleaseEvent(self, olay) -> None:
        if olay.button() != Qt.MouseButton.LeftButton:
            return
        isabet = self._isabet(olay.position())
        if isabet is None or isabet[0] == MERKEZ:
            self.kapat()
            return
        bolge, sira = isabet
        if bolge == HALKA1 and 0 <= sira < len(self.ogeler):
            oge = self.ogeler[sira]
            if oge.alt:
                if self.acik_dilim != sira:
                    self._alt_ac(sira)
                self.update()
            else:
                self._sec(oge)
        elif bolge == HALKA2:
            _b, _g, alt = self._alt_yerlesim()
            if 0 <= sira < len(alt):
                self._sec(alt[sira])

    def keyReleaseEvent(self, olay: QKeyEvent) -> None:
        if int(olay.key()) == Qt.Key.Key_Control.value:
            self.update()  # ortadaki açıklamayı güncelle

    def keyPressEvent(self, olay: QKeyEvent) -> None:
        K = Qt.Key
        tus = int(olay.key())
        if tus == K.Key_Control.value:
            self.update()
        elif tus == K.Key_Escape.value:
            self.kapat()
        elif tus in (K.Key_Backspace.value, K.Key_Left.value):
            if self.acik_dilim is not None:
                self.acik_dilim = None
                self.update()
            else:
                self.kapat()
        elif K.Key_1.value <= tus <= K.Key_9.value:
            n = tus - K.Key_1.value
            if self.acik_dilim is not None:
                _b, _g, alt = self._alt_yerlesim()
                if n < len(alt):
                    self._sec(alt[n])
            elif n < len(self.ogeler):
                oge = self.ogeler[n]
                if oge.alt:
                    self._alt_ac(n)
                    self.update()
                else:
                    self._sec(oge)
        elif tus in (K.Key_Return.value, K.Key_Enter.value, K.Key_Space.value) and self.uzerinde:
            bolge, sira = self.uzerinde
            if bolge == HALKA1 and not self.ogeler[sira].alt:
                self._sec(self.ogeler[sira])
            elif bolge == HALKA2:
                _b, _g, alt = self._alt_yerlesim()
                self._sec(alt[sira])

    def event(self, olay) -> bool:
        if olay.type() == QEvent.Type.WindowDeactivate and self.isVisible():
            QTimer.singleShot(0, self.kapat)
        return super().event(olay)

    # ------------------------------------------------------------ çizim
    def paintEvent(self, _olay) -> None:
        t = self.tema
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        # tıklamaları yakalamak için neredeyse görünmez arka plan
        p.fillRect(self.rect(), QColor(0, 0, 0, 1))

        p.translate(self.merkez)
        olcek = 0.82 + 0.18 * self._acilis
        p.scale(olcek, olcek)
        p.setOpacity(self._acilis)

        # gölge
        golge_r = R1_DIS + 26
        gecis = QRadialGradient(QPointF(0, 6), golge_r)
        saydam = QColor(0, 0, 0, 0)
        gecis.setColorAt(0.0, saydam)
        gecis.setColorAt((R1_DIS - 8) / golge_r, saydam)
        gecis.setColorAt((R1_DIS - 2) / golge_r, t.golge)
        gecis.setColorAt(1.0, saydam)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(gecis))
        p.drawEllipse(QPointF(0, 6), R1_DIS + 26, R1_DIS + 26)

        self._ana_halkayi_ciz(p, t)
        if self.acik_dilim is not None:
            p.save()
            p.setOpacity(self._acilis * self._alt_acilis)
            k = 0.9 + 0.1 * self._alt_acilis
            p.scale(k, k)
            self._alt_halkayi_ciz(p, t)
            p.restore()
        self._merkezi_ciz(p, t)
        p.end()

    def _ana_halkayi_ciz(self, p: QPainter, t: Tema) -> None:
        adet = len(self.ogeler)
        aci = self.dilim_acisi
        for i, oge in enumerate(self.ogeler):
            baslangic = i * aci - aci / 2.0 + ARALIK_DERECE / 2.0
            tarama = aci - ARALIK_DERECE if adet > 1 else 359.9
            yol = _dilim(R1_IC, R1_DIS, baslangic, tarama)
            uzerinde = self.uzerinde == (HALKA1, i)
            acik = self.acik_dilim == i
            if uzerinde:
                dolgu = t.vurgu
            elif acik:
                dolgu = QColor(t.vurgu)
                dolgu.setAlpha(120)
            else:
                dolgu = t.zemin
            p.setPen(QPen(t.kenar, 1))
            p.setBrush(dolgu)
            p.drawPath(yol)
            on_renk = t.vurgu_yazi if uzerinde else t.yazi
            orta = (R1_IC + R1_DIS) / 2.0 + 4
            nokta = _kutupsal(orta, i * aci)
            self._oge_ciz(p, oge, nokta, on_renk, genislik=self._etiket_genisligi(orta, aci))
            if oge.alt:  # alt menü göstergesi
                uc = _kutupsal(R1_DIS - 7, i * aci)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(on_renk if uzerinde else t.soluk_yazi)
                p.drawEllipse(uc, 2.2, 2.2)

    def _alt_halkayi_ciz(self, p: QPainter, t: Tema) -> None:
        baslangic, genislik, alt = self._alt_yerlesim()
        for j, oge in enumerate(alt):
            a0 = baslangic + j * genislik + ARALIK_DERECE / 2.0
            yol = _dilim(R2_IC, R2_DIS, a0, genislik - ARALIK_DERECE)
            uzerinde = self.uzerinde == (HALKA2, j)
            p.setPen(QPen(t.kenar, 1))
            p.setBrush(t.vurgu if uzerinde else t.zemin2)
            p.drawPath(yol)
            on_renk = t.vurgu_yazi if uzerinde else t.yazi
            orta = (R2_IC + R2_DIS) / 2.0
            nokta = _kutupsal(orta, baslangic + (j + 0.5) * genislik)
            self._oge_ciz(p, oge, nokta, on_renk, genislik=self._etiket_genisligi(orta, genislik), kucuk=True)

    def _merkezi_ciz(self, p: QPainter, t: Tema) -> None:
        uzerinde = self.uzerinde == (MERKEZ, 0)
        p.setPen(QPen(t.kenar, 1))
        p.setBrush(t.zemin2 if not uzerinde else t.zemin)
        p.drawEllipse(QPointF(0, 0), R0, R0)
        if uzerinde:
            p.setPen(t.soluk_yazi)
            p.setFont(QFont("Segoe UI", 15))
            p.drawText(QRectF(-R0, -R0, 2 * R0, 2 * R0), Qt.AlignmentFlag.AlignCenter, "✕")
            return
        ipucu = ""
        if self.uzerinde:
            bolge, sira = self.uzerinde
            eylem: Eylem | None = None
            if bolge == HALKA1 and 0 <= sira < len(self.ogeler):
                eylem = self.ogeler[sira]
            elif bolge == HALKA2:
                _b, _g, alt = self._alt_yerlesim()
                eylem = alt[sira] if 0 <= sira < len(alt) else None
            if eylem is not None:
                ipucu = eylem.ipucu
                if eylem.ctrl_ile is not None and self._ctrl_basili():
                    ipucu = (eylem.ctrl_ile.ipucu or eylem.ipucu).split("\n")[0] + "\n(Ctrl)"
        p.setPen(t.yazi)
        p.setFont(self.baslik_yazi_tipi)
        dortgen = QRectF(-R0 + 6, -R0 + 6, 2 * R0 - 12, 2 * R0 - 12)
        metin = self.baslik
        if ipucu:
            p.setPen(t.soluk_yazi)
            p.setFont(self.ipucu_yazi_tipi)
            metin = ipucu
        p.drawText(dortgen, Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, metin)

    @staticmethod
    def _etiket_genisligi(r: float, aci_derece: float) -> float:
        return max(40.0, min(96.0, 2 * math.pi * r * aci_derece / 360.0 - 8))

    def _oge_ciz(self, p: QPainter, oge: Eylem, nokta: QPointF, on_renk: QColor, genislik: float,
                 kucuk: bool = False) -> None:
        yazi_tipi = self.kalin_etiket_yazi_tipi if kucuk else self.etiket_yazi_tipi
        olcu = QFontMetrics(yazi_tipi)
        satirlar = [olcu.elidedText(s, Qt.TextElideMode.ElideRight, int(genislik)) for s in oge.etiket.split("\n")]
        satir_yuksekligi = olcu.height()
        simge_yuksekligi = 24 if (oge.simge or oge.resim is not None) else 0
        toplam = simge_yuksekligi + satir_yuksekligi * len(satirlar)
        y = nokta.y() - toplam / 2.0
        if oge.resim is not None:  # program simgesi (QIcon)
            boyut = 26
            oran = self.devicePixelRatioF() or 1.0
            resim = oge.resim.pixmap(QSize(boyut, boyut), oran)
            p.drawPixmap(QRectF(nokta.x() - boyut / 2.0, y - 1, boyut, boyut), resim,
                         QRectF(0, 0, resim.width(), resim.height()))
            y += simge_yuksekligi
        elif oge.simge:
            p.setFont(self.simge_yazi_tipi)
            p.setPen(on_renk)
            p.drawText(QRectF(nokta.x() - 20, y - 2, 40, simge_yuksekligi + 4), Qt.AlignmentFlag.AlignCenter,
                       oge.simge)
            y += simge_yuksekligi
        p.setFont(yazi_tipi)
        p.setPen(on_renk)
        for satir in satirlar:
            p.drawText(QRectF(nokta.x() - genislik / 2.0, y, genislik, satir_yuksekligi),
                       Qt.AlignmentFlag.AlignCenter, satir)
            y += satir_yuksekligi
