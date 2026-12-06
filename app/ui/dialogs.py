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

from .. import APP_TITLE, VERSION
from ..config import config, is_autostart_enabled, set_autostart
from ..tools import ffmpeg_path, open_path
from .theme import app_icon


def qr_pixmap(text: str, box: int = 8) -> QPixmap:
    import qrcode

    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=box, border=3)
    qr.add_data(text)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    pm = QPixmap()
    pm.loadFromData(buf.getvalue(), "PNG")
    return pm


class QrDialog(QDialog):
    def __init__(self, text: str, download_dir: Path, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("QR kod")
        self.setWindowIcon(app_icon())
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint)
        self.download_dir = download_dir
        try:
            self.pm = qr_pixmap(text)
        except Exception as e:  # noqa: BLE001 - çok uzun metin
            QMessageBox.warning(self, "QR kod", f"QR kod oluşturulamadı:\n{e}")
            self.pm = QPixmap()
        if self.pm.width() > 520:
            self.pm = self.pm.scaled(520, 520, Qt.AspectRatioMode.KeepAspectRatio,
                                     Qt.TransformationMode.SmoothTransformation)
        lay = QVBoxLayout(self)
        img = QLabel()
        img.setPixmap(self.pm)
        img.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(img)
        cap = QLabel(text if len(text) < 90 else text[:87] + "…")
        cap.setWordWrap(True)
        cap.setAlignment(Qt.AlignmentFlag.AlignCenter)
        cap.setStyleSheet("color: gray;")
        lay.addWidget(cap)
        row = QHBoxLayout()
        b_copy = QPushButton("Resmi kopyala")
        b_save = QPushButton("Kaydet")
        b_close = QPushButton("Kapat")
        b_copy.clicked.connect(lambda: QApplication.clipboard().setPixmap(self.pm))
        b_save.clicked.connect(self._save)
        b_close.clicked.connect(self.close)
        for b in (b_copy, b_save, b_close):
            row.addWidget(b)
        lay.addLayout(row)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)

    def _save(self) -> None:
        self.download_dir.mkdir(parents=True, exist_ok=True)
        out = self.download_dir / f"qr_{time.strftime('%Y%m%d_%H%M%S')}.png"
        self.pm.save(str(out), "PNG")
        QMessageBox.information(self, "QR kod", f"Kaydedildi:\n{out}")


class SettingsDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"{APP_TITLE} ayarları")
        self.setWindowIcon(app_icon())
        self.setMinimumWidth(520)
        form = QFormLayout()
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.DontWrapRows)

        self.autostart = QCheckBox("Windows açılınca başlat")
        self.autostart.setChecked(is_autostart_enabled())
        form.addRow("Başlangıç:", self.autostart)

        self.enabled = QCheckBox("Alt tuşu menüyü açsın")
        self.enabled.setChecked(bool(config.get("enabled")))
        form.addRow("Kısayol:", self.enabled)

        self.alt_ms = QSpinBox()
        self.alt_ms.setRange(150, 1500)
        self.alt_ms.setSingleStep(50)
        self.alt_ms.setSuffix(" ms")
        self.alt_ms.setValue(int(config.get("alt_tap_max_ms")))
        self.alt_ms.setToolTip("Alt bu süreden uzun basılı tutulursa menü açılmaz.")
        form.addRow("Alt basış süresi:", self.alt_ms)

        self.skip_fs = QCheckBox("Tam ekran uygulamalarda (oyun, video) devre dışı")
        self.skip_fs.setChecked(bool(config.get("skip_fullscreen", True)))
        form.addRow("", self.skip_fs)

        self.dl_dir = QLineEdit(config.get("download_dir"))
        b = QPushButton("Seç…")
        b.clicked.connect(self._pick_dir)
        o = QPushButton("Aç")
        o.clicked.connect(lambda: (Path(self.dl_dir.text()).mkdir(parents=True, exist_ok=True),
                                   open_path(self.dl_dir.text())))
        form.addRow("İndirme klasörü:", self._row(self.dl_dir, b, o))

        self.cookies = QComboBox()
        for label, val in [("Kullanma", ""), ("Chrome", "chrome"), ("Edge", "edge"), ("Firefox", "firefox"),
                           ("Brave", "brave"), ("Opera", "opera"), ("Vivaldi", "vivaldi")]:
            self.cookies.addItem(label, val)
        idx = self.cookies.findData(config.get("cookies_browser") or "")
        self.cookies.setCurrentIndex(max(0, idx))
        self.cookies.setToolTip("Instagram/Facebook gibi giriş gerektiren içerikler için, giriş yaptığınız "
                                "tarayıcının çerezleri kullanılır. Chrome/Edge açıkken çerezler okunamayabilir.")
        form.addRow("Çerezleri tarayıcıdan al:", self.cookies)

        self.ffmpeg = QLineEdit(config.get("ffmpeg_path") or "")
        self.ffmpeg.setPlaceholderText(ffmpeg_path() or "bulunamadı — ffmpeg.exe yolunu seçin")
        fb = QPushButton("Seç…")
        fb.clicked.connect(self._pick_ffmpeg)
        form.addRow("ffmpeg.exe:", self._row(self.ffmpeg, fb))

        self.jpg_q = QSpinBox()
        self.jpg_q.setRange(40, 100)
        self.jpg_q.setValue(int(config.get("jpg_quality")))
        form.addRow("JPG/WEBP kalitesi:", self.jpg_q)

        self.theme = QComboBox()
        for label, val in [("Sistem", "auto"), ("Koyu", "dark"), ("Açık", "light")]:
            self.theme.addItem(label, val)
        self.theme.setCurrentIndex(max(0, self.theme.findData(config.get("theme"))))
        form.addRow("Tema:", self.theme)

        self.open_after = QCheckBox("İndirme bitince klasörü aç")
        self.open_after.setChecked(bool(config.get("open_folder_after_download")))
        form.addRow("", self.open_after)

        dest_box = self._build_destinations()

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        btns.button(QDialogButtonBox.StandardButton.Save).setText("Kaydet")
        btns.button(QDialogButtonBox.StandardButton.Cancel).setText("Vazgeç")
        btns.accepted.connect(self._save)
        btns.rejected.connect(self.reject)

        lay = QVBoxLayout(self)
        lay.addLayout(form)
        lay.addWidget(dest_box)
        info = QLabel(f"{APP_TITLE} {VERSION} · Dosya seçip ya da link kopyalayıp sol Alt'a bir kez basın.")
        info.setStyleSheet("color: gray;")
        info.setWordWrap(True)
        lay.addWidget(info)
        lay.addWidget(btns)

    # ------------------------------------------------------------ Gönder hedefleri
    def _build_destinations(self) -> QGroupBox:
        box = QGroupBox("Gönder hedefleri (toplu seçip Alt → Gönder)")
        v = QVBoxLayout(box)
        self.send_mode = QComboBox()
        self.send_mode.addItem("Tıklayınca taşı, Ctrl+tıklayınca kopyala", "move")
        self.send_mode.addItem("Tıklayınca kopyala, Ctrl+tıklayınca taşı", "copy")
        self.send_mode.setCurrentIndex(max(0, self.send_mode.findData(config.get("send_default", "move"))))
        v.addWidget(self.send_mode)

        self.dest_list = QListWidget()
        self.dest_list.setMinimumHeight(120)
        self.dest_list.itemDoubleClicked.connect(lambda _i: self._dest_rename())
        for d in config.get("destinations") or []:
            self._dest_item(d.get("name", ""), d.get("path", ""))
        v.addWidget(self.dest_list)

        row = QHBoxLayout()
        for text, fn in (("Ekle…", self._dest_add), ("Yeniden adlandır", self._dest_rename),
                         ("Sil", self._dest_remove), ("▲", lambda: self._dest_move(-1)),
                         ("▼", lambda: self._dest_move(1))):
            b = QPushButton(text)
            b.clicked.connect(fn)
            row.addWidget(b)
        row.addStretch(1)
        v.addLayout(row)
        tip = QLabel("İpucu: Gezgin'de bir klasör seçip Alt → \"Hedef yap\" ile de ekleyebilirsiniz.")
        tip.setStyleSheet("color: gray;")
        tip.setWordWrap(True)
        v.addWidget(tip)
        return box

    def _dest_item(self, name: str, path: str) -> None:
        exists = Path(path).is_dir()
        item = QListWidgetItem(f"{name}    —    {path}" + ("" if exists else "   (bulunamadı)"))
        item.setData(Qt.ItemDataRole.UserRole, {"name": name, "path": path})
        item.setToolTip(path)
        self.dest_list.addItem(item)

    def _dest_add(self) -> None:
        d = QFileDialog.getExistingDirectory(self, "Hedef klasör", str(Path.home()))
        if not d:
            return
        d = str(Path(d))
        if any(self.dest_list.item(i).data(Qt.ItemDataRole.UserRole)["path"].lower() == d.lower()
               for i in range(self.dest_list.count())):
            QMessageBox.information(self, "Hedef", "Bu klasör zaten listede.")
            return
        self._dest_item(Path(d).name or d, d)
        self.dest_list.setCurrentRow(self.dest_list.count() - 1)

    def _dest_rename(self) -> None:
        item = self.dest_list.currentItem()
        if not item:
            return
        data = item.data(Qt.ItemDataRole.UserRole)
        name, ok = QInputDialog.getText(self, "Yeniden adlandır", "Menüde görünecek ad:", text=data["name"])
        if ok and name.strip():
            row = self.dest_list.row(item)
            self.dest_list.takeItem(row)
            self._dest_item(name.strip(), data["path"])
            self.dest_list.insertItem(row, self.dest_list.takeItem(self.dest_list.count() - 1))
            self.dest_list.setCurrentRow(row)

    def _dest_remove(self) -> None:
        row = self.dest_list.currentRow()
        if row >= 0:
            self.dest_list.takeItem(row)

    def _dest_move(self, delta: int) -> None:
        row = self.dest_list.currentRow()
        new = row + delta
        if row < 0 or not 0 <= new < self.dest_list.count():
            return
        item = self.dest_list.takeItem(row)
        self.dest_list.insertItem(new, item)
        self.dest_list.setCurrentRow(new)

    @staticmethod
    def _row(*widgets) -> QWidget:
        w = QWidget()
        h = QHBoxLayout(w)
        h.setContentsMargins(0, 0, 0, 0)
        for i, x in enumerate(widgets):
            h.addWidget(x, 1 if i == 0 else 0)
        return w

    def _pick_dir(self) -> None:
        d = QFileDialog.getExistingDirectory(self, "İndirme klasörü", self.dl_dir.text())
        if d:
            self.dl_dir.setText(d)

    def _pick_ffmpeg(self) -> None:
        f, _ = QFileDialog.getOpenFileName(self, "ffmpeg.exe", "", "ffmpeg (ffmpeg.exe);;Programlar (*.exe)")
        if f:
            self.ffmpeg.setText(f)

    def _save(self) -> None:
        config.data.update({
            "enabled": self.enabled.isChecked(),
            "alt_tap_max_ms": self.alt_ms.value(),
            "skip_fullscreen": self.skip_fs.isChecked(),
            "download_dir": self.dl_dir.text().strip() or config.get("download_dir"),
            "cookies_browser": self.cookies.currentData(),
            "ffmpeg_path": self.ffmpeg.text().strip(),
            "jpg_quality": self.jpg_q.value(),
            "theme": self.theme.currentData(),
            "open_folder_after_download": self.open_after.isChecked(),
            "send_default": self.send_mode.currentData(),
            "destinations": [self.dest_list.item(i).data(Qt.ItemDataRole.UserRole)
                             for i in range(self.dest_list.count())],
        })
        config.save()
        try:
            set_autostart(self.autostart.isChecked())
        except OSError as e:
            QMessageBox.warning(self, "Başlangıç", f"Otomatik başlatma ayarlanamadı:\n{e}")
        self.accept()
