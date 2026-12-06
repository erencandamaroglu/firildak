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


def already_running() -> bool:
    sock = QLocalSocket()
    sock.connectToServer(SERVER_NAME)
    if sock.waitForConnected(300):
        sock.write(b"show")
        sock.flush()
        sock.waitForBytesWritten(300)
        sock.disconnectFromServer()
        return True
    return False


def main() -> int:
    setup_logging()
    set_app_user_model_id(f"{APP_NAME}.App")
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_TITLE)
    app.setQuitOnLastWindowClosed(False)

    if already_running():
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
            c.readyRead.connect(lambda: (c.readAll(), core.open_settings()))

    server.newConnection.connect(on_conn)
    sys.excepthook = lambda t, v, tb: logging.critical("Yakalanmamış hata", exc_info=(t, v, tb))
    logging.info("%s başladı", APP_TITLE)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
