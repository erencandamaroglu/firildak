"""Fırıldak: dosya seçip ya da link kopyalayıp sol Alt'a basınca açılan dairesel menü."""
from __future__ import annotations

import getpass
import logging
import sys
import time
from logging.handlers import RotatingFileHandler

from PyQt6.QtNetwork import QLocalServer, QLocalSocket
from PyQt6.QtWidgets import QApplication

from firildak import UYGULAMA_ADI, UYGULAMA_BASLIGI
from firildak.ayarlar import APPDATA_KLASORU, LOG_DOSYASI
from firildak.sistem import uygulama_kimligi_ata

SUNUCU_ADI = f"{UYGULAMA_ADI}-{getpass.getuser()}"
EKLE_ONEKI = b"ekle\t"  # çalışan örneğe: programlara/klasörlere eklenecek yol


def eklenecek_yol(argumanlar: list[str]) -> str:
    """`--ekle <yol>` argümanı (yoksa boş)."""
    if "--ekle" in argumanlar:
        sira = argumanlar.index("--ekle") + 1
        if sira < len(argumanlar):
            # "C:\" gibi sürücü köklerinde sondaki \ tırnağı kaçırır: argüman C:" olarak gelir
            yol = argumanlar[sira].strip().rstrip('"')
            if len(yol) == 2 and yol[1] == ":":
                yol += "\\"
            return yol
    return ""


def gunlugu_kur() -> None:
    APPDATA_KLASORU.mkdir(parents=True, exist_ok=True)
    isleyiciler: list[logging.Handler] = [RotatingFileHandler(LOG_DOSYASI, maxBytes=1_000_000, backupCount=2,
                                                              encoding="utf-8")]
    if sys.stderr is not None:  # pythonw/exe'de stderr yok
        isleyiciler.append(logging.StreamHandler())
    logging.basicConfig(level=logging.INFO, handlers=isleyiciler,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")


def calisan_var_mi(bekleme_ms: int = 200) -> bool:
    soket = QLocalSocket()
    soket.connectToServer(SUNUCU_ADI)
    if soket.waitForConnected(bekleme_ms):
        soket.disconnectFromServer()
        return True
    return False


def calisana_gonder(mesaj: bytes) -> bool:
    """Çalışan örneğe mesaj gönderir; çalışan örnek yoksa False döner."""
    soket = QLocalSocket()
    soket.connectToServer(SUNUCU_ADI)
    if soket.waitForConnected(300):
        soket.write(mesaj)
        soket.flush()
        soket.waitForBytesWritten(500)
        soket.disconnectFromServer()
        return True
    return False


def calisani_bekle(sure_sn: float) -> bool:
    """Çalışan örnek kapanana kadar bekler; süre içinde kapanırsa True."""
    bitis = time.monotonic() + sure_sn
    while time.monotonic() < bitis:
        if not calisan_var_mi():
            return True
        time.sleep(0.25)
    return False


def calisani_kapat(sure_sn: float = 8.0) -> int:
    """`main.py --quit`: çalışan Fırıldak'ı düzgünce kapatır (kurulum/güncelleme betikleri için)."""
    from PyQt6.QtCore import QCoreApplication

    _uygulama = QCoreApplication(sys.argv)
    if not calisana_gonder(b"quit"):
        return 0
    return 0 if calisani_bekle(sure_sn) else 1


def main() -> int:
    if "--quit" in sys.argv:
        return calisani_kapat()
    gunlugu_kur()
    uygulama_kimligi_ata(f"{UYGULAMA_ADI}.App")

    from firildak.ayarlar import ayarlar
    from firildak.ceviri import dil_ayarla

    dil_ayarla(ayarlar.al("language") or "")

    uygulama = QApplication(sys.argv)
    uygulama.setApplicationName(UYGULAMA_ADI)
    uygulama.setApplicationDisplayName(UYGULAMA_BASLIGI)
    uygulama.setQuitOnLastWindowClosed(False)

    if "--yeniden" in sys.argv:  # dil değişikliği: eski örneğin kapanmasını bekle
        calisani_bekle(10)
    eklenecek = eklenecek_yol(sys.argv)  # Gezgin sağ tık → "Fırıldak'a ekle"
    mesaj = EKLE_ONEKI + eklenecek.encode("utf-8") if eklenecek else b"show"
    if calisana_gonder(mesaj):
        logging.info("Zaten çalışıyor, mevcut örneğe haber verildi.")
        return 0

    # GIL daha sık el değiştirsin: arka planda iş (indirme, dönüştürme) varken klavye kancası beklemesin
    sys.setswitchinterval(0.001)
    from firildak.ana_uygulama import FirildakUygulamasi
    from firildak.ayarlar import eski_surumu_tasi

    eski_surumu_tasi()

    cekirdek = FirildakUygulamasi(uygulama)

    sunucu = QLocalServer()
    QLocalServer.removeServer(SUNUCU_ADI)
    sunucu.listen(SUNUCU_ADI)

    def baglanti_geldi() -> None:
        baglanti = sunucu.nextPendingConnection()
        if baglanti:
            def veri_geldi() -> None:
                veri = bytes(baglanti.readAll()).strip()
                if veri == b"quit":
                    logging.info("Kapatma isteği alındı")
                    cekirdek.cikis(zorla=True)
                elif veri.startswith(EKLE_ONEKI):
                    cekirdek.kabuktan_ekle(veri[len(EKLE_ONEKI):].decode("utf-8", "replace"))
                else:
                    cekirdek.ayarlari_ac()

            baglanti.readyRead.connect(veri_geldi)

    sunucu.newConnection.connect(baglanti_geldi)
    if eklenecek:  # Fırıldak kapalıyken sağ tıktan açıldı
        cekirdek.kabuktan_ekle(eklenecek)
    sys.excepthook = lambda t, d, iz: logging.critical("Yakalanmamış hata", exc_info=(t, d, iz))
    logging.info("%s başladı", UYGULAMA_BASLIGI)
    return uygulama.exec()


if __name__ == "__main__":
    sys.exit(main())
