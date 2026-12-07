# Fırıldak

Türkçe | [English](README.en.md)

[![Lisans: MIT](https://img.shields.io/badge/lisans-MIT-green.svg)](LICENSE)
![Platform: Windows](https://img.shields.io/badge/platform-Windows-blue.svg)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-yellow.svg)

Windows'ta arka planda çalışır. Bir dosya seçip ya da bir link kopyalayıp **sol Alt'a bir kez basınca** imlecin olduğu yerde dairesel bir menü açılır.

| | |
|---|---|
| ![Bir resim seçiliyken Dönüştür alt menüsü](docs/ekran/tr_menu_resim.png) | ![YouTube linki kopyalıyken kalite seçimi](docs/ekran/tr_menu_link.png) |
| ![İki PDF seçiliyken Gönder menüsü](docs/ekran/tr_menu_gonder.png) | ![İşler paneli](docs/ekran/tr_isler.png) |

| Ne seçili / kopyalı | Menü |
|---|---|
| Resim (PNG, JPG, WEBP, HEIC, AVIF…) | Dönüştür, **kırp / özel boyut** (fareyle kırpma penceresi, oran kilidi, toplu uygulama), boyutlandır, sıkıştır, döndür/çevir, siyah-beyaz, EXIF temizle, PDF yap |
| Ses (MP3, WAV, FLAC, M4A…) | Dönüştür (MP3 320/192/128, WAV, FLAC, M4A, OGG, OPUS, AAC), ses seviyesi eşitle, zil sesi, hızlandır/yavaşlat |
| Video (MP4, MKV, MOV, WEBM…) | Dönüştür (mümkünse yeniden kodlamadan), sesi çıkar, GIF yap, sıkıştır (1080p/720p/480p), kare al, sesi kaldır |
| PDF | Birleştir, resme çevir, sayfalara ayır, sıkıştır, metni çıkar |
| Her dosya / klasör (toplu seçim dahil) | **Gönder** (kayıtlı klasörlere taşı/kopyala), yolu/adı kopyala, ZIP'le, ZIP'ten çıkar, SHA-256, boyut |
| YouTube, Instagram, Facebook, TikTok, X… linki | Video indir (en iyi/1080p/720p/480p/uyumlu MP4), MP3/M4A, kapak resmi, çalma listesi, QR kod, takip parametrelerini temizle |
| Panoda metin | BÜYÜK/küçük/Baş Harf (Türkçe i/ı doğru), boşluk temizle, slug, QR kod, karakter/kelime sayısı |
| Panoda resim (ekran görüntüsü) | PNG/JPG olarak kaydet |

Çıktılar kaynak dosyanın yanına yazılır. Aynı adda dosya varsa `ad (1).uzanti` olur, hiçbir dosyanın üzerine yazılmaz. İndirmeler `İndirilenler\Firildak` klasörüne gider.

## Kurulum
1. [Python 3.10+](https://www.python.org/downloads/) kurun ("Add python.exe to PATH" kutusunu işaretleyin).
2. Bu repoyu indirin (`git clone https://github.com/erencandamaroglu/firildak.git` ya da **Code → Download ZIP**).
3. **`kurulum.bat`** dosyasına çift tıklayın.

`kurulum.bat` şunları yapar:
- proje klasöründe bir sanal ortam (`.venv`) oluşturur ve paketleri kurar,
- ffmpeg yoksa winget ile kurmayı önerir,
- Fırıldak'ı **Windows açılınca otomatik başlayacak** şekilde ayarlar,
- programı başlatır.

Sonrasında elle açmanıza gerek yok. Diğer betikler:

| Dosya | Ne yapar |
|---|---|
| `baslat.bat` | Fırıldak'ı başlatır (kapattıysanız). Kurulu değilse önce kurulumu yapar. |
| `guncelle.bat` | Çalışan Fırıldak'ı kapatır, `git pull` ile kodu ve paketleri (yt-dlp dahil) günceller, yeniden başlatır. İndirmeler bozulursa önce bunu çalıştırın. |

Otomatik başlatmayı kapatmak için: tepsi simgesi → Ayarlar → "Windows açılınca başlat".

## Gönder: toplu seçimi kısayol klasörlere yolla
1. Hedef klasörleri ekleyin: Gezgin'de bir klasör seçip Alt → **Hedef yap**, ya da Ayarlar → **Gönder hedefleri**.
2. Gezgin'de istediğiniz kadar dosya/klasör seçin, Alt'a basın, **Gönder**'in üzerine gelin.
3. Dış halkadan hedefi seçin: **tıklama taşır, Ctrl+tıklama kopyalar** (Ayarlar'dan tersine çevrilebilir).
   **Gözat…** ile listede olmayan bir klasöre bir seferlik gönderebilirsiniz.
4. Hedefi kaldırmak için: o klasörü seçip Alt → **Hedefi kaldır**, ya da Gönder → **Düzenle**.

Aynı sürücüde taşıma anında olur; diğer durumlarda ilerleme çubuğuyla kopyalanır ve iptal edilebilir. Hedefte aynı adda dosya varsa `ad (1)` olarak kaydedilir, hiçbir şeyin üzerine yazılmaz.

## Kırp / özel boyut
Resim menüsünde **Düzenle → Kırp / Boyut…** fareyle kırpma penceresini açar: hazır oranlar (1:1, 16:9, 9:16…), döndürme, çıktı boyutu ve format. Birden çok resim seçiliyse aynı kırpma ve ölçek hepsine uygulanabilir. Orijinal dosya değişmez.

![Kırpma penceresi](docs/ekran/tr_kirpma.png)

## Ayarlar ve arayüz dili
Tepsi simgesine çift tıklayın ya da sağ tık → **Ayarlar…**. Arayüz Türkçe ve İngilizcedir; ilk açılışta Windows diline göre seçilir, **Arayüz dili** ile değiştirilebilir (Fırıldak kendini yeniden başlatır).

![Ayarlar](docs/ekran/tr_ayarlar.png)

## Menü kullanımı
- Fareyle bir dilimin üzerine gelince alt menü (dış halka) açılır, tıklayınca işlem başlar.
- `1`–`9` tuşları dilim seçer, `Esc` kapatır, `Backspace` veya sağ tık alt menüyü kapatır.
- Alt+Tab, Alt+F4, AltGr (`@`, `€`) gibi kombinasyonlar normal çalışır. Sadece sol Alt'a tek başına kısa basış menüyü açar.
- Tam ekran uygulamalarda (oyun, tam ekran video) menü açılmaz. Bu davranış ayarlardan kapatılabilir.

## Elle çalıştırma (geliştiriciler için)
```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\pythonw main.py      # çalışanı kapatmak için: main.py --quit
```
ffmpeg gereklidir. PATH'te olmalı ya da Ayarlar'dan `ffmpeg.exe` seçilmelidir.

YouTube'da tüm kalitelerin gelmesi için bir JavaScript çalışma ortamı önerilir: `winget install DenoLand.Deno`. Bulunursa otomatik kullanılır.

Instagram ve Facebook'ta giriş gerektiren içerikler için Ayarlar → **Çerezleri tarayıcıdan al** kısmından giriş yaptığınız tarayıcıyı seçin.

## Exe oluşturma
```
pip install pyinstaller
python derle.py         # dist\Firildak\Firildak.exe  (ffmpeg dahil)
```

## Dosyalar
- Ayarlar: `%APPDATA%\Firildak\settings.json`
- Log: `%APPDATA%\Firildak\log.txt`
- Yeni bir işlev eklemek için `firildak/eylemler/` altındaki ilgili modülün `kur()` işlevine bir `Eylem` eklemek yeterli. Görünen metinleri `_t('…')` ile yazıp İngilizcesini `firildak/ceviri_en.py`'ye ekleyin.
- README görselleri örnek verilerle üretilir: `.venv\Scripts\python.exe tools\ekran_goruntusu.py tr docs\ekran` (İngilizce için `en`).

## Testler
```
.venv\Scripts\python.exe -m unittest discover -s tests
```
Testler menü ağacını bir referansla karşılaştırır (`tests/veri/menu_referans.json`), eksik çevirileri, dosya işlemlerini ve pencereleri kontrol eder. Gerçek ayarlarınıza dokunmaz. Menüyü bilerek değiştirdiyseniz referansı `python tests\menu_dokumu.py` ile yenileyin.

## Lisans
[MIT](LICENSE)
