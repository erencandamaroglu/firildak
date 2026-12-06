"""Resim kırpma / yeniden boyutlandırma penceresi."""
from __future__ import annotations

from pathlib import Path
from typing import Callable

from PIL import Image, ImageOps
from PyQt6.QtCore import QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QCursor, QFont, QGuiApplication, QImage, QPainter, QPainterPath, QPen, QPixmap
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QDialog, QFormLayout, QGroupBox, QHBoxLayout, QLabel,
                             QMessageBox, QPushButton, QSpinBox, QVBoxLayout, QWidget)

from ..jobs import JobResult
from .theme import app_icon

PREVIEW_MAX = 2000  # ekranda gösterilen önizlemenin en uzun kenarı
HANDLE = 9  # tutamaç yakalama mesafesi (px)
MIN_SIZE = 4  # en küçük kırpma (resim pikseli)

RATIOS = [("Serbest", None), ("Orijinal", "orig"), ("1:1", 1.0), ("4:3", 4 / 3), ("3:4", 3 / 4),
          ("16:9", 16 / 9), ("9:16", 9 / 16), ("3:2", 3 / 2), ("2:3", 2 / 3)]
FORMATS = [("Aynı format", ""), ("PNG", ".png"), ("JPG", ".jpg"), ("WEBP", ".webp")]


def load_image(path: Path) -> Image.Image:
    from ..actions import image as _img  # HEIC desteğini kaydeder

    _ = _img
    im = Image.open(path)
    im.load()
    return ImageOps.exif_transpose(im)


def pil_to_qimage(im: Image.Image) -> QImage:
    rgba = im.convert("RGBA")
    data = rgba.tobytes("raw", "RGBA")
    return QImage(data, rgba.width, rgba.height, rgba.width * 4, QImage.Format.Format_RGBA8888).copy()


class CropView(QWidget):
    """Resmi gösterir ve üzerinde sürüklenebilir kırpma çerçevesi çizer.

    Kırpma dikdörtgeni her zaman gerçek resim pikselleri cinsinden tutulur.
    """

    cropChanged = pyqtSignal(QRectF)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setMouseTracking(True)
        self.setMinimumSize(420, 320)
        self.pixmap = QPixmap()
        self.img_w = self.img_h = 1
        self.crop = QRectF()
        self.ratio: float | None = None
        self._drag: str | None = None  # tl tr bl br l r t b move new
        self._press_img = QPointF()
        self._press_crop = QRectF()
        self._anchor = QPointF()

    # ------------------------------------------------------------ kurulum
    def set_image(self, im: Image.Image) -> None:
        self.img_w, self.img_h = im.size
        prev = im.copy()
        prev.thumbnail((PREVIEW_MAX, PREVIEW_MAX))
        self.pixmap = QPixmap.fromImage(pil_to_qimage(prev))
        self.reset_crop()

    def reset_crop(self) -> None:
        self.crop = QRectF(0, 0, self.img_w, self.img_h)
        if self.ratio:
            self.apply_ratio(self.ratio)
        else:
            self._emit()

    def apply_ratio(self, ratio: float | None) -> None:
        """Mevcut çerçevenin merkezinde, oranı tutan en büyük çerçeveyi kur."""
        self.ratio = ratio
        if ratio:
            c = self.crop.center() if not self.crop.isEmpty() else QPointF(self.img_w / 2, self.img_h / 2)
            w = self.img_w
            h = w / ratio
            if h > self.img_h:
                h = self.img_h
                w = h * ratio
            x = min(max(c.x() - w / 2, 0), self.img_w - w)
            y = min(max(c.y() - h / 2, 0), self.img_h - h)
            self.crop = QRectF(x, y, w, h)
        self._emit()

    def set_crop(self, rect: QRectF) -> None:
        self.crop = rect.intersected(QRectF(0, 0, self.img_w, self.img_h))
        self._emit()

    def _emit(self) -> None:
        self.update()
        self.cropChanged.emit(QRectF(self.crop))

    # ------------------------------------------------------------ koordinatlar
    def _img_rect(self) -> QRectF:
        if self.img_w <= 0 or self.img_h <= 0:
            return QRectF()
        avail = QRectF(self.rect()).adjusted(12, 12, -12, -12)
        s = min(avail.width() / self.img_w, avail.height() / self.img_h)
        w, h = self.img_w * s, self.img_h * s
        return QRectF(avail.center().x() - w / 2, avail.center().y() - h / 2, w, h)

    def _scale(self) -> float:
        r = self._img_rect()
        return r.width() / self.img_w if self.img_w else 1.0

    def _to_widget(self, rect: QRectF) -> QRectF:
        r, s = self._img_rect(), self._scale()
        return QRectF(r.x() + rect.x() * s, r.y() + rect.y() * s, rect.width() * s, rect.height() * s)

    def _to_img(self, p: QPointF, clamp: bool = True) -> QPointF:
        r, s = self._img_rect(), self._scale() or 1.0
        x, y = (p.x() - r.x()) / s, (p.y() - r.y()) / s
        if clamp:
            x = min(max(x, 0.0), float(self.img_w))
            y = min(max(y, 0.0), float(self.img_h))
        return QPointF(x, y)

    def _hit(self, p: QPointF) -> str | None:
        w = self._to_widget(self.crop)
        near = lambda a, b: abs(a - b) <= HANDLE  # noqa: E731
        corners = {"tl": w.topLeft(), "tr": w.topRight(), "bl": w.bottomLeft(), "br": w.bottomRight()}
        for name, c in corners.items():
            if near(p.x(), c.x()) and near(p.y(), c.y()):
                return name
        in_x = w.left() - HANDLE < p.x() < w.right() + HANDLE
        in_y = w.top() - HANDLE < p.y() < w.bottom() + HANDLE
        if in_y and near(p.x(), w.left()):
            return "l"
        if in_y and near(p.x(), w.right()):
            return "r"
        if in_x and near(p.y(), w.top()):
            return "t"
        if in_x and near(p.y(), w.bottom()):
            return "b"
        if w.contains(p):
            return "move"
        return None

    CURSORS = {
        "tl": Qt.CursorShape.SizeFDiagCursor, "br": Qt.CursorShape.SizeFDiagCursor,
        "tr": Qt.CursorShape.SizeBDiagCursor, "bl": Qt.CursorShape.SizeBDiagCursor,
        "l": Qt.CursorShape.SizeHorCursor, "r": Qt.CursorShape.SizeHorCursor,
        "t": Qt.CursorShape.SizeVerCursor, "b": Qt.CursorShape.SizeVerCursor,
        "move": Qt.CursorShape.SizeAllCursor,
    }

    # ------------------------------------------------------------ fare
    def mousePressEvent(self, e) -> None:
        if e.button() != Qt.MouseButton.LeftButton:
            return
        pos = e.position()
        self._drag = self._hit(pos)
        self._press_img = self._to_img(pos)
        self._press_crop = QRectF(self.crop)
        if self._drag is None and self._img_rect().contains(pos):
            self._drag = "new"
            self._anchor = self._press_img
        elif self._drag in ("tl", "tr", "bl", "br"):
            opposite = {"tl": "bottomRight", "tr": "bottomLeft", "bl": "topRight", "br": "topLeft"}
            self._anchor = getattr(self._press_crop, opposite[self._drag])()

    def mouseMoveEvent(self, e) -> None:
        pos = e.position()
        if self._drag is None:
            h = self._hit(pos)
            if h:
                self.setCursor(self.CURSORS[h])
            elif self._img_rect().contains(pos):
                self.setCursor(Qt.CursorShape.CrossCursor)
            else:
                self.unsetCursor()
            return
        p = self._to_img(pos)
        if self._drag == "move":
            d = p - self._press_img
            r = QRectF(self._press_crop)
            x = min(max(r.x() + d.x(), 0), self.img_w - r.width())
            y = min(max(r.y() + d.y(), 0), self.img_h - r.height())
            r.moveTo(x, y)
            self.crop = r
        elif self._drag in ("tl", "tr", "bl", "br", "new"):
            self.crop = self._from_anchor(self._anchor, p)
        else:
            self.crop = self._edge(self._drag, p)
        self._emit()

    def mouseReleaseEvent(self, e) -> None:
        if self._drag == "new" and (self.crop.width() < MIN_SIZE or self.crop.height() < MIN_SIZE):
            self.crop = QRectF(self._press_crop)  # yanlışlıkla tıklama: eski çerçeveye dön
            self._emit()
        self._drag = None

    def _from_anchor(self, a: QPointF, p: QPointF) -> QRectF:
        w, h = abs(p.x() - a.x()), abs(p.y() - a.y())
        if self.ratio:
            if h == 0 or w / max(h, 1e-6) > self.ratio:
                w = h * self.ratio
            else:
                h = w / self.ratio
        if self._drag != "new":  # köşe sürüklerken çerçeve kaybolmasın
            w, h = max(w, MIN_SIZE), max(h, MIN_SIZE)
        x = a.x() if p.x() >= a.x() else a.x() - w
        y = a.y() if p.y() >= a.y() else a.y() - h
        r = QRectF(x, y, w, h)
        # sınırlar dışına taşarsa (MIN_SIZE yüzünden) içeri it
        r.moveLeft(min(max(r.left(), 0), self.img_w - r.width()))
        r.moveTop(min(max(r.top(), 0), self.img_h - r.height()))
        return r

    def _edge(self, edge: str, p: QPointF) -> QRectF:
        r = QRectF(self._press_crop)
        if edge == "l":
            r.setLeft(min(p.x(), r.right() - MIN_SIZE))
        elif edge == "r":
            r.setRight(max(p.x(), r.left() + MIN_SIZE))
        elif edge == "t":
            r.setTop(min(p.y(), r.bottom() - MIN_SIZE))
        elif edge == "b":
            r.setBottom(max(p.y(), r.top() + MIN_SIZE))
        if self.ratio:
            if edge in ("l", "r"):  # yükseklik genişliği takip eder, dikey merkez sabit
                h = r.width() / self.ratio
                if h > self.img_h:
                    h = self.img_h
                    w = h * self.ratio
                    if edge == "l":
                        r.setLeft(r.right() - w)
                    else:
                        r.setRight(r.left() + w)
                cy = min(max(self._press_crop.center().y(), h / 2), self.img_h - h / 2)
                r.setTop(cy - h / 2)
                r.setHeight(h)
            else:  # genişlik yüksekliği takip eder, yatay merkez sabit
                w = r.height() * self.ratio
                if w > self.img_w:
                    w = self.img_w
                    h = w / self.ratio
                    if edge == "t":
                        r.setTop(r.bottom() - h)
                    else:
                        r.setBottom(r.top() + h)
                cx = min(max(self._press_crop.center().x(), w / 2), self.img_w - w / 2)
                r.setLeft(cx - w / 2)
                r.setWidth(w)
        return r.intersected(QRectF(0, 0, self.img_w, self.img_h))

    # ------------------------------------------------------------ çizim
    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.fillRect(self.rect(), QColor(40, 40, 44))
        img_r = self._img_rect()
        if self.pixmap.isNull() or img_r.isEmpty():
            return
        p.drawPixmap(img_r, self.pixmap, QRectF(self.pixmap.rect()))
        c = self._to_widget(self.crop)

        shade = QPainterPath()
        shade.addRect(img_r)
        hole = QPainterPath()
        hole.addRect(c)
        p.fillPath(shade.subtracted(hole), QColor(0, 0, 0, 140))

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
        for pt in (c.topLeft(), c.topRight(), c.bottomLeft(), c.bottomRight()):
            p.drawRect(QRectF(pt.x() - 4.5, pt.y() - 4.5, 9, 9))
        for pt in (QPointF(c.center().x(), c.top()), QPointF(c.center().x(), c.bottom()),
                   QPointF(c.left(), c.center().y()), QPointF(c.right(), c.center().y())):
            p.drawRect(QRectF(pt.x() - 3.5, pt.y() - 3.5, 7, 7))

        txt = f"{round(self.crop.width())} × {round(self.crop.height())}"
        p.setFont(QFont("Segoe UI", 9, QFont.Weight.DemiBold))
        fm = p.fontMetrics()
        tw, th = fm.horizontalAdvance(txt) + 12, fm.height() + 4
        ty = c.top() - th - 4 if c.top() - th - 4 > img_r.top() else c.top() + 4
        box = QRectF(c.left(), ty, tw, th)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(0, 0, 0, 170))
        p.drawRoundedRect(box, 4, 4)
        p.setPen(QColor(255, 255, 255))
        p.drawText(box, Qt.AlignmentFlag.AlignCenter, txt)
        p.end()


class ImageEditor(QDialog):
    """Kırp / döndür / yeniden boyutlandır; her zaman yeni dosyaya kaydeder."""

    def __init__(self, files: list[Path], submit: Callable, parent=None) -> None:
        super().__init__(parent)
        self.files = files
        self.src = files[0]
        self.submit = submit
        self.rotation = 0  # derece, saat yönü
        self.base = load_image(self.src)
        self.im = self.base
        self._updating = False

        self.setWindowTitle(f"Kırp / Boyutlandır — {self.src.name}")
        self.setWindowIcon(app_icon())
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint)

        self.view = CropView()
        self.view.cropChanged.connect(self._on_crop)

        # --- kırpma
        crop_box = QGroupBox("Kırpma")
        cf = QFormLayout(crop_box)
        self.ratio = QComboBox()
        for label, val in RATIOS:
            self.ratio.addItem(label, val)
        self.ratio.currentIndexChanged.connect(self._on_ratio)
        cf.addRow("Oran:", self.ratio)
        self.crop_lbl = QLabel()
        cf.addRow("Seçim:", self.crop_lbl)
        rot = QHBoxLayout()
        for text, deg in (("↺ Sola", -90), ("↻ Sağa", 90)):
            b = QPushButton(text)
            b.clicked.connect(lambda _c, d=deg: self._rotate(d))
            rot.addWidget(b)
        cf.addRow("Döndür:", self._wrap(rot))
        reset = QPushButton("Kırpmayı sıfırla")
        reset.clicked.connect(self.view.reset_crop)
        cf.addRow("", reset)

        # --- boyut
        size_box = QGroupBox("Çıktı boyutu")
        sf = QFormLayout(size_box)
        self.out_w = QSpinBox()
        self.out_h = QSpinBox()
        for s in (self.out_w, self.out_h):
            s.setRange(1, 30000)
            s.setSuffix(" px")
            s.setKeyboardTracking(False)
        self.out_w.valueChanged.connect(lambda v: self._on_size("w", v))
        self.out_h.valueChanged.connect(lambda v: self._on_size("h", v))
        sf.addRow("Genişlik:", self.out_w)
        sf.addRow("Yükseklik:", self.out_h)
        self.lock = QCheckBox("Oranı koru")
        self.lock.setChecked(True)
        sf.addRow("", self.lock)
        pct = QHBoxLayout()
        for v in (25, 50, 75, 100):
            b = QPushButton(f"%{v}")
            b.setFixedWidth(44)
            b.clicked.connect(lambda _c, v=v: self._set_percent(v))
            pct.addWidget(b)
        sf.addRow("Ölçek:", self._wrap(pct))

        # --- kayıt
        save_box = QGroupBox("Kaydet")
        vf = QFormLayout(save_box)
        self.fmt = QComboBox()
        for label, val in FORMATS:
            self.fmt.addItem(label, val)
        vf.addRow("Format:", self.fmt)
        self.all_files = QCheckBox(f"Diğer {len(files) - 1} resme de aynı kırpma ve ölçeği uygula")
        self.all_files.setVisible(len(files) > 1)
        self.all_files.setChecked(len(files) > 1)
        vf.addRow(self.all_files)
        note = QLabel("Orijinal dosya değişmez; yanına yeni dosya olarak kaydedilir.")
        note.setWordWrap(True)
        note.setStyleSheet("color: gray;")
        vf.addRow(note)

        save = QPushButton("Kaydet")
        save.setDefault(True)
        save.clicked.connect(self._save)
        cancel = QPushButton("Vazgeç")
        cancel.clicked.connect(self.reject)
        btns = QHBoxLayout()
        btns.addStretch(1)
        btns.addWidget(cancel)
        btns.addWidget(save)

        side = QVBoxLayout()
        side.addWidget(crop_box)
        side.addWidget(size_box)
        side.addWidget(save_box)
        side.addStretch(1)
        side.addLayout(btns)
        side_w = QWidget()
        side_w.setLayout(side)
        side_w.setFixedWidth(300)

        lay = QHBoxLayout(self)
        lay.addWidget(self.view, 1)
        lay.addWidget(side_w)

        self.view.set_image(self.im)
        screen = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        g = screen.availableGeometry()
        self.resize(int(g.width() * 0.8), int(g.height() * 0.82))
        self.move(g.center().x() - self.width() // 2, g.center().y() - self.height() // 2)

    @staticmethod
    def _wrap(layout) -> QWidget:
        w = QWidget()
        layout.setContentsMargins(0, 0, 0, 0)
        w.setLayout(layout)
        return w

    # ------------------------------------------------------------ olaylar
    def _on_ratio(self) -> None:
        val = self.ratio.currentData()
        if val == "orig":
            val = self.im.width / self.im.height
        self.view.apply_ratio(val)

    def _rotate(self, deg: int) -> None:
        self.rotation = (self.rotation + deg) % 360
        # PIL rotate saat yönünün tersine döndürür
        self.im = self.base.rotate(-self.rotation, expand=True) if self.rotation else self.base
        self.view.set_image(self.im)
        if self.ratio.currentData() == "orig":
            self._on_ratio()

    def _on_crop(self, r: QRectF) -> None:
        self.crop_lbl.setText(f"{round(r.width())} × {round(r.height())} px  (x {round(r.x())}, y {round(r.y())})")
        self._set_output(round(r.width()), round(r.height()))

    def _set_output(self, w: int, h: int) -> None:
        self._updating = True
        self.out_w.setValue(max(1, w))
        self.out_h.setValue(max(1, h))
        self._updating = False

    def _on_size(self, which: str, v: int) -> None:
        if self._updating or not self.lock.isChecked():
            return
        c = self.view.crop
        if c.width() <= 0 or c.height() <= 0:
            return
        if which == "w":
            self._set_output(v, round(v * c.height() / c.width()))
        else:
            self._set_output(round(v * c.width() / c.height()), v)

    def _set_percent(self, pct: int) -> None:
        c = self.view.crop
        self._set_output(round(c.width() * pct / 100), round(c.height() * pct / 100))

    # ------------------------------------------------------------ kaydet
    def _save(self) -> None:
        c = self.view.crop
        if c.width() < 1 or c.height() < 1:
            QMessageBox.warning(self, "Kırp", "Kırpma alanı çok küçük.")
            return
        W, H = self.im.size
        rel = (c.x() / W, c.y() / H, c.right() / W, c.bottom() / H)
        scale = (self.out_w.value() / c.width(), self.out_h.value() / c.height())
        box = (round(c.x()), round(c.y()), round(c.right()), round(c.bottom()))
        out_size = (self.out_w.value(), self.out_h.value())
        fmt = self.fmt.currentData()
        rotation = self.rotation
        ratio = self.view.ratio  # oran seçiliyse diğer resimler de bu oranda ve aynı boyutta çıkar
        rel_w, rel_cx, rel_cy = c.width() / W, c.center().x() / W, c.center().y() / H
        first = self.src
        others = self.files[1:] if self.all_files.isChecked() else []

        def work(job) -> JobResult:
            from ..actions.image import _same_ext, _save as save_image
            from ..tools import output_for

            outs: list[Path] = []
            todo = [first, *others]
            for i, f in enumerate(todo):
                job.check()
                job.set_status(f"{i + 1}/{len(todo)}: {f.name}")
                im = load_image(f)
                if rotation:
                    im = im.rotate(-rotation, expand=True)
                if f == first:
                    b, size = box, out_size
                elif ratio:  # aynı oran: göreli genişlik ve merkez, sabit çıktı boyutu
                    w, h = im.size
                    cw = rel_w * w
                    ch = cw / ratio
                    if ch > h:
                        ch, cw = h, h * ratio
                    if cw > w:
                        cw, ch = w, w / ratio
                    x = min(max(rel_cx * w - cw / 2, 0), w - cw)
                    y = min(max(rel_cy * h - ch / 2, 0), h - ch)
                    b = (round(x), round(y), round(x + cw), round(y + ch))
                    size = out_size
                else:  # serbest: aynı oransal kırpma + ölçek
                    w, h = im.size
                    b = (round(rel[0] * w), round(rel[1] * h), round(rel[2] * w), round(rel[3] * h))
                    size = (max(1, round((b[2] - b[0]) * scale[0])), max(1, round((b[3] - b[1]) * scale[1])))
                im = im.crop(b)
                if im.size != size:
                    im = im.resize(size, Image.Resampling.LANCZOS)
                out = output_for(f, fmt or _same_ext(f), "duzenlenmis")
                save_image(im, out)
                outs.append(out)
                job.set_progress((i + 1) / len(todo))
            return JobResult(paths=outs, message=f"{len(outs)} resim kaydedildi"
                             + (f" ({outs[0].name})" if len(outs) == 1 else ""))

        n = 1 + len(others)
        self.submit(f"Kırp / boyutlandır ({n} resim)" if n > 1 else f"Kırp / boyutlandır: {first.name}", work)
        self.accept()
