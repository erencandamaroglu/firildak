"""Panodaki metin ve resim için işlemler."""
from __future__ import annotations

import re

from ..ceviri import _t
from .menu import Eylem

_TR_BUYUK = str.maketrans({"i": "İ", "ı": "I"})
_TR_KUCUK = str.maketrans({"I": "ı", "İ": "i"})


def tr_buyuk(metin: str) -> str:
    return metin.translate(_TR_BUYUK).upper()


def tr_kucuk(metin: str) -> str:
    return metin.translate(_TR_KUCUK).lower()


def tr_bas_harf(metin: str) -> str:
    return re.sub(r"\w+", lambda m: tr_buyuk(m.group(0)[0]) + tr_kucuk(m.group(0)[1:]), metin)


def cumle_duzeni(metin: str) -> str:
    metin = tr_kucuk(metin)
    return re.sub(r"(^\s*\w|[.!?]\s+\w)", lambda m: tr_buyuk(m.group(0)), metin)


def bosluk_temizle(metin: str) -> str:
    satirlar = [re.sub(r"[ \t ]+", " ", satir).strip() for satir in metin.splitlines()]
    sonuc = "\n".join(satirlar)
    return re.sub(r"\n{3,}", "\n\n", sonuc).strip()


def tek_satir(metin: str) -> str:
    return re.sub(r"\s+", " ", metin).strip()


def slug_yap(metin: str) -> str:
    tablo = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
    metin = metin.translate(tablo).lower()
    metin = re.sub(r"[^a-z0-9]+", "-", metin)
    return metin.strip("-")


def istatistik(metin: str) -> str:
    kelime = len(re.findall(r"\w+", metin))
    satir = metin.count("\n") + 1
    return _t("{karakter} karakter · {bosluksuz} boşluksuz · {kelime} kelime · {satir} satır",
              karakter=len(metin), bosluksuz=len(metin.replace(" ", "")), kelime=kelime, satir=satir)


def kur(baglam, hizmet) -> list[Eylem]:
    metin = baglam.metin

    def uygula(islev, aciklama):
        def calis():
            hizmet.panoya_yaz(islev(metin))
            hizmet.bildir(aciklama, _t("Sonuç panoya kopyalandı. Ctrl+V ile yapıştırabilirsiniz."))
        return calis

    harf = [
        Eylem(_t("BÜYÜK"), aninda=uygula(tr_buyuk, _t("BÜYÜK HARF"))),
        Eylem(_t("küçük"), aninda=uygula(tr_kucuk, _t("küçük harf"))),
        Eylem(_t("Baş Harf"), aninda=uygula(tr_bas_harf, _t("Baş Harfler Büyük"))),
        Eylem(_t("Cümle"), aninda=uygula(cumle_duzeni, _t("Cümle düzeni"))),
    ]
    temizle = [
        Eylem(_t("Boşluk\ntemizle"), aninda=uygula(bosluk_temizle, _t("Boşluklar temizlendi"))),
        Eylem(_t("Tek satır"), aninda=uygula(tek_satir, _t("Tek satıra indirildi"))),
        Eylem("slug", aninda=uygula(slug_yap, _t("URL dostu metin"))),
    ]
    return [
        Eylem(_t("Harf"), "🔠", alt=harf, ipucu=_t("Büyük/küçük harf")),
        Eylem(_t("Temizle"), "🧹", alt=temizle, ipucu=_t("Metni düzenle")),
        Eylem(_t("QR kod"), "🔳", aninda=lambda: hizmet.qr_goster(metin), ipucu=_t("Metnin QR kodu")),
        Eylem(_t("Say"), "🔢", aninda=lambda: hizmet.bildir(_t("Metin istatistiği"), istatistik(metin)),
              ipucu=_t("Karakter / kelime say")),
    ]


def pano_resmi_kur(baglam, hizmet) -> list[Eylem]:
    return [
        Eylem(_t("PNG kaydet"), "💾", aninda=lambda: hizmet.pano_resmini_kaydet("png"),
              ipucu=_t("Panodaki resmi kaydet")),
        Eylem(_t("JPG kaydet"), "🖼️", aninda=lambda: hizmet.pano_resmini_kaydet("jpg"),
              ipucu=_t("Panodaki resmi kaydet")),
    ]
