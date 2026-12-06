"""Fırıldak: dosya seçip ya da link kopyalayıp sol Alt'a basınca açılan dairesel menü."""
from __future__ import annotations

import getpass
import logging
import sys
from logging.handlers import RotatingFileHandler

from PyQt6.QtNetwork import QLocalServer, QLocalSocket
from PyQt6.QtWidgets import QApplication

from app import APP_NAME, APP_TITLE
from app.config import APPDATA_DIR, LOG_FILE
from app.winutil import set_app_user_model_id

SERVER_NAME = f"{APP_NAME}-{getpass.getuser()}"


def setup_logging() -> None:
    APPDATA_DIR.mkdir(parents=True, exist_ok=True)
    handlers: list[logging.Handler] = [RotatingFileHandler(LOG_FILE, maxBytes=1_000_000, backupCount=2,
                                                           encoding="utf-8")]
    if sys.stderr is not None:  # pythonw/exe'de stderr yok
        handlers.append(logging.StreamHandler())
    logging.basicConfig(level=logging.INFO, handlers=handlers,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")


def send_to_running(message: bytes) -> bool:
    """Çalışan örneğe mesaj gönderir; çalışan örnek yoksa False döner."""
    sock = QLocalSocket()
    sock.connectToServer(SERVER_NAME)
    if sock.waitForConnected(300):
        sock.write(message)
        sock.flush()
        sock.waitForBytesWritten(500)
        sock.disconnectFromServer()
        return True
    return False


def quit_running(timeout_s: float = 8.0) -> int:
    """`main.py --quit`: çalışan Fırıldak'ı düzgünce kapatır (kur/güncelle betikleri için)."""
    import time

    from PyQt6.QtCore import QCoreApplication

    _app = QCoreApplication(sys.argv)
    if not send_to_running(b"quit"):
        return 0
    end = time.monotonic() + timeout_s
    while time.monotonic() < end:
        time.sleep(0.25)
        probe = QLocalSocket()
        probe.connectToServer(SERVER_NAME)
        if not probe.waitForConnected(200):
            return 0
        probe.disconnectFromServer()
    return 1


def main() -> int:
    if "--quit" in sys.argv:
        return quit_running()
    setup_logging()
    set_app_user_model_id(f"{APP_NAME}.App")
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_TITLE)
    app.setQuitOnLastWindowClosed(False)

    if send_to_running(b"show"):
        logging.info("Zaten çalışıyor, mevcut örneğe haber verildi.")
        return 0

    from app.config import migrate_legacy
    from app.main_app import FirildakApp

    migrate_legacy()

    core = FirildakApp(app)

    server = QLocalServer()
    QLocalServer.removeServer(SERVER_NAME)
    server.listen(SERVER_NAME)

    def on_conn() -> None:
        c = server.nextPendingConnection()
        if c:
            def on_data() -> None:
                if bytes(c.readAll()).strip() == b"quit":
                    logging.info("Kapatma isteği alındı")
                    core.quit(force=True)
                else:
                    core.open_settings()

            c.readyRead.connect(on_data)

    server.newConnection.connect(on_conn)
    sys.excepthook = lambda t, v, tb: logging.critical("Yakalanmamış hata", exc_info=(t, v, tb))
    logging.info("%s başladı", APP_TITLE)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
