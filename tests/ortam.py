"""Test ortamı: firildak içe aktarılmadan önce APPDATA geçici klasöre yönlendirilir.

Böylece testler kullanıcının gerçek %APPDATA%\\Firildak\\settings.json dosyasına asla yazmaz.
Her test modülü ilk satırda `import ortam` yapar.
"""
import atexit
import logging
import os
import shutil
import sys
import tempfile
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
if str(KOK) not in sys.path:
    sys.path.insert(0, str(KOK))

if "firildak.ayarlar" in sys.modules:
    raise RuntimeError("ortam, firildak'tan önce içe aktarılmalı")

GECICI_APPDATA = tempfile.mkdtemp(prefix="firildak_test_")
os.environ["APPDATA"] = GECICI_APPDATA
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
atexit.register(shutil.rmtree, GECICI_APPDATA, True)
logging.disable(logging.CRITICAL)  # beklenen hata günlükleri test çıktısını kirletmesin

_qt_uygulamasi = None


def qt_uygulamasi():
    """Testler için tek QApplication."""
    global _qt_uygulamasi
    from PyQt6.QtWidgets import QApplication

    _qt_uygulamasi = QApplication.instance() or QApplication([])
    return _qt_uygulamasi
