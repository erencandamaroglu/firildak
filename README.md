# Fırıldak

Windows'ta arka planda çalışır. Bir dosya seçip ya da bir link kopyalayıp **sol Alt'a bir kez basınca** imlecin olduğu yerde dairesel bir menü açılır.

![Fırıldak menüsü: bir PNG seçiliyken Dönüştür alt menüsü](docs/menu.png)

| Ne seçili / kopyalı | Menü |
|---|---|
| Resim (PNG, JPG, WEBP, HEIC, AVIF…) | Dönüştür, boyutlandır, sıkıştır, döndür/çevir, siyah-beyaz, EXIF temizle, PDF yap |
| Ses (MP3, WAV, FLAC, M4A…) | Dönüştür (MP3 320/192/128, WAV, FLAC, M4A, OGG, OPUS, AAC), ses seviyesi eşitle, zil sesi, hızlandır/yavaşlat |
| Video (MP4, MKV, MOV, WEBM…) | Dönüştür (mümkünse yeniden kodlamadan), sesi çıkar, GIF yap, sıkıştır (1080p/720p/480p), kare al, sesi kaldır |
| PDF | Birleştir, resme çevir, sayfalara ayır, sıkıştır, metni çıkar |
| Her dosya / klasör | Yolu/adı kopyala, ZIP'le, ZIP'ten çıkar, SHA-256, boyut |
| YouTube, Instagram, Facebook, TikTok, X… linki | Video indir (en iyi/1080p/720p/480p/uyumlu MP4), MP3/M4A, kapak resmi, çalma listesi, QR kod, takip parametrelerini temizle |
| Panoda metin | BÜYÜK/küçük/Baş Harf (Türkçe i/ı doğru), boşluk temizle, slug, QR kod, karakter/kelime sayısı |
| Panoda resim (ekran görüntüsü) | PNG/JPG olarak kaydet |

Çıktılar kaynak dosyanın yanına yazılır. Aynı adda dosya varsa `ad (1).uzanti` olur, hiçbir dosyanın üzerine yazılmaz. İndirmeler `İndirilenler\Firildak` klasörüne gider.

## Menü kullanımı
- Fareyle bir dilimin üzerine gelince alt menü (dış halka) açılır, tıklayınca işlem başlar.
- `1`–`9` tuşları dilim seçer, `Esc` kapatır, `Backspace` veya sağ tık alt menüyü kapatır.
- Alt+Tab, Alt+F4, AltGr (`@`, `€`) gibi kombinasyonlar normal çalışır. Sadece sol Alt'a tek başına kısa basış menüyü açar.
- Tam ekran uygulamalarda (oyun, tam ekran video) menü açılmaz. Bu davranış ayarlardan kapatılabilir.

## Çalıştırma
```
pip install -r requirements.txt
python main.py          # veya konsolsuz: pythonw main.py
```
ffmpeg gereklidir. PATH'te olmalı ya da Ayarlar'dan `ffmpeg.exe` seçilmelidir.

YouTube'da tüm kalitelerin gelmesi için bir JavaScript çalışma ortamı önerilir: `winget install DenoLand.Deno`. Bulunursa otomatik kullanılır.

Instagram ve Facebook'ta giriş gerektiren içerikler için Ayarlar → **Çerezleri tarayıcıdan al** kısmından giriş yaptığınız tarayıcıyı seçin.

## Exe oluşturma
```
pip install pyinstaller
python build.py         # dist\Firildak\Firildak.exe  (ffmpeg dahil)
```

## Dosyalar
- Ayarlar: `%APPDATA%\Firildak\settings.json`
- Log: `%APPDATA%\Firildak\log.txt`
- Yeni bir işlev eklemek için `app/actions/` altındaki ilgili modülün `build()` fonksiyonuna bir `Action` eklemek yeterli.
