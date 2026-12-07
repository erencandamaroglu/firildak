"""Açık/koyu tema renkleri ve uygulama simgesi."""
from __future__ import annotations

from dataclasses import dataclass

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QBrush, QColor, QIcon, QPainter, QPen, QPixmap

from ..ayarlar import ayarlar
from ..sistem import sistem_koyu_mu, vurgu_rengi


@dataclass
class Tema:
    koyu: bool
    zemin: QColor
    zemin2: QColor
    yazi: QColor
    soluk_yazi: QColor
    kenar: QColor
    vurgu: QColor
    vurgu_yazi: QColor
    golge: QColor


def gecerli_tema() -> Tema:
    kip = ayarlar.al("theme", "auto")
    koyu = sistem_koyu_mu() if kip == "auto" else kip == "dark"
    vurgu = QColor(*vurgu_rengi())
    # çok açık/koyu vurgu renklerinde okunabilirliği koru
    if koyu and vurgu.lightness() < 70:
        vurgu = vurgu.lighter(160)
    if not koyu and vurgu.lightness() > 200:
        vurgu = vurgu.darker(150)
    vurgu_yazi = QColor(255, 255, 255) if vurgu.lightness() < 160 else QColor(20, 20, 20)
    if koyu:
        return Tema(True, QColor(32, 32, 36, 242), QColor(44, 44, 50, 242), QColor(240, 240, 244),
                    QColor(165, 165, 175), QColor(255, 255, 255, 28), vurgu, vurgu_yazi,
                    QColor(0, 0, 0, 110))
    return Tema(False, QColor(251, 251, 253, 245), QColor(238, 238, 243, 245), QColor(24, 24, 28),
                QColor(95, 95, 105), QColor(0, 0, 0, 30), vurgu, vurgu_yazi, QColor(0, 0, 0, 60))


def uygulama_simgesi() -> QIcon:
    simge = QIcon()
    for boyut in (16, 20, 24, 32, 48, 64, 128, 256):
        simge.addPixmap(simge_resmi(boyut))
    return simge


def simge_resmi(boyut: int) -> QPixmap:
    """Dört dilimli daire menü şeklinde uygulama simgesi."""
    resim = QPixmap(boyut, boyut)
    resim.fill(Qt.GlobalColor.transparent)
    p = QPainter(resim)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    bosluk = boyut * 0.04
    dortgen = QRectF(bosluk, bosluk, boyut - 2 * bosluk, boyut - 2 * bosluk)
    renkler = [QColor(0, 120, 215), QColor(16, 185, 129), QColor(245, 158, 11), QColor(239, 68, 68)]
    p.setPen(QPen(QColor(255, 255, 255, 0)))
    for i, renk in enumerate(renkler):
        p.setBrush(QBrush(renk))
        p.drawPie(dortgen, int((45 + i * 90) * 16), int(86 * 16))
    delik = boyut * 0.36
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
    p.setBrush(QBrush(Qt.GlobalColor.black))
    p.drawEllipse(QRectF((boyut - delik) / 2, (boyut - delik) / 2, delik, delik))
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
    nokta = boyut * 0.2
    p.setBrush(QBrush(QColor(255, 255, 255)))
    p.setPen(QPen(QColor(40, 40, 40, 160), max(1.0, boyut / 48)))
    p.drawEllipse(QRectF((boyut - nokta) / 2, (boyut - nokta) / 2, nokta, nokta))
    p.end()
    return resim
