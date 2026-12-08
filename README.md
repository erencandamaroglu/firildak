# Fırıldak

Türkçe | [English](README.en.md)

[![Lisans: MIT](https://img.shields.io/badge/lisans-MIT-green.svg)](LICENSE)
![Platform: Windows](https://img.shields.io/badge/platform-Windows-blue.svg)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-yellow.svg)

Windows'ta arka planda çalışır. Bir dosya seçip ya da bir link kopyalayıp **sol Alt'a bir kez basınca** imlecin olduğu yerde dairesel bir menü açılır.

| Kısayol | Açılan menü |
|---|---|
| **Alt** | Seçili dosyaya ya da panodaki linke/metne göre işlemler |
| **Alt+Shift** | Sık kullandığınız programlar |
| **Alt+Ctrl** | Sık kullandığınız klasörler |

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

## Taşınabilir sürüm (kurulumsuz)
Python gerekmez.

1. [Releases](https://github.com/erencandamaroglu/firildak/releases/latest) sayfasından `Firildak-<sürüm>-portable-win64.zip` dosyasını indirin.
2. Zip'i yazılabilir bir klasöre çıkarın (ör. `Belgeler\Firildak` ya da bir USB bellek).
3. `Firildak\Firildak.exe` dosyasını çalıştırın.

- Ayarlar ve günlük exe'nin yanındaki `veri\` klasöründe tutulur; klasörü taşıyınca ayarlar da gelir. `portable.txt` dosyasını silerseniz `%APPDATA%\Firildak` kullanılır.
- Windows açılınca başlatma ve Gezgin sağ tık komutları exe'nin o anki konumunu kaydeder. Klasörü taşıdıysanız programı bir kez yeni yerinden açmanız yeterli.
- ffmpeg ve ffprobe pakete dahildir (`bin\`, gyan.dev essentials derlemesi, GPL; lisansı `bin\FFMPEG-LICENSE.txt`). Ayrıca kurmanız gerekmez.
- Windows SmartScreen "tanınmayan uygulama" uyarısı verebilir (exe imzalı değil): **Ek bilgi → Yine de çalıştır**.

## Kaynaktan kurulum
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

## Programlar (Alt+Shift) ve klasörler (Alt+Ctrl)
Tuşlara birlikte kısa basıp bırakın; menü imlecin olduğu yerde açılır.

| | |
|---|---|
| ![Alt+Shift: programlar](docs/ekran/tr_menu_programlar.png) | ![Alt+Ctrl: klasörler](docs/ekran/tr_menu_klasorler.png) |

- **Programlar:** tıklama açar, **Ctrl+tıklama yönetici olarak** açar. Program, kısayol (`.lnk`) ya da herhangi bir dosya eklenebilir.
- **Klasörler:** Gezgin öndeyse klasör **aynı pencerede** açılır (Ctrl+tıklama: yeni pencere). Gezgin değilse yeni pencere açılır.
- **Program ekleme:** Alt+Shift → **Ekle…** Başlat menüsündeki tüm uygulamaları (Mağaza uygulamaları dahil) aranabilir bir listede açar; örneğin "photoshop" yazıp seçin.
- **Gezgin sağ tık:** bir programa/kısayola sağ tıklayıp **Fırıldak programlarına ekle**, bir klasöre ya da klasörün boş alanına sağ tıklayıp **Fırıldak klasörlerine ekle**. Windows 11'de bu komutlar **Daha fazla seçenek göster** menüsündedir (Shift+sağ tık doğrudan açar). Ayarlar → Genel'den kapatılabilir; kapatınca kayıt defterinden silinir.
- Başlat menüsü aramasındaki sağ tık menüsüne Windows ekleme izni vermez. Oradaki **Dosya konumunu aç** kısayolu Gezgin'de seçili açar; sonra sağ tık → Fırıldak'a ekle ya da Alt+Shift → Ekle.
- Gezgin'de dosyaları/klasörü seçip menüden **Ekle** de çalışır. Hiçbir şey seçili değilse Alt+Ctrl → Ekle o an açık klasörü ekler. Ayarlar → **Programlar** / **Klasörler** sekmesine sürükleyip bırakarak da eklenebilir. Sıralama ve yeniden adlandırma oradan yapılır.
- 12'den fazla kayıt varsa fazlası **Diğer** dilimine girer.
- Windows'ta klavye dili Alt+Shift ile değişiyorsa bu kısayol onun yerine geçer. İstemezseniz Ayarlar → Genel'den Alt+Shift'i ya da Alt+Ctrl'yi kapatabilirsiniz.

![Ayarlar: Programlar sekmesi](docs/ekran/tr_ayarlar_programlar.png)

## Kırp / özel boyut
Resim menüsünde **Düzenle → Kırp / Boyut…** fareyle kırpma penceresini açar: hazır oranlar (1:1, 16:9, 9:16…), döndürme, çıktı boyutu ve format. Birden çok resim seçiliyse aynı kırpma ve ölçek hepsine uygulanabilir. Orijinal dosya değişmez.

![Kırpma penceresi](docs/ekran/tr_kirpma.png)

## Ayarlar ve arayüz dili
Tepsi simgesine çift tıklayın ya da sağ tık → **Ayarlar…**. Arayüz Türkçe ve İngilizcedir; ilk açılışta Windows diline göre seçilir, **Arayüz dili** ile değiştirilebilir (Fırıldak kendini yeniden başlatır).

![Ayarlar](docs/ekran/tr_ayarlar.png)

## Menü kullanımı
- Fareyle bir dilimin üzerine gelince alt menü (dış halka) açılır, tıklayınca işlem başlar.
- `1`–`9` tuşları dilim seçer, `Esc` kapatır, `Backspace` veya sağ tık alt menüyü kapatır.
- Alt+Tab, Alt+F4, Ctrl+Alt+Del, AltGr (`@`, `€`) gibi kombinasyonlar normal çalışır. Menüler yalnızca sol Alt'a tek başına (ya da Shift/Ctrl ile birlikte) kısa basıp **başka tuşa basmadan** bırakınca açılır.
- Tam ekran uygulamalarda (oyun, tam ekran video) menü açılmaz. Bu davranış ayarlardan kapatılabilir.

## Elle çalıştırma (geliştiriciler için)
```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\pythonw main.py      # çalışanı kapatmak için: main.py --quit
```
Ses dönüştürme ve MP3 indirme için ffmpeg gereklidir. Bulunamazsa Fırıldak winget ile kurmayı önerir (Ayarlar → ffmpeg → **Kur**; yönetici izni gerekmez). Elle kurduysanız PATH'e ekleyin ya da Ayarlar'dan `ffmpeg.exe` seçin.

YouTube'da tüm kalitelerin gelmesi için bir JavaScript çalışma ortamı önerilir: `winget install DenoLand.Deno`. Bulunursa otomatik kullanılır.

Instagram ve Facebook'ta giriş gerektiren içerikler için Ayarlar → **Çerezleri tarayıcıdan al** kısmından giriş yaptığınız tarayıcıyı seçin.

## Exe oluşturma
```
pip install pyinstaller
python derle.py         # dist\Firildak\Firildak.exe  (ffmpeg dahil)
python derle.py --ffmpeg <ffmpeg bin klasörü> --zip   # taşınabilir zip: dist\Firildak-<sürüm>-portable-win64.zip
python derle.py --no-ffmpeg --zip                      # ffmpeg'siz, daha küçük zip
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
Testler menü ağacını bir referansla karşılaştırır (`tests/veri/menu_referans.json`), eksik çevirileri, klavye kancasının kısayol algılamasını (sahte tuş olaylarıyla), dosya işlemlerini ve pencereleri kontrol eder. Gerçek ayarlarınıza dokunmaz. Menüyü bilerek değiştirdiyseniz referansı `python tests\menu_dokumu.py` ile yenileyin.

## Lisans
[MIT](LICENSE)
