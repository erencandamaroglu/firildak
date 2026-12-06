"""Sağ altta çıkan iş listesi."""
from __future__ import annotations

from PyQt6.QtCore import QEvent, Qt, QTimer
from PyQt6.QtGui import QColor, QGuiApplication, QPainter, QPainterPath
from PyQt6.QtWidgets import (QHBoxLayout, QLabel, QMessageBox, QProgressBar, QPushButton, QScrollArea,
                             QVBoxLayout, QWidget)

from ..jobs import Job, JobManager
from ..tools import open_path, reveal_in_explorer
from .theme import current_theme

MAX_ROWS = 8


class JobRow(QWidget):
    def __init__(self, job: Job, parent=None) -> None:
        super().__init__(parent)
        self.job = job
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 8, 10, 8)
        lay.setSpacing(4)

        top = QHBoxLayout()
        self.title = QLabel(job.title)
        self.title.setObjectName("rowTitle")
        self.title.setMinimumWidth(10)
        top.addWidget(self.title, 1)
        self.btn_open = QPushButton("Aç")
        self.btn_show = QPushButton("Göster")
        self.btn_cancel = QPushButton("İptal")
        self.btn_err = QPushButton("Ayrıntı")
        for b in (self.btn_open, self.btn_show, self.btn_cancel, self.btn_err):
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setObjectName("rowBtn")
            top.addWidget(b)
        lay.addLayout(top)

        self.bar = QProgressBar()
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(5)
        self.bar.setRange(0, 1000)
        lay.addWidget(self.bar)

        self.status = QLabel(job.status)
        self.status.setObjectName("rowStatus")
        lay.addWidget(self.status)

        self.btn_cancel.clicked.connect(job.cancel)
        self.btn_show.clicked.connect(self._show)
        self.btn_open.clicked.connect(self._open)
        self.btn_err.clicked.connect(self._error)
        job.progressChanged.connect(self._progress)
        job.statusChanged.connect(self._set_status)
        job.finished.connect(lambda _r: self.refresh())
        job.failed.connect(lambda _e: self.refresh())
        job.cancelledSig.connect(self.refresh)
        self.refresh()

    def _elide(self, label: QLabel, text: str) -> None:
        fm = label.fontMetrics()
        label.setText(fm.elidedText(text, Qt.TextElideMode.ElideMiddle, 300))
        label.setToolTip(text)

    def _progress(self, v: float) -> None:
        self.bar.setRange(0, 1000)
        self.bar.setValue(int(v * 1000))

    def _set_status(self, text: str) -> None:
        if self.job.state == "running":
            self._elide(self.status, text)

    def refresh(self) -> None:
        j = self.job
        self._elide(self.title, j.title)
        running = j.state in ("queued", "running")
        has_out = bool(j.result and j.result.paths)
        self.btn_cancel.setVisible(running)
        self.btn_show.setVisible(j.state == "done" and has_out)
        self.btn_open.setVisible(j.state == "done" and has_out and len(j.result.paths) == 1)
        self.btn_err.setVisible(j.state == "failed")
        if running:
            if j.progress < 0:
                self.bar.setRange(0, 0)  # belirsiz
            self._elide(self.status, j.status)
        else:
            self.bar.setRange(0, 1000)
            self.bar.setValue(1000 if j.state == "done" else 0)
        if j.state == "done":
            r = j.result
            if r and r.paths:
                names = ", ".join(p.name for p in r.paths[:3])
                if len(r.paths) > 3:
                    names += f" +{len(r.paths) - 3}"
                self._elide(self.status, "✓ " + names)
            else:
                self._elide(self.status, "✓ " + ((r.message or "Tamamlandı") if r else "Tamamlandı").split("\n")[0])
        elif j.state == "failed":
            self._elide(self.status, "✕ " + j.error.split("\n")[0])
        elif j.state == "cancelled":
            self._elide(self.status, "İptal edildi")
        self.setProperty("state", j.state)
        self.style().unpolish(self)
        self.style().polish(self)
        for lbl in (self.status,):
            lbl.style().unpolish(lbl)
            lbl.style().polish(lbl)

    def _show(self) -> None:
        if self.job.result and self.job.result.paths:
            reveal_in_explorer(self.job.result.paths[0])

    def _open(self) -> None:
        if self.job.result and self.job.result.paths:
            open_path(self.job.result.paths[0])

    def _error(self) -> None:
        QMessageBox.warning(self, self.job.title, self.job.error)


class JobsPanel(QWidget):
    def __init__(self, manager: JobManager) -> None:
        super().__init__(None)
        self.manager = manager
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool
                            | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setFixedWidth(380)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(12, 10, 12, 12)
        outer.setSpacing(6)
        head = QHBoxLayout()
        title = QLabel("Fırıldak · İşler")
        title.setObjectName("panelTitle")
        head.addWidget(title, 1)
        clear = QPushButton("Temizle")
        clear.setObjectName("rowBtn")
        clear.clicked.connect(self.clear_done)
        close = QPushButton("✕")
        close.setObjectName("rowBtn")
        close.clicked.connect(self.hide)
        head.addWidget(clear)
        head.addWidget(close)
        outer.addLayout(head)

        self.list_host = QWidget()
        self.list_lay = QVBoxLayout(self.list_host)
        self.list_lay.setContentsMargins(0, 0, 0, 0)
        self.list_lay.setSpacing(6)
        self.list_lay.addStretch(1)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self.scroll.setWidget(self.list_host)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        outer.addWidget(self.scroll)

        self.empty = QLabel("Henüz bir iş yok. Bir dosya seçip Alt'a basın.")
        self.empty.setObjectName("rowStatus")
        self.empty.setWordWrap(True)
        outer.addWidget(self.empty)

        self.rows: list[JobRow] = []
        self._hide_timer = QTimer(self, singleShot=True, interval=6000)
        self._hide_timer.timeout.connect(self._auto_hide)

        manager.jobAdded.connect(self.add_job)
        manager.jobFinished.connect(lambda _j: self._schedule_hide())
        self.apply_theme()

    def apply_theme(self) -> None:
        t = current_theme()
        self._bg = t.base
        self._border = t.border
        txt = t.text.name()
        sub = t.subtext.name()
        acc = t.accent.name()
        row = t.base2.name(QColor.NameFormat.HexArgb)
        track = "rgba(255,255,255,30)" if t.dark else "rgba(0,0,0,25)"
        self.setStyleSheet(f"""
            QLabel#panelTitle {{ color:{txt}; font: 600 10pt 'Segoe UI'; }}
            QLabel#rowTitle {{ color:{txt}; font: 600 9pt 'Segoe UI'; }}
            QLabel#rowStatus {{ color:{sub}; font: 8pt 'Segoe UI'; }}
            JobRow[state="failed"] QLabel#rowStatus {{ color:#e5484d; }}
            JobRow {{ background:{row}; border-radius:8px; }}
            QPushButton#rowBtn {{ color:{acc}; background:transparent; border:none;
                                  font: 600 8pt 'Segoe UI'; padding:2px 6px; }}
            QPushButton#rowBtn:hover {{ text-decoration: underline; }}
            QProgressBar {{ background:{track}; border:none; border-radius:2px; }}
            QProgressBar::chunk {{ background:{acc}; border-radius:2px; }}
            QScrollArea, QScrollArea > QWidget > QWidget {{ background: transparent; }}
        """)
        for r in self.rows:
            r.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(self.rect().adjusted(1, 1, -1, -1).toRectF(), 12, 12)
        p.fillPath(path, self._bg)
        p.setPen(self._border)
        p.drawPath(path)

    def add_job(self, job: Job) -> None:
        row = JobRow(job)
        row.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.list_lay.insertWidget(0, row)
        self.rows.insert(0, row)
        while len(self.rows) > MAX_ROWS * 3:
            old = self.rows.pop()
            old.setParent(None)
            old.deleteLater()
        self.popup()

    def clear_done(self) -> None:
        for r in list(self.rows):
            if r.job.state not in ("queued", "running"):
                self.rows.remove(r)
                r.setParent(None)
                r.deleteLater()
        self._relayout()
        if not self.rows:
            self.hide()

    def _relayout(self) -> None:
        self.empty.setVisible(not self.rows)
        self.scroll.setVisible(bool(self.rows))
        visible = min(len(self.rows), MAX_ROWS) or 1
        row_h = self.rows[0].sizeHint().height() if self.rows else 60
        self.scroll.setFixedHeight(visible * (row_h + 6))
        self.adjustSize()
        screen = QGuiApplication.primaryScreen().availableGeometry()
        self.move(screen.right() - self.width() - 12, screen.bottom() - self.height() - 12)

    def popup(self) -> None:
        self._hide_timer.stop()
        self.apply_theme()
        self._relayout()
        self.show()
        self.raise_()
        self._schedule_hide()

    def _schedule_hide(self) -> None:
        if not self.manager.active():
            self._hide_timer.start()

    def _auto_hide(self) -> None:
        if self.underMouse() or self.manager.active():
            self._hide_timer.start()
            return
        self.hide()

    def event(self, e) -> bool:
        if e.type() == QEvent.Type.Leave:
            self._schedule_hide()
        return super().event(e)
