"""Başlat menüsündeki uygulamalardan arayarak seçme penceresi (Alt+Shift → Ekle, Ayarlar → Programlar)."""
from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QAbstractItemView, QDialog, QDialogButtonBox, QFileDialog, QLabel, QLineEdit,
                             QListWidget, QListWidgetItem, QVBoxLayout)

from ..ceviri import _t
from ..eylemler import kisayollar
from .tema import uygulama_simgesi


class ProgramSecici(QDialog):
    """secilenler: [(ad, yol)] — yol bir dosya ya da shell:AppsFolder\\<kimlik> (mağaza uygulaması)."""

    def __init__(self, ust=None, programlar: list[tuple[str, str]] | None = None) -> None:
        super().__init__(ust)
        self.secilenler: list[tuple[str, str]] = []
        self.setWindowTitle(_t("Program ekle"))
        self.setWindowIcon(uygulama_simgesi())
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint)
        self.resize(460, 560)

        duzen = QVBoxLayout(self)
        self.arama = QLineEdit()
        self.arama.setPlaceholderText(_t("Ara… (örn. photoshop)"))
        self.arama.setClearButtonEnabled(True)
        self.arama.textChanged.connect(self._suz)
        duzen.addWidget(self.arama)

        self.liste = QListWidget()
        self.liste.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.liste.itemDoubleClicked.connect(lambda _o: self._tamam())
        duzen.addWidget(self.liste)
        bilgi = QLabel(_t("Başlat menüsündeki uygulamalar. Ctrl ile birden çok seçebilirsiniz."))
        bilgi.setStyleSheet("color: gray;")
        bilgi.setWordWrap(True)
        duzen.addWidget(bilgi)

        dugmeler = QDialogButtonBox()
        self.ekle_dugmesi = dugmeler.addButton(_t("Ekle"), QDialogButtonBox.ButtonRole.AcceptRole)
        gozat = dugmeler.addButton(_t("Dosyadan…"), QDialogButtonBox.ButtonRole.ActionRole)
        dugmeler.addButton(_t("Vazgeç"), QDialogButtonBox.ButtonRole.RejectRole)
        dugmeler.accepted.connect(self._tamam)
        dugmeler.rejected.connect(self.reject)
        gozat.clicked.connect(self._dosyadan)
        duzen.addWidget(dugmeler)

        self._doldur(programlar if programlar is not None else kisayollar.baslat_menusu_programlari())
        self.arama.setFocus()

    def _doldur(self, programlar: list[tuple[str, str]]) -> None:
        from PyQt6.QtCore import QFileInfo
        from PyQt6.QtWidgets import QFileIconProvider

        saglayici = QFileIconProvider()
        for ad, yol in programlar:
            if kisayollar.kayitli_mi(kisayollar.PROGRAMLAR, Path(yol)):
                continue
            oge = QListWidgetItem(ad)
            oge.setData(Qt.ItemDataRole.UserRole, (ad, yol))
            oge.setToolTip(yol)
            if not kisayollar.kabuk_mu(yol):
                oge.setIcon(saglayici.icon(QFileInfo(yol)))
            self.liste.addItem(oge)
        if self.liste.count():
            self.liste.setCurrentRow(0)

    def _suz(self, metin: str) -> None:
        aranan = metin.strip().casefold()
        ilk = None
        for i in range(self.liste.count()):
            oge = self.liste.item(i)
            gizli = bool(aranan) and aranan not in oge.text().casefold()
            oge.setHidden(gizli)
            if not gizli and ilk is None:
                ilk = oge
        if ilk is not None:
            self.liste.setCurrentItem(ilk)

    def keyPressEvent(self, olay) -> None:
        # arama kutusundayken aşağı/yukarı ok listede gezinsin
        if olay.key() in (Qt.Key.Key_Down, Qt.Key.Key_Up) and self.arama.hasFocus():
            self.liste.setFocus()
            self.liste.keyPressEvent(olay)
            return
        super().keyPressEvent(olay)

    def _tamam(self) -> None:
        self.secilenler = [o.data(Qt.ItemDataRole.UserRole) for o in self.liste.selectedItems() if not o.isHidden()]
        if not self.secilenler and self.liste.currentItem() and not self.liste.currentItem().isHidden():
            self.secilenler = [self.liste.currentItem().data(Qt.ItemDataRole.UserRole)]
        if self.secilenler:
            self.accept()

    def _dosyadan(self) -> None:
        dosyalar, _ = QFileDialog.getOpenFileNames(
            self, _t("Eklenecek programlar"), str(Path.home() / "Desktop"),
            _t("Programlar ve kısayollar") + " (*.exe *.lnk *.bat *.cmd *.url *.msc);;" + _t("Tüm dosyalar") + " (*)")
        if dosyalar:
            self.secilenler = [(kisayollar.program_adi(Path(d)), str(Path(d))) for d in dosyalar]
            self.accept()
