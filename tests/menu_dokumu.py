"""Örnek bağlamlar için menü ağacının dökümü (test_menu.py ve referans güncellemesi için).

Referansı bilerek güncellemek için (menü yapısı değiştiyse):
    .venv\\Scripts\\python.exe tests\\menu_dokumu.py
"""
import ortam  # noqa: F401  (APPDATA'yı yönlendirir)

import json
import sys
import tempfile
from pathlib import Path

REFERANS = Path(__file__).resolve().parent / "veri" / "menu_referans.json"

DOSYA_ADLARI = ("resim.png", "a.jpg", "b.jpg", "muzik.mp3", "ses.wav", "film.mp4", "belge.pdf",
                "ikinci.pdf", "arsiv.zip", "notlar.txt")
KLASOR_ADLARI = ("Klasor", "Hedef1", "Hedef2")


class SahteHizmetler:
    """Menü kurulurken çağrılmayan hizmetler; yalnızca adları gerekir."""

    def __init__(self, klasor: Path) -> None:
        self.klasor = klasor

    def __getattr__(self, ad):
        return lambda *a, **k: None

    def indirme_klasoru(self) -> Path:
        return self.klasor


def _dok(eylem) -> dict:
    sonuc = {"etiket": eylem.etiket, "simge": eylem.simge, "ipucu": eylem.ipucu, "baslik": eylem.baslik,
             "is": eylem.islem is not None, "aninda": eylem.aninda is not None}
    if eylem.ctrl_ile is not None:
        sonuc["ctrl"] = _dok(eylem.ctrl_ile)
    if eylem.alt:
        sonuc["alt"] = [_dok(a) for a in eylem.alt]
    return sonuc


def _baglamlar(klasor: Path) -> dict:
    from firildak.baglam import BAGLANTI, DOSYALAR, METIN, PANO_RESMI, YOK, Baglam

    def d(*adlar):
        return Baglam(tur=DOSYALAR, dosyalar=[klasor / ad for ad in adlar])

    return {
        "png": d("resim.png"),
        "iki_jpg": d("a.jpg", "b.jpg"),
        "mp3": d("muzik.mp3"),
        "wav": d("ses.wav"),
        "mp4": d("film.mp4"),
        "pdf": d("belge.pdf"),
        "iki_pdf": d("belge.pdf", "ikinci.pdf"),
        "zip": d("arsiv.zip"),
        "klasor": d("Klasor"),
        "hedef_klasor": d("Hedef1"),
        "karisik": d("resim.png", "notlar.txt"),
        "youtube_liste": Baglam(tur=BAGLANTI, baglanti="https://www.youtube.com/watch?v=abc&list=PL1"),
        "instagram": Baglam(tur=BAGLANTI, baglanti="https://www.instagram.com/p/xyz/"),
        "metin": Baglam(tur=METIN, metin="Merhaba dünya"),
        "pano_resim": Baglam(tur=PANO_RESMI),
        "bos": Baglam(tur=YOK),
    }


def menu_dokumu() -> dict:
    """Tüm örnek bağlamların {ad: {aciklama, menu}} dökümü. Ayarlar dosyaya yazılmaz."""
    from firildak.ayarlar import ayarlar
    from firildak.eylemler.menu import menu_kur, tanimla

    ortam.qt_uygulamasi()
    eski = dict(ayarlar.veri)
    with tempfile.TemporaryDirectory() as gecici:
        klasor = Path(gecici)
        for ad in DOSYA_ADLARI:
            (klasor / ad).write_bytes(b"x")
        for ad in KLASOR_ADLARI:
            (klasor / ad).mkdir()
        hizmet = SahteHizmetler(klasor)
        sonuc = {}
        try:
            ayarlar.veri["send_default"] = "move"
            for ad, baglam in _baglamlar(klasor).items():
                ayarlar.veri["destinations"] = []
                if ad == "hedef_klasor":
                    ayarlar.veri["destinations"] = [{"name": "Hedef1", "path": str(klasor / "Hedef1")},
                                                    {"name": "İkinci", "path": str(klasor / "Hedef2")}]
                sonuc[ad] = {"aciklama": tanimla(baglam), "menu": [_dok(e) for e in menu_kur(baglam, hizmet)]}
        finally:
            ayarlar.veri.clear()
            ayarlar.veri.update(eski)
    return sonuc


if __name__ == "__main__":
    from firildak.ceviri import dil_ayarla

    dil_ayarla(sys.argv[1] if len(sys.argv) > 1 else "tr")
    hedef = Path(sys.argv[2]) if len(sys.argv) > 2 else REFERANS
    hedef.parent.mkdir(parents=True, exist_ok=True)
    hedef.write_text(json.dumps(menu_dokumu(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("yazildi:", hedef)
