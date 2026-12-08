"""README ekran görüntülerini örnek verilerle üretir (gerçek dosya/yol/kişi bilgisi görünmez).

Kullanım:  .venv\\Scripts\\python.exe tools\\ekran_goruntusu.py <tr|en> docs\\ekran
Arayüz değişince yeniden çalıştırın. QT_QPA_PLATFORM=offscreen kullanmayın: yazı tipleri kutucuk çıkar.
"""
import os
import sys
import tempfile
from pathlib import Path

# firildak içe aktarılmadan önce: ayarlar geçici klasöre gitsin, gerçek settings.json okunmasın
os.environ["APPDATA"] = tempfile.mkdtemp(prefix="firildak_ekran_")
KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))

from PIL import Image, ImageDraw  # noqa: E402
from PyQt6.QtCore import QPointF, QRectF, Qt  # noqa: E402
from PyQt6.QtGui import QColor, QLinearGradient, QPainter, QPixmap  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

from firildak.ayarlar import ayarlar  # noqa: E402
from firildak.ceviri import dil_ayarla  # noqa: E402

DIL = sys.argv[1] if len(sys.argv) > 1 else "tr"
CIKTI = Path(sys.argv[2] if len(sys.argv) > 2 else KOK / "docs" / "ekran")
ORNEK = Path(tempfile.mkdtemp(prefix="firildak_ornek_"))


class SahteHizmetler:
    def __getattr__(self, ad):
        return lambda *a, **k: None

    def indirme_klasoru(self):
        return ORNEK


def ornek_verileri_hazirla() -> None:
    """Ekranda görünecek her şey uydurmadır."""
    ayarlar.veri.update({
        "theme": "light",
        "language": DIL,
        "download_dir": r"D:\Downloads\Firildak",
        "ffmpeg_path": r"C:\ffmpeg\bin\ffmpeg.exe",
        "cookies_browser": "",
        "destinations": [
            {"name": "Fotoğraflar" if DIL == "tr" else "Photos", "path": str(ORNEK / "Fotograflar")},
            {"name": "Proje" if DIL == "tr" else "Project", "path": str(ORNEK / "Proje")},
            {"name": "Arşiv 2026" if DIL == "tr" else "Archive 2026", "path": str(ORNEK / "Arsiv")},
        ],
        # Windows'ta herkeste bulunan programlar (kişisel bilgi yok)
        "favorite_programs": [
            {"name": ad_tr if DIL == "tr" else ad_en, "path": rf"C:\Windows\{yol}"}
            for ad_tr, ad_en, yol in (("Not Defteri", "Notepad", r"System32\notepad.exe"),
                                      ("Hesap Makinesi", "Calculator", r"System32\calc.exe"),
                                      ("Komut İstemi", "Command Prompt", r"System32\cmd.exe"),
                                      ("Görev Yöneticisi", "Task Manager", r"System32\Taskmgr.exe"),
                                      ("Gezgin", "Explorer", "explorer.exe"))
        ],
        "favorite_folders": [
            {"name": ad, "path": str(ORNEK / klasor)}
            for ad, klasor in ((("Fotoğraflar" if DIL == "tr" else "Photos"), "Fotograflar"),
                               (("Proje" if DIL == "tr" else "Project"), "Proje"),
                               (("Arşiv 2026" if DIL == "tr" else "Archive 2026"), "Arsiv"),
                               (("İndirilenler" if DIL == "tr" else "Downloads"), "Indirilenler"),
                               (("Faturalar" if DIL == "tr" else "Invoices"), "Faturalar"))
        ],
    })
    for klasor in ("Fotograflar", "Proje", "Arsiv", "Indirilenler", "Faturalar"):
        (ORNEK / klasor).mkdir(exist_ok=True)
    for ad in ("tatil.png", "rapor.pdf", "sunum.pdf", "logo.png"):
        (ORNEK / ad).write_bytes(b"x")
    ornek_resim(ORNEK / "manzara.jpg")


def ornek_resim(yol: Path) -> None:
    """Basit, telifsiz örnek manzara."""
    gen, yuk = 1600, 1000
    resim = Image.new("RGB", (gen, yuk))
    ciz = ImageDraw.Draw(resim)
    for y in range(yuk):
        t = y / yuk
        ciz.line([(0, y), (gen, y)], fill=(int(90 + 120 * t), int(150 + 70 * t), int(230 - 40 * t)))
    ciz.ellipse((1150, 140, 1330, 320), fill=(255, 214, 102))
    ciz.polygon([(0, 760), (420, 380), (780, 760)], fill=(70, 110, 140))
    ciz.polygon([(500, 760), (980, 300), (1450, 760)], fill=(55, 90, 120))
    ciz.polygon([(980, 300), (1080, 395), (880, 395)], fill=(240, 245, 250))
    ciz.rectangle((0, 760, gen, yuk), fill=(96, 160, 90))
    resim.save(yol, quality=90)


def arka_plan(boyut: int) -> QPixmap:
    zemin = QPixmap(boyut, boyut)
    p = QPainter(zemin)
    gecis = QLinearGradient(0, 0, boyut, boyut)
    gecis.setColorAt(0, QColor(214, 226, 240))
    gecis.setColorAt(1, QColor(236, 230, 244))
    p.fillRect(zemin.rect(), gecis)
    p.end()
    return zemin


def menu_goruntusu(baglam, acik: int | None, uzerinde_alt: int, ad: str, ctrl: bool = False,
                   ogeler=None, baslik: str = "") -> None:
    """acik=None: alt halka kapalı, uzerinde_alt ana halkadaki vurgulu dilim olur."""
    from firildak.arayuz.daire_menu import HALKA1, HALKA2, R1_DIS, R2_DIS, DaireMenu
    from firildak.eylemler.menu import menu_kur, tanimla

    boyut = 2 * (R2_DIS if acik is not None else R1_DIS) + 40
    menu = DaireMenu()
    menu.ogeler = ogeler if ogeler is not None else menu_kur(baglam, SahteHizmetler())
    menu.baslik = baslik or tanimla(baglam)
    menu.resize(boyut, boyut)
    menu.merkez = QPointF(boyut / 2, boyut / 2)
    menu.acik_dilim = acik
    menu.uzerinde = (HALKA2, uzerinde_alt) if acik is not None else (HALKA1, uzerinde_alt)
    menu._acilis = menu._alt_acilis = 1.0
    if ctrl:
        menu._ctrl_basili = lambda: True
    zemin = arka_plan(boyut)
    p = QPainter(zemin)
    menu.render(p)
    p.end()
    zemin.save(str(CIKTI / f"{DIL}_{ad}.png"))


def main() -> None:
    dil_ayarla(DIL)
    uygulama = QApplication(sys.argv)
    uygulama.setStyle("Fusion")
    ornek_verileri_hazirla()
    CIKTI.mkdir(parents=True, exist_ok=True)

    from firildak.arayuz.ilerleme import GorevPaneli
    from firildak.arayuz.pencereler import AyarlarPenceresi
    from firildak.arayuz.resim_duzenleyici import ResimDuzenleyici
    from firildak.baglam import BAGLANTI, DOSYALAR, Baglam
    from firildak.ceviri import _t
    from firildak.isler import BASARISIZ, BITTI, CALISIYOR, GorevSonucu, GorevYoneticisi

    # Menüler
    menu_goruntusu(Baglam(tur=DOSYALAR, dosyalar=[ORNEK / "tatil.png"]), 0, 2, "menu_resim")
    menu_goruntusu(Baglam(tur=BAGLANTI, baglanti="https://www.youtube.com/watch?v=dQw4w9WgXcQ"), 1, 1,
                   "menu_link")
    menu_goruntusu(Baglam(tur=DOSYALAR, dosyalar=[ORNEK / "rapor.pdf", ORNEK / "sunum.pdf"]), 6, 0,
                   "menu_gonder")

    # Programlar (Alt+Shift) ve klasörler (Alt+Ctrl)
    from firildak.eylemler import kisayollar

    menu_goruntusu(None, None, 0, "menu_programlar", baslik=_t("Programlar"),
                   ogeler=kisayollar.program_menusu(Baglam(), SahteHizmetler()))
    gezgin = Baglam(pencere=1, kaynak="gezgin", klasor=ORNEK / "Proje")
    menu_goruntusu(None, None, 2, "menu_klasorler", baslik=_t("Klasörler"),
                   ogeler=kisayollar.klasor_menusu(gezgin, SahteHizmetler()))

    # Ayarlar: yalnız Genel ve Programlar sekmeleri (hedef/klasör sekmeleri geçici yolları,
    # yani kullanıcı adını gösterir; program yolları Windows klasöründedir)
    ayar = AyarlarPenceresi()
    ayar.otomatik_baslat.setChecked(True)
    ayar.adjustSize()
    ayar.grab().save(str(CIKTI / f"{DIL}_ayarlar.png"))
    ayar.sekme_ac("programlar")
    ayar.grab().save(str(CIKTI / f"{DIL}_ayarlar_programlar.png"))

    # Kırpma penceresi
    duzenleyici = ResimDuzenleyici([ORNEK / "manzara.jpg"], lambda *a: None)
    duzenleyici.resize(1100, 680)
    duzenleyici.oran.setCurrentIndex(5)  # 16:9
    duzenleyici.gorunum.kirpma_ata(QRectF(300, 150, 1120, 630))
    duzenleyici.grab().save(str(CIKTI / f"{DIL}_kirpma.png"))

    # Görev paneli: örnek görevler (çalıştırılmaz)
    yonetici = GorevYoneticisi()
    panel = GorevPaneli(yonetici)
    panel.goster = lambda: None  # ekranda açılmasın
    ornekler = [
        ("YouTube: " + _t("Video (en iyi)"), CALISIYOR, 0.62,
         "48.2 MB / 77.9 MB · 6.1 MB/s · " + _t("{sure} kaldı", sure="0:05"), None),
        (_t("{bicim} formatına dönüştür", bicim="WEBP"), BITTI, 1.0, "", GorevSonucu(yollar=[ORNEK / "tatil.webp"])),
        (_t("PDF'i sıkıştır"), BITTI, 1.0, "", GorevSonucu(yollar=[ORNEK / "rapor_kucuk.pdf"])),
        (_t("{sayi} öğe → {hedef} ({islem})", sayi=2, hedef="Proje" if DIL == "tr" else "Project",
            islem=_t("taşı")), BITTI, 1.0, "", GorevSonucu(yollar=[ORNEK / "Proje" / "rapor.pdf"])),
        ("MP3 320", BASARISIZ, 0.0, "", None),
    ]
    from firildak.isler import Gorev

    for baslik, durum, ilerleme, durum_metni, sonuc in reversed(ornekler):
        gorev = Gorev(baslik, lambda g: None)
        gorev.durum, gorev.ilerleme, gorev.sonuc = durum, ilerleme, sonuc
        gorev.durum_metni = durum_metni
        if durum == BASARISIZ:
            gorev.hata = _t("ffmpeg hata verdi:")
        panel.gorev_ekle(gorev)
        panel.satirlar[0].cubuk.setValue(int(ilerleme * 1000))
    panel._yeniden_yerlestir()
    zemin = arka_plan(max(panel.width(), panel.height()) + 40).scaled(
        panel.width() + 40, panel.height() + 40, Qt.AspectRatioMode.IgnoreAspectRatio)
    p = QPainter(zemin)
    panel.render(p, panel.rect().topLeft() + QPointF(20, 20).toPoint())
    p.end()
    zemin.save(str(CIKTI / f"{DIL}_isler.png"))
    panel.hide()
    print("yazildi:", CIKTI, DIL)


if __name__ == "__main__":
    main()
