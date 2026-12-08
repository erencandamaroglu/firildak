"""Sık kullanılan programlar (Alt+Shift) ve klasörler (Alt+Ctrl) menüleri."""
from __future__ import annotations

import logging
import os
import threading
from pathlib import Path

from ..ayarlar import ayarlar
from ..ceviri import _t
from .menu import Eylem

log = logging.getLogger(__name__)

# settings.json anahtarları
PROGRAMLAR, KLASORLER = "favorite_programs", "favorite_folders"
EN_COK_ANA_HALKA = 12  # fazlası "Diğer" alt halkasına
EN_COK_ALT_HALKA = 11  # alt halka en çok bu kadar dilim alır (32°)
PROGRAM_UZANTILARI = {".exe", ".lnk", ".bat", ".cmd", ".url", ".appref-ms", ".msc"}


# Mağaza (UWP) uygulamaları dosya değil, "shell:AppsFolder\<uygulama kimliği>" olarak saklanır
KABUK_ONEKI = "shell:AppsFolder\\"


# ------------------------------------------------------------------ kayıtlar
def kabuk_mu(yol) -> bool:
    return str(yol).lower().startswith("shell:")


def _anahtar(yol) -> str:
    if kabuk_mu(yol):
        return str(yol).lower()
    return os.path.normcase(os.path.abspath(str(yol)))


def _var_mi(yol: Path, klasor: bool) -> bool:
    if kabuk_mu(yol):
        return not klasor
    return yol.is_dir() if klasor else yol.exists()


def kayitlar(liste: str, sadece_var_olan: bool = True) -> list[tuple[str, Path]]:
    sonuc = []
    for kayit in ayarlar.al(liste) or []:
        yol = Path(kayit.get("path", ""))
        if not str(kayit.get("path", "")):
            continue
        if not sadece_var_olan or _var_mi(yol, liste == KLASORLER):
            sonuc.append((kayit.get("name") or yol.stem or str(yol), yol))
    return sonuc


def kayitli_mi(liste: str, yol: Path) -> bool:
    anahtar = _anahtar(yol)
    return any(_anahtar(k.get("path", "")) == anahtar for k in ayarlar.al(liste) or [])


def ekle(liste: str, yol: Path, ad: str | None = None) -> bool:
    """Listeye ekler; zaten varsa False döner."""
    if kayitli_mi(liste, yol):
        return False
    yol = Path(str(yol) if kabuk_mu(yol) else os.path.abspath(str(yol)))
    if not ad:
        ad = program_adi(yol) if liste == PROGRAMLAR else (yol.name or str(yol))
    ayarlar.ata(liste, list(ayarlar.al(liste) or []) + [{"name": ad, "path": str(yol)}])
    return True


def kaldir(liste: str, yol: Path) -> bool:
    eski = list(ayarlar.al(liste) or [])
    anahtar = _anahtar(yol)
    kalan = [k for k in eski if _anahtar(k.get("path", "")) != anahtar]
    if len(kalan) == len(eski):
        return False
    ayarlar.ata(liste, kalan)
    return True


# ------------------------------------------------------------------ programlar
def kisayol_hedefi(yol: Path) -> Path | None:
    """.lnk kısayolunun gösterdiği dosya (çözülemezse None)."""
    if yol.suffix.lower() != ".lnk":
        return None
    try:
        import pythoncom
        import win32com.client

        pythoncom.CoInitialize()
        try:
            hedef = win32com.client.Dispatch("WScript.Shell").CreateShortcut(str(yol)).TargetPath
        finally:
            pythoncom.CoUninitialize()
        return Path(hedef) if hedef and Path(hedef).exists() else None
    except Exception:  # noqa: BLE001
        return None


def program_adi(yol: Path) -> str:
    """Programın görünen adı: kısayolda kısayol adı, exe'de dosya açıklaması (örn. 'Google Chrome')."""
    yol = Path(yol)
    if yol.suffix.lower() == ".exe":
        try:
            import win32api

            diller = win32api.GetFileVersionInfo(str(yol), "\\VarFileInfo\\Translation")
            if diller:
                dil, kod = diller[0]
                aciklama = win32api.GetFileVersionInfo(
                    str(yol), f"\\StringFileInfo\\{dil:04x}{kod:04x}\\FileDescription")
                if aciklama and aciklama.strip() and len(aciklama.strip()) <= 40:
                    return aciklama.strip()
        except Exception:  # noqa: BLE001 - sürüm bilgisi olmayan exe
            pass
    return yol.stem or str(yol)


_simge_onbellegi: dict[str, object] = {}


def program_simgesi(yol: Path):
    """Dosyanın Windows simgesi (QIcon); kısayolda hedefin simgesi (ok işareti olmasın)."""
    from PyQt6.QtCore import QFileInfo
    from PyQt6.QtWidgets import QFileIconProvider

    if kabuk_mu(yol):
        return None  # mağaza uygulaması: menüde emoji simge
    anahtar = _anahtar(yol)
    if anahtar not in _simge_onbellegi:
        kaynak = kisayol_hedefi(Path(yol)) or Path(yol)
        _simge_onbellegi[anahtar] = QFileIconProvider().icon(QFileInfo(str(kaynak)))
    return _simge_onbellegi[anahtar]


def program_calistir(yol: Path, yonetici: bool = False) -> None:
    """Programı/dosyayı açar. yonetici=True: yönetici olarak (UAC sorar)."""
    if kabuk_mu(yol):
        os.startfile(str(yol))  # mağaza uygulaması (yönetici olarak açılamaz)
        return
    yol = Path(yol)
    if not yol.exists():
        raise RuntimeError(_t("Bulunamadı:") + f"\n{yol}")
    try:
        os.startfile(str(yol), "runas" if yonetici else "open", cwd=str(yol.parent))
    except OSError as hata:
        if getattr(hata, "winerror", 0) == 1223:  # kullanıcı UAC sorusunu iptal etti
            return
        raise


def baslat_menusu_programlari(klasorler: list[Path] | None = None, magaza: bool = True) -> list[tuple[str, str]]:
    """Başlat menüsündeki uygulamalar: [(ad, yol)] ada göre sıralı.

    Masaüstü uygulamaları Başlat menüsü klasörlerindeki .lnk kısayollarıdır; mağaza uygulamaları
    shell:AppsFolder'dan okunur.
    """
    if klasorler is None:
        klasorler = [Path(os.environ.get(degisken, "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs"
                     for degisken in ("APPDATA", "PROGRAMDATA") if os.environ.get(degisken)]
    atlanacak = ("uninstall", "kaldır", "kaldir", "remove", "readme", "help", "yardım", "website")
    gorulen: set[str] = set()
    sonuc: list[tuple[str, str]] = []
    for klasor in klasorler:
        if not klasor.is_dir():
            continue
        for kisayol in sorted(klasor.rglob("*.lnk")):
            ad = kisayol.stem
            if any(kelime in ad.lower() for kelime in atlanacak) or ad.lower() in gorulen:
                continue
            gorulen.add(ad.lower())
            sonuc.append((ad, str(kisayol)))
    if magaza:
        try:
            import pythoncom
            import win32com.client

            pythoncom.CoInitialize()
            try:
                for oge in win32com.client.Dispatch("Shell.Application").NameSpace("shell:AppsFolder").Items():
                    kimlik, ad = str(oge.Path), str(oge.Name)
                    # yalnız mağaza uygulamaları ("Paket_kimlik!Uygulama"); masaüstü olanlar yukarıda .lnk ile geldi
                    if "!" in kimlik and "\\" not in kimlik and ad and ad.lower() not in gorulen:
                        gorulen.add(ad.lower())
                        sonuc.append((ad, KABUK_ONEKI + kimlik))
            finally:
                pythoncom.CoUninitialize()
        except Exception:  # noqa: BLE001
            log.exception("Mağaza uygulamaları okunamadı")
    return sorted(sonuc, key=lambda kayit: kayit[0].lower())


# ------------------------------------------------------------------ klasörler
def klasoru_ac(klasor: Path, pencere: int = 0, yeni_pencere: bool = False) -> None:
    """Ön plandaki Gezgin penceresini klasöre götürür; Gezgin değilse ya da yeni_pencere ise yeni pencere."""
    from ..araclar import yolu_ac

    klasor = Path(klasor)
    if not klasor.is_dir():
        raise RuntimeError(_t("Klasör bulunamadı:") + f"\n{klasor}")
    if pencere and not yeni_pencere:
        from ..baglam import gezgini_yonlendir

        def yonlendir() -> None:
            if not gezgini_yonlendir(pencere, klasor):
                yolu_ac(klasor)

        threading.Thread(target=yonlendir, name="GezginYonlendir", daemon=True).start()
        return
    yolu_ac(klasor)


# ------------------------------------------------------------------ menüler
def _halkaya_sigdir(ogeler: list[Eylem], sabitler: list[Eylem]) -> list[Eylem]:
    """Ana halka kalabalıklaşmasın: fazla öğeler 'Diğer' alt halkasına."""
    yer = EN_COK_ANA_HALKA - len(sabitler)
    if len(ogeler) > yer:
        ogeler = ogeler[:yer - 1] + [Eylem(_t("Diğer"), "⋯", alt=ogeler[yer - 1:yer - 1 + EN_COK_ALT_HALKA],
                                           ipucu=_t("Diğer kayıtlar"))]
    return ogeler + sabitler


def program_menusu(baglam, hizmet) -> list[Eylem]:
    ogeler: list[Eylem] = []
    for ad, yol in kayitlar(PROGRAMLAR):
        eylem = Eylem(ad, "🚀", aninda=lambda y=yol: program_calistir(y), resim=program_simgesi(yol),
                      ipucu=_t("Aç") + "\n" + _t("Ctrl: yönetici olarak"))
        eylem.ctrl_ile = Eylem(ad, "🛡️", aninda=lambda y=yol: program_calistir(y, yonetici=True),
                               resim=eylem.resim, ipucu=_t("Yönetici olarak aç"))
        ogeler.append(eylem)

    # Gezgin'de dosya seçiliyse onları ekle, değilse dosya seçtir
    secili = [d for d in baglam.dosyalar if d.is_file() and not kayitli_mi(PROGRAMLAR, d)]

    def ekle_secili() -> None:
        for dosya in secili:
            ekle(PROGRAMLAR, dosya)
        hizmet.bildir(_t("Programlar"), _t("{sayi} program eklendi.", sayi=len(secili)))

    def ekle_gozat() -> None:
        secilenler = hizmet.program_sec()
        eklenen = [yol for ad, yol in secilenler if ekle(PROGRAMLAR, Path(yol), ad)]
        if eklenen:
            hizmet.bildir(_t("Programlar"), _t("{sayi} program eklendi.", sayi=len(eklenen)))

    sabitler = []
    if secili:
        etiket = secili[0].stem if len(secili) == 1 else _t("{sayi} dosya", sayi=len(secili))
        sabitler.append(Eylem(_t("Ekle:") + "\n" + etiket, "➕", aninda=ekle_secili,
                              ipucu=_t("Seçili dosyaları\nprogramlara ekle")))
    else:
        sabitler.append(Eylem(_t("Ekle…"), "➕", aninda=ekle_gozat, ipucu=_t("Başlat menüsünden\nya da dosyadan seç")))
    sabitler.append(Eylem(_t("Düzenle"), "⚙️", aninda=lambda: hizmet.ayarlari_ac("programlar"),
                          ipucu=_t("Sil, yeniden adlandır,\nsırala")))
    return _halkaya_sigdir(ogeler, sabitler)


def klasor_menusu(baglam, hizmet) -> list[Eylem]:
    gezginde = baglam.kaynak == "gezgin" and bool(baglam.pencere)
    ogeler: list[Eylem] = []
    for ad, yol in kayitlar(KLASORLER):
        acik = baglam.klasor is not None and _anahtar(baglam.klasor) == _anahtar(yol)
        if gezginde:
            eylem = Eylem(ad, "📂" if acik else "📁",
                          aninda=lambda y=yol: klasoru_ac(y, baglam.pencere),
                          ipucu=_t("Bu pencerede aç") + "\n" + _t("Ctrl: yeni pencere"))
            eylem.ctrl_ile = Eylem(ad, "🗗", aninda=lambda y=yol: klasoru_ac(y, yeni_pencere=True),
                                   ipucu=_t("Yeni pencerede aç"))
        else:
            eylem = Eylem(ad, "📁", aninda=lambda y=yol: klasoru_ac(y), ipucu=_t("Gezgin'de aç"))
        ogeler.append(eylem)

    # Eklenecek klasör: Gezgin'de seçili klasörler, yoksa o an açık klasör
    secili = [d for d in baglam.dosyalar if d.is_dir() and not kayitli_mi(KLASORLER, d)]
    if not secili and baglam.klasor is not None and not baglam.dosyalar \
            and not kayitli_mi(KLASORLER, baglam.klasor):
        secili = [baglam.klasor]

    def ekle_secili() -> None:
        for klasor in secili:
            ekle(KLASORLER, klasor)
        hizmet.bildir(_t("Klasörler"), "\n".join(str(k) for k in secili[:5]))

    def ekle_gozat() -> None:
        klasor = hizmet.klasor_sec(_t("Sık kullanılanlara eklenecek klasör"))
        if klasor:
            if ekle(KLASORLER, klasor):
                hizmet.bildir(_t("Klasörler"), str(klasor))
            else:
                hizmet.bildir(_t("Zaten ekli"), str(klasor))

    sabitler = []
    if secili:
        etiket = (secili[0].name or str(secili[0])) if len(secili) == 1 else _t("{sayi} klasör", sayi=len(secili))
        sabitler.append(Eylem(_t("Ekle:") + "\n" + etiket, "➕", aninda=ekle_secili,
                              ipucu=_t("Sık kullanılanlara\nekle")))
    else:
        sabitler.append(Eylem(_t("Ekle…"), "➕", aninda=ekle_gozat, ipucu=_t("Klasör seç")))
    if baglam.klasor is not None and kayitli_mi(KLASORLER, baglam.klasor) and not baglam.dosyalar:
        def cikar() -> None:
            kaldir(KLASORLER, baglam.klasor)
            hizmet.bildir(_t("Klasörler"), _t("Çıkarıldı:") + f"\n{baglam.klasor}")

        sabitler.append(Eylem(_t("Çıkar"), "✖️", aninda=cikar, ipucu=_t("Açık klasörü\nlisteden çıkar")))
    sabitler.append(Eylem(_t("Düzenle"), "⚙️", aninda=lambda: hizmet.ayarlari_ac("klasorler"),
                          ipucu=_t("Sil, yeniden adlandır,\nsırala")))
    return _halkaya_sigdir(ogeler, sabitler)
