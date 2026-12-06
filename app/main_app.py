"""Uygulamanın çekirdeği: tepsi, hook, bağlam → menü → iş akışı."""
from __future__ import annotations

import logging
import threading
import time
from pathlib import Path

from PyQt6.QtCore import QObject, QPoint, Qt, pyqtSignal
from PyQt6.QtGui import QAction, QCursor, QImage
from PyQt6.QtWidgets import QApplication, QFileDialog, QMenu, QMessageBox, QSystemTrayIcon

from . import APP_TITLE
from .actions.registry import Action, build_menu, describe
from .config import config, is_autostart_enabled, set_autostart
from .context import Context, fill_from_clipboard, foreground_window, is_fullscreen, resolve_shell_context
from .hotkey import AltTapHook
from .jobs import Job, JobManager
from .tools import open_path, reveal_in_explorer, unique_path
from .ui.dialogs import QrDialog, SettingsDialog
from .ui.pie_menu import PieMenu
from .ui.progress import JobsPanel
from .ui.theme import app_icon
from .winutil import restore_foreground

log = logging.getLogger(__name__)


class _Bridge(QObject):
    tapped = pyqtSignal(int)
    contextReady = pyqtSignal(object, object)  # Context, QPoint


class FirildakApp(QObject):
    def __init__(self, app: QApplication) -> None:
        super().__init__()
        self.app = app
        self.bridge = _Bridge()
        self.jobs = JobManager()
        self.panel = JobsPanel(self.jobs)
        self.pie = PieMenu()
        self.ctx: Context | None = None
        self._resolving = False
        self._settings: SettingsDialog | None = None
        self._qr: list[QrDialog] = []
        self._last_output: Path | None = None

        self.bridge.tapped.connect(self._on_tap, Qt.ConnectionType.QueuedConnection)
        self.bridge.contextReady.connect(self._on_context, Qt.ConnectionType.QueuedConnection)
        self.pie.selected.connect(self._run_action)
        self.pie.dismissed.connect(self._restore_focus)
        self.jobs.jobFinished.connect(self._on_job_finished)

        self._build_tray()
        self.hook = AltTapHook(
            on_tap=lambda: self.bridge.tapped.emit(int(foreground_window())),
            max_ms=lambda: int(config.get("alt_tap_max_ms", 400)),
            should_handle=self._should_handle,
        )
        self.hook.start()

        if config.get("first_run", True):
            config.set("first_run", False)
            try:
                if not is_autostart_enabled():
                    set_autostart(True)
            except OSError:
                pass
            self.notify(APP_TITLE + " çalışıyor",
                        "Bir dosya seçip ya da bir video linki kopyalayıp sol Alt'a bir kez basın.")

    # ------------------------------------------------------------ tepsi
    def _build_tray(self) -> None:
        self.tray = QSystemTrayIcon(app_icon(), self)
        self.tray.setToolTip(f"{APP_TITLE} · Alt'a basın")
        menu = QMenu()
        head = menu.addAction(APP_TITLE)
        head.setEnabled(False)
        menu.addSeparator()
        self.act_enabled = QAction("Alt kısayolu etkin", menu, checkable=True)
        self.act_enabled.setChecked(bool(config.get("enabled")))
        self.act_enabled.toggled.connect(lambda v: config.set("enabled", v))
        menu.addAction(self.act_enabled)
        menu.addAction("Menüyü göster", lambda: self.bridge.tapped.emit(0))
        menu.addAction("İşler", self.show_jobs)
        menu.addAction("İndirilenler klasörü", self._open_downloads)
        menu.addAction("Ayarlar…", self.open_settings)
        menu.addSeparator()
        menu.addAction("Çıkış", self.quit)
        self.tray.setContextMenu(menu)
        self._tray_menu = menu
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.messageClicked.connect(self._on_message_clicked)
        self.tray.show()

    def _on_tray_activated(self, reason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.show_jobs()
        elif reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.open_settings()

    def _on_message_clicked(self) -> None:
        if self._last_output and self._last_output.exists():
            reveal_in_explorer(self._last_output)

    # ------------------------------------------------------------ hook → menü
    def _should_handle(self) -> bool:
        """Hook thread'inde çağrılır, hızlı olmalı."""
        if not config.get("enabled", True):
            return False
        if self.pie.isVisible():
            return True
        if config.get("skip_fullscreen", True) and is_fullscreen(foreground_window()):
            return False
        return True

    def _on_tap(self, hwnd: int) -> None:
        if self.pie.isVisible():
            self.pie.dismiss()
            return
        if self._resolving:
            return
        self._resolving = True
        pos = QCursor.pos()

        def work() -> None:
            ctx = Context(hwnd=hwnd)
            try:
                if hwnd:
                    ctx = resolve_shell_context(hwnd)
            except Exception:  # noqa: BLE001
                log.exception("Bağlam çözülemedi")
            self.bridge.contextReady.emit(ctx, pos)

        threading.Thread(target=work, name="ContextResolver", daemon=True).start()

    def _on_context(self, ctx: Context, pos: QPoint) -> None:
        self._resolving = False
        try:
            ctx = fill_from_clipboard(ctx)
            items = build_menu(ctx, self)
        except Exception:  # noqa: BLE001
            log.exception("Menü oluşturulamadı")
            return
        log.info("Bağlam: %s (%s) %s", ctx.kind, ctx.source, [str(f) for f in ctx.files][:5] or ctx.url)
        self.ctx = ctx
        self.pie.popup(items, describe(ctx), pos)

    def _restore_focus(self) -> None:
        if self.ctx and self.ctx.hwnd:
            restore_foreground(self.ctx.hwnd)

    def _run_action(self, action: Action) -> None:
        self._restore_focus()
        try:
            if action.instant:
                action.instant()
            elif action.work:
                self.jobs.submit(action.title or action.label.replace("\n", " "), action.work)
        except Exception as e:  # noqa: BLE001
            log.exception("Eylem hatası")
            self.notify("Hata", str(e))

    def _on_job_finished(self, job: Job) -> None:
        if job.state == "done":
            r = job.result
            if r and r.clipboard:
                self.set_clipboard(r.clipboard)
            if r and r.paths:
                self._last_output = r.paths[0]
                names = "\n".join(p.name for p in r.paths[:3])
                self.notify("✓ " + job.title, (r.message or names)[:250])
                if config.get("open_folder_after_download") and ":" in job.title and \
                        str(r.paths[0]).startswith(str(self.download_dir())):
                    reveal_in_explorer(r.paths[0])
            elif r and r.message:
                self.notify("✓ " + job.title, r.message)
            config.add_recent({"title": job.title, "time": time.strftime("%Y-%m-%d %H:%M"),
                               "paths": [str(p) for p in (r.paths if r else [])][:5]})
        elif job.state == "failed":
            self.notify("✕ " + job.title, job.error[:250])

    # ------------------------------------------------------------ Services
    def notify(self, title: str, message: str) -> None:
        self.tray.showMessage(title, message, app_icon(), 4000)

    def set_clipboard(self, text: str) -> None:
        QApplication.clipboard().setText(text)

    def show_qr(self, text: str) -> None:
        dlg = QrDialog(text, self.download_dir())
        dlg.destroyed.connect(lambda *_: self._qr.remove(dlg) if dlg in self._qr else None)
        self._qr.append(dlg)
        dlg.show()
        dlg.raise_()
        dlg.activateWindow()

    def open_settings(self) -> None:
        if self._settings and self._settings.isVisible():
            self._settings.raise_()
            self._settings.activateWindow()
            return
        self._settings = SettingsDialog()
        self._settings.accepted.connect(lambda: self.act_enabled.setChecked(bool(config.get("enabled"))))
        self._settings.show()
        self._settings.raise_()
        self._settings.activateWindow()

    def show_jobs(self) -> None:
        self.panel.popup()

    def download_dir(self) -> Path:
        return Path(config.get("download_dir"))

    def _open_downloads(self) -> None:
        d = self.download_dir()
        d.mkdir(parents=True, exist_ok=True)
        open_path(d)

    def pick_folder(self, title: str) -> Path | None:
        start = config.get("last_browse_dir") or str(Path.home())
        if self.ctx and self.ctx.files:
            start = config.get("last_browse_dir") or str(self.ctx.files[0].parent)
        folder = QFileDialog.getExistingDirectory(None, title, start)
        if not folder:
            return None
        config.set("last_browse_dir", folder)
        return Path(folder)

    def submit(self, title: str, work) -> None:
        self.jobs.submit(title, work)

    def open_image_editor(self, files: list[Path]) -> None:
        from .ui.image_editor import ImageEditor

        try:
            dlg = ImageEditor(files, self.submit)
        except Exception as e:  # noqa: BLE001 - açılamayan/bozuk resim
            log.exception("Resim açılamadı")
            self.notify("Resim açılamadı", str(e)[:200])
            return
        self._qr.append(dlg)  # açık pencereleri canlı tut
        dlg.destroyed.connect(lambda *_: self._qr.remove(dlg) if dlg in self._qr else None)
        dlg.show()
        dlg.raise_()
        dlg.activateWindow()
        from .winutil import force_foreground

        force_foreground(int(dlg.winId()))

    def save_clipboard_image(self, fmt: str) -> None:
        img: QImage = QApplication.clipboard().image()
        if img.isNull():
            self.notify("Pano", "Panoda resim yok.")
            return
        d = self.download_dir()
        d.mkdir(parents=True, exist_ok=True)
        out = unique_path(d / f"pano_{time.strftime('%Y%m%d_%H%M%S')}.{fmt}")
        if fmt == "jpg":
            img = img.convertToFormat(QImage.Format.Format_RGB32)
        if img.save(str(out), fmt.upper(), 92 if fmt == "jpg" else -1):
            self._last_output = out
            self.notify("Resim kaydedildi", out.name)
        else:
            self.notify("Hata", "Resim kaydedilemedi.")

    # ------------------------------------------------------------ çıkış
    def quit(self, force: bool = False) -> None:
        """force=True: soru sormadan kapat (kur/güncelle betiklerinden gelen istek)."""
        if self.jobs.active():
            if not force:
                r = QMessageBox.question(None, APP_TITLE, "Devam eden işler var. Yine de çıkılsın mı?")
                if r != QMessageBox.StandardButton.Yes:
                    return
            self.jobs.cancel_all()
            self.jobs.pool.waitForDone(5000)  # iptal edilen işler yarım dosyaları temizlesin
        self.hook.stop()
        self.tray.hide()
        self.app.quit()
