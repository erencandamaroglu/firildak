"""ffmpeg/ffprobe çalıştırma, ilerleme takibi."""
from __future__ import annotations

import json
import subprocess
import threading
from collections import deque
from pathlib import Path
from typing import Callable

from ..araclar import calistir, ffmpeg_gerekli, ffprobe_yolu, surec_ac
from ..ceviri import _t
from ..isler import Gorev, Iptal


def incele(kaynak: Path) -> dict:
    """ffprobe çıktısı (format + akışlar); ffprobe yoksa boş sözlük."""
    exe = ffprobe_yolu()
    if not exe:
        return {}
    sonuc = calistir([exe, "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(kaynak)])
    try:
        return json.loads(sonuc.stdout.decode("utf-8", "replace") or "{}")
    except json.JSONDecodeError:
        return {}


def sure(bilgi: dict) -> float:
    try:
        return float(bilgi.get("format", {}).get("duration") or 0)
    except (TypeError, ValueError):
        return 0.0


def kodekler(bilgi: dict) -> tuple[str, str]:
    """(video kodeği, ses kodeği); kapak resmi akışı sayılmaz."""
    video = ses = ""
    for akis in bilgi.get("streams", []):
        if akis.get("codec_type") == "video" and not video and not akis.get("disposition", {}).get("attached_pic"):
            video = akis.get("codec_name", "")
        elif akis.get("codec_type") == "audio" and not ses:
            ses = akis.get("codec_name", "")
    return video, ses


def ffmpeg_calistir(
    kaynak: Path,
    cikti: Path,
    cikti_ayarlari: list[str],
    gorev: Gorev,
    ilerleme: Callable[[float], None],
    giris_ayarlari: list[str] | None = None,
    toplam_sure: float | None = None,
) -> Path:
    """ffmpeg'i çalıştırır; hata/iptal durumunda yarım çıktıyı siler."""
    exe = ffmpeg_gerekli()
    if toplam_sure is None:
        toplam_sure = sure(incele(kaynak))
    komut = [exe, "-hide_banner", "-nostdin", "-y", *(giris_ayarlari or []), "-i", str(kaynak),
             *cikti_ayarlari, "-progress", "pipe:1", "-nostats", str(cikti)]
    surec = surec_ac(komut, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    son_satirlar: deque[str] = deque(maxlen=15)

    def hata_akisini_oku() -> None:
        assert surec.stderr
        for satir in iter(surec.stderr.readline, b""):
            son_satirlar.append(satir.decode("utf-8", "replace").rstrip())

    okuyucu = threading.Thread(target=hata_akisini_oku, daemon=True)
    okuyucu.start()
    try:
        assert surec.stdout
        for ham in iter(surec.stdout.readline, b""):
            if gorev.iptal_istendi:
                raise Iptal()
            satir = ham.decode("ascii", "ignore").strip()
            if satir.startswith("out_time_us=") and toplam_sure > 0:
                try:
                    mikrosaniye = int(satir.split("=", 1)[1])
                    ilerleme(mikrosaniye / 1e6 / toplam_sure)
                except ValueError:
                    pass
        surec.wait()
    except BaseException:
        surec.kill()
        surec.wait()
        cikti.unlink(missing_ok=True)
        raise
    okuyucu.join(1)
    if surec.returncode != 0:
        cikti.unlink(missing_ok=True)
        mesaj = "\n".join(s for s in son_satirlar if s)[-600:]
        raise RuntimeError(_t("ffmpeg hata verdi:") + "\n" + mesaj)
    return cikti


# çıktı uzantısına göre ses kodlayıcı ayarları
SES_KODEKLERI: dict[str, list[str]] = {
    ".mp3": ["-c:a", "libmp3lame", "-b:a", "320k"],
    ".wav": ["-c:a", "pcm_s16le"],
    ".flac": ["-c:a", "flac"],
    ".ogg": ["-c:a", "libvorbis", "-q:a", "6"],
    ".m4a": ["-c:a", "aac", "-b:a", "256k"],
    ".aac": ["-c:a", "aac", "-b:a", "256k", "-f", "adts"],
    ".opus": ["-c:a", "libopus", "-b:a", "160k"],
    ".m4r": ["-c:a", "aac", "-b:a", "256k", "-f", "ipod"],
    ".wma": ["-c:a", "wmav2", "-b:a", "192k"],
    ".aiff": ["-c:a", "pcm_s16be"],
    ".aif": ["-c:a", "pcm_s16be"],
}


def ses_kodek_ayarlari(uzanti: str) -> list[str]:
    return list(SES_KODEKLERI.get(uzanti.lower(), ["-c:a", "libmp3lame", "-b:a", "320k"]))
