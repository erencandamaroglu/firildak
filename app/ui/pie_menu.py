"""İmleç etrafında açılan iki halkalı dairesel menü."""
from __future__ import annotations

import math

from PyQt6.QtCore import QEasingCurve, QEvent, QPoint, QPointF, QRectF, Qt, QTimer, QVariantAnimation, pyqtSignal
from PyQt6.QtGui import (QBrush, QColor, QCursor, QFont, QFontMetrics, QGuiApplication, QKeyEvent,
                         QPainter, QPainterPath, QPen, QRadialGradient)
from PyQt6.QtWidgets import QWidget

from ..actions.registry import Action
from ..winutil import force_foreground
from .theme import Theme, current_theme

R0 = 40  # orta daire
R1_IN, R1_OUT = 46, 150  # ana halka
R2_IN, R2_OUT = 156, 236  # alt halka
GAP_DEG = 1.6
CHILD_SPAN = 32.0


def _polar(r: float, deg: float) -> QPointF:
    """Saat yönünde, tepe 0° olacak şekilde kutupsal → kartezyen (merkez 0,0)."""
    a = math.radians(deg)
    return QPointF(r * math.sin(a), -r * math.cos(a))


def _slice(r_in: float, r_out: float, start: float, span: float) -> QPainterPath:
    qs = 90.0 - start
    outer = QRectF(-r_out, -r_out, 2 * r_out, 2 * r_out)
    inner = QRectF(-r_in, -r_in, 2 * r_in, 2 * r_in)
    p = QPainterPath()
    p.arcMoveTo(outer, qs)
    p.arcTo(outer, qs, -span)
    p.arcTo(inner, qs - span, span)
    p.closeSubpath()
    return p


def _angle_in(a: float, start: float, span: float) -> bool:
    return (a - start) % 360.0 <= span


class PieMenu(QWidget):
    selected = pyqtSignal(object)  # Action
    dismissed = pyqtSignal()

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

        self.items: list[Action] = []
        self.title = ""
        self.center = QPointF()
        self.hover: tuple[str, int] | None = None
        self.expanded: int | None = None
        self.theme: Theme = current_theme()
        self._p = 1.0
        self._p2 = 1.0

        self._anim = QVariantAnimation(self, duration=150, startValue=0.0, endValue=1.0)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._on_anim)
        self._anim2 = QVariantAnimation(self, duration=120, startValue=0.0, endValue=1.0)
        self._anim2.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim2.valueChanged.connect(self._on_anim2)

        self.label_font = QFont("Segoe UI", 9)
        self.label_font_bold = QFont("Segoe UI", 9, QFont.Weight.DemiBold)
        self.icon_font = QFont("Segoe UI Emoji", 16)
        self.title_font = QFont("Segoe UI", 8, QFont.Weight.DemiBold)
        self.hint_font = QFont("Segoe UI", 8)
        QTimer.singleShot(300, self._prewarm)

    def _prewarm(self) -> None:
        """İlk açılış gecikmesin diye fontları/emojileri önceden yükle."""
        from PyQt6.QtGui import QPixmap

        self.items = [Action("Isınma", icon) for icon in ("🔄", "📐", "🎵", "⬇️", "📁", "🖼️")]
        self.center = QPointF(R2_OUT, R2_OUT)
        self.resize(2 * R2_OUT, 2 * R2_OUT)
        pm = QPixmap(self.size())
        pm.fill(Qt.GlobalColor.transparent)
        self.render(pm)
        self.items = []

    # ------------------------------------------------------------ açma/kapama
    def popup(self, items: list[Action], title: str, global_pos: QPoint) -> None:
        self.items = items
        self.title = title
        self.hover = None
        self.expanded = None
        self.theme = current_theme()
        screen = QGuiApplication.screenAt(global_pos) or QGuiApplication.primaryScreen()
        geo = screen.geometry()
        # tam ekran algılanmasın diye 1 px kısa tut (görev çubuğu saklanmasın)
        self.setGeometry(geo.x(), geo.y(), geo.width(), geo.height() - 1)
        local = QPointF(global_pos - geo.topLeft())
        margin = (R2_OUT if any(a.children for a in items) else R1_OUT) + 12
        cx = min(max(local.x(), margin), geo.width() - margin)
        cy = min(max(local.y(), margin), geo.height() - margin)
        self.center = QPointF(cx, cy)
        self._p = 0.0
        self._p2 = 1.0
        self.show()
        self.raise_()
        self.activateWindow()
        force_foreground(int(self.winId()))
        self.setFocus()
        self._anim.stop()
        self._anim.start()
        # açıldığı anda imleç bir dilim üzerindeyse vurgula
        self._update_hover(QPointF(self.mapFromGlobal(QCursor.pos())))

    def dismiss(self) -> None:
        if self.isVisible():
            self.hide()
            self.dismissed.emit()

    @staticmethod
    def _ctrl_down() -> bool:
        return bool(QGuiApplication.queryKeyboardModifiers() & Qt.KeyboardModifier.ControlModifier)

    def _choose(self, action: Action) -> None:
        if action.ctrl is not None and self._ctrl_down():
            action = action.ctrl  # Ctrl+tıklama: alternatif işlem (örn. taşı yerine kopyala)
        self.hide()
        QTimer.singleShot(0, lambda: self.selected.emit(action))

    def _on_anim(self, v) -> None:
        self._p = float(v)
        self.update()

    def _on_anim2(self, v) -> None:
        self._p2 = float(v)
        self.update()

    # ------------------------------------------------------------ geometri
    @property
    def span(self) -> float:
        return 360.0 / max(1, len(self.items))

    def _child_layout(self) -> tuple[float, float, list[Action]]:
        """(başlangıç açısı, dilim genişliği, çocuklar)"""
        if self.expanded is None:
            return 0.0, 0.0, []
        children = self.items[self.expanded].children
        n = len(children)
        cs = min(CHILD_SPAN, 360.0 / n)
        total = cs * n
        center = self.expanded * self.span
        return center - total / 2.0, cs, children

    def _hit(self, pos: QPointF) -> tuple[str, int] | None:
        d = pos - self.center
        r = math.hypot(d.x(), d.y())
        a = math.degrees(math.atan2(d.x(), -d.y())) % 360.0
        if r < R1_IN:
            return ("center", 0)
        idx1 = int(((a + self.span / 2.0) % 360.0) // self.span) if self.items else -1
        if r <= R1_OUT:
            return ("r1", idx1)
        if self.expanded is not None:
            start, cs, children = self._child_layout()
            if r <= R2_OUT + 40 and _angle_in(a, start, cs * len(children)):
                j = int(((a - start) % 360.0) // cs)
                return ("r2", min(j, len(children) - 1))
            return None
        if r <= R1_OUT + 90:
            return ("r1", idx1)
        return None

    def _update_hover(self, pos: QPointF) -> None:
        h = self._hit(pos)
        if h and h[0] == "r1" and 0 <= h[1] < len(self.items):
            d = pos - self.center
            in_band = math.hypot(d.x(), d.y()) <= R1_OUT
            item = self.items[h[1]]
            if in_band and item.children and self.expanded != h[1]:
                self._expand(h[1])
            elif in_band and not item.children and self.expanded is not None:
                self.expanded = None
        if h != self.hover:
            self.hover = h
            self.update()

    def _expand(self, idx: int | None) -> None:
        self.expanded = idx
        self._anim2.stop()
        self._p2 = 0.0
        self._anim2.start()

    # ------------------------------------------------------------ olaylar
    def mouseMoveEvent(self, e) -> None:
        self._update_hover(e.position())

    def mousePressEvent(self, e) -> None:
        if e.button() == Qt.MouseButton.RightButton:
            if self.expanded is not None:
                self.expanded = None
                self.update()
            else:
                self.dismiss()

    def mouseReleaseEvent(self, e) -> None:
        if e.button() != Qt.MouseButton.LeftButton:
            return
        h = self._hit(e.position())
        if h is None or h[0] == "center":
            self.dismiss()
            return
        kind, idx = h
        if kind == "r1" and 0 <= idx < len(self.items):
            item = self.items[idx]
            if item.children:
                if self.expanded != idx:
                    self._expand(idx)
                self.update()
            else:
                self._choose(item)
        elif kind == "r2":
            _s, _c, children = self._child_layout()
            if 0 <= idx < len(children):
                self._choose(children[idx])

    def keyReleaseEvent(self, e: QKeyEvent) -> None:
        if int(e.key()) == Qt.Key.Key_Control.value:
            self.update()  # ortadaki açıklamayı güncelle

    def keyPressEvent(self, e: QKeyEvent) -> None:
        K = Qt.Key
        key = int(e.key())
        if key == K.Key_Control.value:
            self.update()
        elif key == K.Key_Escape.value:
            self.dismiss()
        elif key in (K.Key_Backspace.value, K.Key_Left.value):
            if self.expanded is not None:
                self.expanded = None
                self.update()
            else:
                self.dismiss()
        elif K.Key_1.value <= key <= K.Key_9.value:
            n = key - K.Key_1.value
            if self.expanded is not None:
                _s, _c, children = self._child_layout()
                if n < len(children):
                    self._choose(children[n])
            elif n < len(self.items):
                item = self.items[n]
                if item.children:
                    self._expand(n)
                    self.update()
                else:
                    self._choose(item)
        elif key in (K.Key_Return.value, K.Key_Enter.value, K.Key_Space.value) and self.hover:
            kind, idx = self.hover
            if kind == "r1" and not self.items[idx].children:
                self._choose(self.items[idx])
            elif kind == "r2":
                _s, _c, children = self._child_layout()
                self._choose(children[idx])

    def event(self, e) -> bool:
        if e.type() == QEvent.Type.WindowDeactivate and self.isVisible():
            QTimer.singleShot(0, self.dismiss)
        return super().event(e)

    # ------------------------------------------------------------ çizim
    def paintEvent(self, _e) -> None:
        t = self.theme
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        # tıklamaları yakalamak için neredeyse görünmez arka plan
        p.fillRect(self.rect(), QColor(0, 0, 0, 1))

        p.translate(self.center)
        s = 0.82 + 0.18 * self._p
        p.scale(s, s)
        p.setOpacity(self._p)

        # gölge
        sr = R1_OUT + 26
        grad = QRadialGradient(QPointF(0, 6), sr)
        clear = QColor(0, 0, 0, 0)
        grad.setColorAt(0.0, clear)
        grad.setColorAt((R1_OUT - 8) / sr, clear)
        grad.setColorAt((R1_OUT - 2) / sr, t.shadow)
        grad.setColorAt(1.0, clear)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(grad))
        p.drawEllipse(QPointF(0, 6), R1_OUT + 26, R1_OUT + 26)

        self._paint_ring1(p, t)
        if self.expanded is not None:
            p.save()
            p.setOpacity(self._p * self._p2)
            k = 0.9 + 0.1 * self._p2
            p.scale(k, k)
            self._paint_ring2(p, t)
            p.restore()
        self._paint_center(p, t)
        p.end()

    def _paint_ring1(self, p: QPainter, t: Theme) -> None:
        n = len(self.items)
        span = self.span
        for i, item in enumerate(self.items):
            start = i * span - span / 2.0 + GAP_DEG / 2.0
            sweep = span - GAP_DEG if n > 1 else 359.9
            path = _slice(R1_IN, R1_OUT, start, sweep)
            hovered = self.hover == ("r1", i)
            active = self.expanded == i
            if hovered:
                fill = t.accent
            elif active:
                fill = QColor(t.accent)
                fill.setAlpha(120)
            else:
                fill = t.base
            p.setPen(QPen(t.border, 1))
            p.setBrush(fill)
            p.drawPath(path)
            fg = t.accent_text if hovered else t.text
            mid = (R1_IN + R1_OUT) / 2.0 + 4
            c = _polar(mid, i * span)
            self._draw_item(p, item, c, fg, width=self._label_width(mid, span))
            if item.children:  # alt menü göstergesi
                tip = _polar(R1_OUT - 7, i * span)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(fg if hovered else t.subtext)
                p.drawEllipse(tip, 2.2, 2.2)

    def _paint_ring2(self, p: QPainter, t: Theme) -> None:
        start, cs, children = self._child_layout()
        for j, child in enumerate(children):
            a0 = start + j * cs + GAP_DEG / 2.0
            path = _slice(R2_IN, R2_OUT, a0, cs - GAP_DEG)
            hovered = self.hover == ("r2", j)
            p.setPen(QPen(t.border, 1))
            p.setBrush(t.accent if hovered else t.base2)
            p.drawPath(path)
            fg = t.accent_text if hovered else t.text
            mid = (R2_IN + R2_OUT) / 2.0
            c = _polar(mid, start + (j + 0.5) * cs)
            self._draw_item(p, child, c, fg, width=self._label_width(mid, cs), small=True)

    def _paint_center(self, p: QPainter, t: Theme) -> None:
        hovered = self.hover == ("center", 0)
        p.setPen(QPen(t.border, 1))
        p.setBrush(t.base2 if not hovered else t.base)
        p.drawEllipse(QPointF(0, 0), R0, R0)
        if hovered:
            p.setPen(t.subtext)
            p.setFont(QFont("Segoe UI", 15))
            p.drawText(QRectF(-R0, -R0, 2 * R0, 2 * R0), Qt.AlignmentFlag.AlignCenter, "✕")
            return
        hint = ""
        if self.hover:
            kind, idx = self.hover
            act: Action | None = None
            if kind == "r1" and 0 <= idx < len(self.items):
                act = self.items[idx]
            elif kind == "r2":
                _s, _c, children = self._child_layout()
                act = children[idx] if 0 <= idx < len(children) else None
            if act is not None:
                hint = act.hint
                if act.ctrl is not None and self._ctrl_down():
                    hint = (act.ctrl.hint or act.hint).split("\n")[0] + "\n(Ctrl)"
        p.setPen(t.text)
        p.setFont(self.title_font)
        rect = QRectF(-R0 + 6, -R0 + 6, 2 * R0 - 12, 2 * R0 - 12)
        text = self.title
        if hint:
            p.setPen(t.subtext)
            p.setFont(self.hint_font)
            text = hint
        p.drawText(rect, Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, text)

    @staticmethod
    def _label_width(r: float, span_deg: float) -> float:
        return max(40.0, min(96.0, 2 * math.pi * r * span_deg / 360.0 - 8))

    def _draw_item(self, p: QPainter, item: Action, c: QPointF, fg: QColor, width: float,
                   small: bool = False) -> None:
        font = self.label_font_bold if small else self.label_font
        fm = QFontMetrics(font)
        lines = item.label.split("\n")
        lines = [fm.elidedText(l, Qt.TextElideMode.ElideRight, int(width)) for l in lines]
        lh = fm.height()
        icon_h = 24 if item.icon else 0
        total = icon_h + lh * len(lines)
        y = c.y() - total / 2.0
        if item.icon:
            p.setFont(self.icon_font)
            p.setPen(fg)
            p.drawText(QRectF(c.x() - 20, y - 2, 40, icon_h + 4), Qt.AlignmentFlag.AlignCenter, item.icon)
            y += icon_h
        p.setFont(font)
        p.setPen(fg)
        for line in lines:
            p.drawText(QRectF(c.x() - width / 2.0, y, width, lh), Qt.AlignmentFlag.AlignCenter, line)
            y += lh
