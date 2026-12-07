"""Arka plan görevleri: QThreadPool, ilerleme, iptal."""
from __future__ import annotations

import logging
import time
import traceback
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from PyQt6.QtCore import QObject, QRunnable, QThreadPool, pyqtSignal

from .ceviri import _t

log = logging.getLogger(__name__)

# Görev durumları
SIRADA, CALISIYOR, BITTI, BASARISIZ, IPTAL = "sirada", "calisiyor", "bitti", "basarisiz", "iptal"


class Iptal(Exception):
    pass


@dataclass
class GorevSonucu:
    yollar: list[Path] = field(default_factory=list)
    pano: str | None = None  # panoya kopyalanacak metin
    mesaj: str | None = None


class Gorev(QObject):
    ilerleme_degisti = pyqtSignal(float)  # 0..1, <0 belirsiz
    durum_degisti = pyqtSignal(str)
    bitti = pyqtSignal(object)  # GorevSonucu
    basarisiz = pyqtSignal(str)
    iptal_edildi = pyqtSignal()

    def __init__(self, baslik: str, islev: Callable[["Gorev"], GorevSonucu | list | str | None]) -> None:
        super().__init__()
        self.baslik = baslik
        self.islev = islev
        self.iptal_istendi = False
        self.durum = SIRADA
        self.ilerleme = -1.0
        self.durum_metni = _t("Sırada")
        self.sonuc: GorevSonucu | None = None
        self.hata = ""
        self.baslama = 0.0

    # ---- işçi iş parçacığından çağrılır
    def ilerleme_ata(self, deger: float) -> None:
        if self.iptal_istendi:
            raise Iptal()
        self.ilerleme = max(0.0, min(1.0, deger))
        self.ilerleme_degisti.emit(self.ilerleme)

    def durum_ata(self, metin: str) -> None:
        self.durum_metni = metin
        self.durum_degisti.emit(metin)

    def denetle(self) -> None:
        """İptal istendiyse Iptal fırlatır; uzun döngülerde sık çağrılmalı."""
        if self.iptal_istendi:
            raise Iptal()

    def iptal_et(self) -> None:
        self.iptal_istendi = True


class _Calistirici(QRunnable):
    def __init__(self, gorev: Gorev) -> None:
        super().__init__()
        self.gorev = gorev
        self.setAutoDelete(True)

    def run(self) -> None:
        gorev = self.gorev
        if gorev.iptal_istendi:
            gorev.durum = IPTAL
            gorev.iptal_edildi.emit()
            return
        gorev.durum = CALISIYOR
        gorev.baslama = time.monotonic()
        gorev.durum_ata(_t("Çalışıyor…"))
        try:
            ham = gorev.islev(gorev)
            if isinstance(ham, GorevSonucu):
                sonuc = ham
            elif isinstance(ham, (list, tuple)):
                sonuc = GorevSonucu(yollar=[Path(y) for y in ham])
            elif isinstance(ham, (str, Path)) and Path(ham).exists():
                sonuc = GorevSonucu(yollar=[Path(ham)])
            elif isinstance(ham, str):
                sonuc = GorevSonucu(mesaj=ham)
            else:
                sonuc = GorevSonucu()
            gorev.sonuc = sonuc
            gorev.durum = BITTI
            gorev.ilerleme = 1.0
            gorev.bitti.emit(sonuc)
        except Iptal:
            gorev.durum = IPTAL
            gorev.iptal_edildi.emit()
        except Exception as hata:  # noqa: BLE001
            log.error("Görev başarısız: %s\n%s", gorev.baslik, traceback.format_exc())
            gorev.durum = BASARISIZ
            gorev.hata = str(hata) or hata.__class__.__name__
            gorev.basarisiz.emit(gorev.hata)


class GorevYoneticisi(QObject):
    gorev_eklendi = pyqtSignal(object)
    gorev_bitti = pyqtSignal(object)  # Gorev (başarılı ya da değil)

    def __init__(self) -> None:
        super().__init__()
        self.havuz = QThreadPool()
        self.havuz.setMaxThreadCount(3)
        self.gorevler: list[Gorev] = []

    def baslat(self, baslik: str, islev: Callable[[Gorev], object]) -> Gorev:
        gorev = Gorev(baslik, islev)
        gorev.bitti.connect(lambda _s, g=gorev: self.gorev_bitti.emit(g))
        gorev.basarisiz.connect(lambda _h, g=gorev: self.gorev_bitti.emit(g))
        gorev.iptal_edildi.connect(lambda g=gorev: self.gorev_bitti.emit(g))
        self.gorevler.insert(0, gorev)
        del self.gorevler[50:]
        self.gorev_eklendi.emit(gorev)
        self.havuz.start(_Calistirici(gorev))
        return gorev

    def etkinler(self) -> list[Gorev]:
        return [g for g in self.gorevler if g.durum in (SIRADA, CALISIYOR)]

    def hepsini_iptal_et(self) -> None:
        for gorev in self.etkinler():
            gorev.iptal_et()


def dosya_basina(dosyalar: list[Path],
                 islev: Callable[[Path, Gorev, Callable[[float], None]], Path | list | None]):
    """Her dosya için islev(kaynak, gorev, ilerleme) çalıştıran ve toplam ilerlemeyi hesaplayan görev üretir."""

    def calis(gorev: Gorev) -> GorevSonucu:
        ciktilar: list[Path] = []
        hatalar: list[str] = []
        adet = len(dosyalar)
        for i, kaynak in enumerate(dosyalar):
            gorev.denetle()
            if adet > 1:
                gorev.durum_ata(f"{i + 1}/{adet}: {kaynak.name}")
            else:
                gorev.durum_ata(kaynak.name)

            def alt_ilerleme(oran: float, i=i) -> None:
                gorev.ilerleme_ata((i + max(0.0, min(1.0, oran))) / adet)

            alt_ilerleme(0)
            try:
                sonuc = islev(kaynak, gorev, alt_ilerleme)
            except Iptal:
                raise
            except Exception as hata:  # noqa: BLE001
                if adet == 1:
                    raise
                log.exception("Dosya işlenemedi: %s", kaynak)
                hatalar.append(f"{kaynak.name}: {hata}")
                continue
            if isinstance(sonuc, (list, tuple)):
                ciktilar.extend(Path(y) for y in sonuc)
            elif sonuc:
                ciktilar.append(Path(sonuc))
            alt_ilerleme(1)
        mesaj = None
        if hatalar:
            mesaj = _t("{sayi} dosya başarısız:", sayi=len(hatalar)) + "\n" + "\n".join(hatalar[:5])
            if not ciktilar:
                raise RuntimeError(mesaj)
        return GorevSonucu(yollar=ciktilar, mesaj=mesaj)

    return calis
