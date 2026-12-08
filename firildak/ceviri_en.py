"""İngilizce arayüz metinleri: {Türkçe anahtar: İngilizce}. Süslü parantezli yer tutucular aynı kalmalıdır.

Menü dilimlerinde yer dar: dilim etiketlerini kısa tutun, satır kırılımlarını (\\n) koruyun.
"""

INGILIZCE: dict[str, str] = {
    # Program, tepsi
    "Fırıldak": "Fırıldak",
    "Fırıldak · Alt'a basın": "Fırıldak · press Alt",
    "Fırıldak çalışıyor": "Fırıldak is running",
    "Bir dosya seçip ya da bir video linki kopyalayıp sol Alt'a bir kez basın.":
        "Select a file or copy a video link, then tap the left Alt key once.",
    "Alt kısayolu etkin": "Alt shortcut enabled",
    "Menüyü göster": "Show menu",
    "İşler": "Jobs",
    "İndirilenler klasörü": "Downloads folder",
    "Ayarlar…": "Settings…",
    "Çıkış": "Quit",
    "Devam eden işler var. Yine de çıkılsın mı?": "Jobs are still running. Quit anyway?",
    "Hata": "Error",
    "Pano": "Clipboard",
    "Panoda resim yok.": "There is no image on the clipboard.",
    "Resim kaydedildi": "Image saved",
    "Resim kaydedilemedi.": "The image could not be saved.",
    "Resim açılamadı": "Could not open the image",

    # Görevler ve görev paneli
    "Sırada": "Queued",
    "Çalışıyor…": "Working…",
    "{sayi} dosya başarısız:": "{sayi} file(s) failed:",
    "Aç": "Open",
    "Göster": "Show",
    "İptal": "Cancel",
    "Ayrıntı": "Details",
    "Fırıldak · İşler": "Fırıldak · Jobs",
    "Temizle": "Clear",
    "Henüz bir iş yok. Bir dosya seçip Alt'a basın.": "No jobs yet. Select a file and press Alt.",
    "Tamamlandı": "Done",
    "İptal edildi": "Cancelled",
    "ffmpeg hata verdi:": "ffmpeg reported an error:",

    # QR penceresi
    "QR kod": "QR code",
    "QR kod oluşturulamadı:": "Could not create the QR code:",
    "Resmi kopyala": "Copy image",
    "Kaydet": "Save",
    "Kapat": "Close",
    "Kaydedildi:": "Saved:",

    # Ayarlar penceresi
    "Fırıldak ayarları": "Fırıldak settings",
    "Windows açılınca başlat": "Start with Windows",
    "Başlangıç:": "Startup:",
    "Başlangıç": "Startup",
    "Otomatik başlatma ayarlanamadı:": "Could not change the autostart setting:",
    "Alt tuşu menüyü açsın": "Alt key opens the menu",
    "Kısayol:": "Shortcut:",
    "Alt bu süreden uzun basılı tutulursa menü açılmaz.": "The menu does not open if Alt is held longer than this.",
    "Alt basış süresi:": "Alt tap duration:",
    "Tam ekran uygulamalarda (oyun, video) devre dışı": "Disabled in full-screen apps (games, video)",
    "Seç…": "Choose…",
    "İndirme klasörü:": "Download folder:",
    "İndirme klasörü": "Download folder",
    "Instagram/Facebook gibi giriş gerektiren içerikler için, giriş yaptığınız tarayıcının çerezleri kullanılır. "
    "Chrome/Edge açıkken çerezler okunamayabilir.":
        "For content that requires signing in (Instagram, Facebook…), the cookies of the browser you are signed "
        "in with are used. Cookies may not be readable while Chrome/Edge is open.",
    "Çerezleri tarayıcıdan al:": "Use cookies from browser:",
    "Kullanma": "Don't use",
    "Chrome": "Chrome",
    "Edge": "Edge",
    "Firefox": "Firefox",
    "Brave": "Brave",
    "Opera": "Opera",
    "Vivaldi": "Vivaldi",
    "bulunamadı — ffmpeg.exe yolunu seçin": "not found — choose the path to ffmpeg.exe",
    "Programlar": "Programs",
    "JPG/WEBP kalitesi:": "JPG/WEBP quality:",
    "Tema:": "Theme:",
    "Sistem": "System",
    "Koyu": "Dark",
    "Açık": "Light",
    "Arayüz dili:": "Interface language:",
    "Sistem dili": "System language",
    "Değiştirince Fırıldak yeniden başlar.": "Fırıldak restarts when this is changed.",
    "İndirme bitince klasörü aç": "Open the folder when a download finishes",
    "Vazgeç": "Cancel",
    "Tıklayınca taşı, Ctrl+tıklayınca kopyala": "Click moves, Ctrl+click copies",
    "Tıklayınca kopyala, Ctrl+tıklayınca taşı": "Click copies, Ctrl+click moves",
    "Ekle…": "Add…",
    "Yeniden adlandır": "Rename",
    "Sil": "Delete",
    "İpucu: Gezgin'de bir klasör seçip Alt → \"Hedef yap\" ile de ekleyebilirsiniz.":
        "Tip: you can also select a folder in Explorer and use Alt → \"Make target\".",
    "(bulunamadı)": "(not found)",
    "Hedef klasör": "Target folder",
    "Bu klasör zaten listede.": "This folder is already in the list.",
    "Menüde görünecek ad:": "Name shown in the menu:",

    # Resim düzenleyici
    "Kırp / Boyutlandır — {ad}": "Crop / Resize — {ad}",
    "Kırpma": "Crop",
    "Oran:": "Ratio:",
    "Serbest": "Free",
    "Orijinal": "Original",
    "Seçim:": "Selection:",
    "Döndür:": "Rotate:",
    "↺ Sola": "↺ Left",
    "↻ Sağa": "↻ Right",
    "Kırpmayı sıfırla": "Reset crop",
    "Çıktı boyutu": "Output size",
    "Genişlik:": "Width:",
    "Yükseklik:": "Height:",
    "Oranı koru": "Keep aspect ratio",
    "Ölçek:": "Scale:",
    "Format:": "Format:",
    "Aynı format": "Same format",
    "Diğer {sayi} resme de aynı kırpma ve ölçeği uygula": "Apply the same crop and scale to the other {sayi} images",
    "Orijinal dosya değişmez; yanına yeni dosya olarak kaydedilir.":
        "The original file is not changed; the result is saved as a new file next to it.",
    "Kırp": "Crop",
    "Kırpma alanı çok küçük.": "The crop area is too small.",
    "{sayi} resim kaydedildi": "{sayi} image(s) saved",
    "Kırp / boyutlandır ({sayi} resim)": "Crop / resize ({sayi} images)",
    "Kırp / boyutlandır: {ad}": "Crop / resize: {ad}",

    # Menü ortası açıklamaları
    "Panodaki metin": "Clipboard text",
    "Panodaki resim": "Clipboard image",
    "{sayi} resim": "{sayi} images",
    "{sayi} ses": "{sayi} audio files",
    "{sayi} video": "{sayi} videos",
    "{sayi} PDF": "{sayi} PDFs",
    "{sayi} arşiv": "{sayi} archives",
    "{sayi} öğe": "{sayi} items",
    "{sayi} dosya": "{sayi} files",

    # Genel menü
    "İndirilenler": "Downloads",
    "İndirme klasörünü aç": "Open download folder",
    "Son işler ve ilerleme": "Recent jobs and progress",
    "Ayarlar": "Settings",
    "Nasıl?": "How?",
    "Kısa kullanım bilgisi": "Quick help",
    "Fırıldak nasıl kullanılır": "How to use Fırıldak",
    "Bir dosya seçip Alt'a basın: dönüştürme menüsü açılır.\n"
    "Bir video linki kopyalayıp Alt'a basın: indirme menüsü açılır.":
        "Select a file and press Alt: the conversion menu opens.\n"
        "Copy a video link and press Alt: the download menu opens.",

    # Dosya işlemleri
    "Dosya": "File",
    "Genel dosya işlemleri": "General file actions",
    "Kopyalandı": "Copied",
    "Yolu\nkopyala": "Copy\npath",
    "Adı\nkopyala": "Copy\nname",
    "Dosya yolu panoya kopyalandı.": "File path copied to the clipboard.",
    "Dosya adı panoya kopyalandı.": "File name copied to the clipboard.",
    "ZIP'le": "ZIP",
    "ZIP arşivi oluştur": "Create ZIP archive",
    "SHA-256 hesapla": "Compute SHA-256",
    "SHA-256 panoya kopyalandı:": "SHA-256 copied to the clipboard:",
    "Boyut": "Size",
    "Toplam boyut": "Total size",
    "{adet} dosya · {boyut} {birim} ({bayt} bayt)": "{adet} files · {boyut} {birim} ({bayt} bytes)",
    "Çıkar": "Extract",
    "ZIP'ten çıkar": "Extract ZIP",

    # Gönder
    "Gönder": "Send",
    "taşı": "move",
    "kopyala": "copy",
    "{sayi} öğe → {hedef} ({islem})": "{sayi} items → {hedef} ({islem})",
    "Kayıtlı klasöre {islem}": "{islem} to a saved folder",
    "Gözat…": "Browse…",
    "Klasör seç ve gönder": "Choose a folder and send",
    "Klasör seç ve {islem}": "Choose a folder and {islem}",
    "Hedef klasörü seçin": "Choose the target folder",
    "Hedef ekle": "Add target",
    "Kısayol klasör ekle": "Add a shortcut folder",
    "Kısayol olarak eklenecek klasör": "Folder to add as a shortcut",
    "Düzenle": "Edit",
    "Hedefleri sil,\nyeniden adlandır, sırala": "Delete, rename,\nreorder targets",
    "Hedef yap": "Make target",
    "Bu klasörü Gönder\nlistesine ekle": "Add this folder\nto the Send list",
    "Hedefi\nkaldır": "Remove\ntarget",
    "Bu klasörü Gönder\nlistesinden çıkar": "Remove this folder\nfrom the Send list",
    "Hedef eklendi": "Target added",
    "Hedef kaldırıldı": "Target removed",
    "Zaten ekli": "Already added",
    "Artık Gönder menüsünde görünecek.": "It will now appear in the Send menu.",
    "Artık Gönder menüsünde görünmeyecek.": "It will no longer appear in the Send menu.",
    "Hedef klasör bulunamadı:": "Target folder not found:",
    "{ad}: bulunamadı": "{ad}: not found",
    "{ad}: zaten bu klasörde": "{ad}: already in this folder",
    "{ad}: klasör kendi içine gönderilemez": "{ad}: a folder cannot be sent into itself",
    "Gönderilecek dosya yok": "Nothing to send",
    "Hazırlanıyor…": "Preparing…",
    "{sayi} öğe taşındı → {hedef}": "{sayi} items moved → {hedef}",
    "{sayi} öğe kopyalandı → {hedef}": "{sayi} items copied → {hedef}",
    "Atlananlar:": "Skipped:",

    # İndirme
    "Video indir": "Get video",
    "Video (en iyi)": "Video (best)",
    "Kalite seç": "Quality",
    "Video kalitesi": "Video quality",
    "En iyi": "Best",
    "Uyumlu\nMP4": "Compatible\nMP4",
    "MP3 indir": "Get MP3",
    "Ses": "Audio",
    "Sadece ses": "Audio only",
    "Kapak resmi": "Thumbnail",
    "Listeyi indir": "Playlist",
    "Çalma listesinin tamamı": "The whole playlist",
    "Tümü\nvideo": "All\nvideo",
    "Tümü\nMP3": "All\nMP3",
    "Bağlantının QR kodu": "QR code of the link",
    "Temiz link": "Clean link",
    "Takip parametrelerini sil": "Remove tracking parameters",
    "Link temizlendi": "Link cleaned",
    "Takip parametreleri silindi, panoya kopyalandı.": "Tracking parameters removed, copied to the clipboard.",
    "Bilgi alınıyor…": "Fetching info…",
    "{sure} kaldı": "{sure} left",
    "İşleniyor…": "Processing…",
    "Ses dönüştürülüyor…": "Converting audio…",
    "Birleştiriliyor…": "Merging…",
    "Kapak ekleniyor…": "Adding thumbnail…",
    "Bu içerik giriş gerektiriyor olabilir. Ayarlar → 'Çerezleri tarayıcıdan al' seçeneğinden giriş yaptığınız "
    "tarayıcıyı seçin.":
        "This content may require signing in. In Settings → 'Use cookies from browser', choose the browser you "
        "are signed in with.",

    # Metin
    "Harf": "Case",
    "Büyük/küçük harf": "Upper/lower case",
    "BÜYÜK": "UPPER",
    "küçük": "lower",
    "Baş Harf": "Title",
    "Cümle": "Sentence",
    "BÜYÜK HARF": "UPPER CASE",
    "küçük harf": "lower case",
    "Baş Harfler Büyük": "Title Case",
    "Cümle düzeni": "Sentence case",
    "Metni düzenle": "Tidy up text",
    "Boşluk\ntemizle": "Trim\nspaces",
    "Boşluklar temizlendi": "Spaces trimmed",
    "Tek satır": "One line",
    "Tek satıra indirildi": "Joined into one line",
    "URL dostu metin": "URL-friendly text",
    "Metnin QR kodu": "QR code of the text",
    "Say": "Count",
    "Karakter / kelime say": "Count characters / words",
    "Metin istatistiği": "Text statistics",
    "{karakter} karakter · {bosluksuz} boşluksuz · {kelime} kelime · {satir} satır":
        "{karakter} characters · {bosluksuz} without spaces · {kelime} words · {satir} lines",
    "Sonuç panoya kopyalandı. Ctrl+V ile yapıştırabilirsiniz.": "Result copied to the clipboard. Paste it with Ctrl+V.",
    "PNG kaydet": "Save PNG",
    "JPG kaydet": "Save JPG",
    "Panodaki resmi kaydet": "Save the clipboard image",

    # PDF
    "Resme çevir": "To images",
    "Her sayfa bir resim": "One image per page",
    "Sayfalara\nayır": "Split\npages",
    "PDF'i sayfalara ayır": "Split PDF into pages",
    "Sıkıştır": "Compress",
    "PDF'i sıkıştır": "Compress PDF",
    "Metni çıkar": "Extract text",
    "PDF metnini TXT'ye çıkar": "Extract PDF text to TXT",
    "Birleştir": "Merge",
    "{sayi} PDF'i birleştir": "Merge {sayi} PDFs",

    # Resim
    "Dönüştür": "Convert",
    "Format seç": "Choose format",
    "{bicim} formatına dönüştür": "Convert to {bicim}",
    "Boyutlandır": "Resize",
    "Yeni boyut": "New size",
    "{oran} küçült": "Shrink to {oran}",
    "Uzun kenar {px} px": "Long side {px} px",
    "Özel…": "Custom…",
    "Dosya boyutunu küçült": "Reduce file size",
    "{bicim} kalite {kalite}": "{bicim} quality {kalite}",
    "Kırp, döndür, çevir": "Crop, rotate, flip",
    "Kırp /\nBoyut…": "Crop /\nSize…",
    "Sağa 90°": "Right 90°",
    "Sola 90°": "Left 90°",
    "Sağa döndür": "Rotate right",
    "Sola döndür": "Rotate left",
    "180° döndür": "Rotate 180°",
    "Yatay ayna": "Mirror H",
    "Dikey ayna": "Mirror V",
    "Yatay çevir": "Flip horizontally",
    "Dikey çevir": "Flip vertically",
    "Siyah-beyaz": "Grayscale",
    "Gri tonlama": "Grayscale",
    "Bilgileri sil": "Strip info",
    "EXIF/konum bilgisini temizle": "Remove EXIF/location data",
    "EXIF ve konum verisini temizler": "Removes EXIF and location data",
    "PDF yap": "Make PDF",
    "PDF'e birleştir": "Merge to PDF",

    # Ses
    "Araçlar": "Tools",
    "Ses araçları": "Audio tools",
    "Ses seviyesi\neşitle": "Normalize\nvolume",
    "Ses seviyesini normalleştir": "Normalize loudness",
    "Zil sesi\n(iPhone)": "Ringtone\n(iPhone)",
    "iPhone zil sesi (30 sn)": "iPhone ringtone (30 s)",
    "Zil sesi\n(MP3)": "Ringtone\n(MP3)",
    "Zil sesi MP3 (30 sn)": "MP3 ringtone (30 s)",
    "Hızlandır\n×1.25": "Speed up\n×1.25",
    "×1.25 hız": "×1.25 speed",
    "Yavaşlat\n×0.8": "Slow down\n×0.8",
    "×0.8 hız": "×0.8 speed",
    "MP3 320 kbps": "MP3 320 kbps",
    "WAV'a dönüştür": "Convert to WAV",

    # Video
    "Sesi çıkar": "Extract audio",
    "Videodan ses": "Audio from video",
    "Sesi {bicim} olarak çıkar": "Extract audio as {bicim}",
    "GIF yap": "Make GIF",
    "Animasyonlu GIF": "Animated GIF",
    "H.264 ile küçült": "Shrink with H.264",
    "Aynı boyut": "Same size",
    "Videoyu sıkıştır": "Compress video",
    "{yukseklik}p sıkıştır": "Compress to {yukseklik}p",
    "Kare al": "Frames",
    "Resim olarak kaydet": "Save as image",
    "İlk kare": "First frame",
    "İlk kareyi kaydet": "Save the first frame",
    "Orta kare": "Middle frame",
    "Orta kareyi kaydet": "Save the middle frame",
    "Son kare": "Last frame",
    "Son kareyi kaydet": "Save the last frame",
    "12 kare": "12 frames",
    "12 kare çıkar": "Extract 12 frames",
    "Sesi kaldır": "Mute",
    # Programlar / klasörler kısayolları ve ffmpeg kurulumu
    "Alt+Ctrl klasörleri açsın":
        "Alt+Ctrl opens folders",
    "Alt+Ctrl'ye kısa basınca bu klasörler dairesel menüde açılır.":
        "A short press of Alt+Ctrl shows these folders in the pie menu.",
    "Alt+Shift programları açsın":
        "Alt+Shift opens programs",
    "Alt+Shift'e kısa basınca bu programlar dairesel menüde açılır.":
        "A short press of Alt+Shift shows these programs in the pie menu.",
    "Açık klasörü\nlisteden çıkar":
        "Remove the open\nfolder from the list",
    "Bu dosya zaten listede.":
        "This file is already in the list.",
    "Bu pencerede aç":
        "Open in this window",
    "Bulunamadı:":
        "Not found:",
    "Ctrl: yeni pencere":
        "Ctrl: new window",
    "Ctrl: yönetici olarak":
        "Ctrl: as administrator",
    "Diğer":
        "More",
    "Diğer kayıtlar":
        "More items",
    "Ekle:":
        "Add:",
    "Eklenecek programlar":
        "Programs to add",
    "Fırıldak {surum} · Alt: dosya/link menüsü · Alt+Shift: programlar · Alt+Ctrl: klasörler":
        "Fırıldak {surum} · Alt: file/link menu · Alt+Shift: programs · Alt+Ctrl: folders",
    "Genel":
        "General",
    "Gezgin'de aç":
        "Open in Explorer",
    "Gönder hedefleri":
        "Send targets",
    "Klasör bulunamadı:":
        "Folder not found:",
    "Klasör seç":
        "Choose a folder",
    "Klasörler":
        "Folders",
    "Klasörler (Alt+Ctrl)":
        "Folders (Alt+Ctrl)",
    "Kur":
        "Install",
    "Programlar (Alt+Shift)":
        "Programs (Alt+Shift)",
    "Programlar ve kısayollar":
        "Programs and shortcuts",
    "Ses/video dönüştürmek için ffmpeg gerekli ve bulunamadı.":
        "ffmpeg is needed to convert audio/video and was not found.",
    "Seçili dosyaları\nprogramlara ekle":
        "Add selected files\nto programs",
    "Sil, yeniden adlandır,\nsırala":
        "Delete, rename,\nreorder",
    "Sık kullanılanlara\nekle":
        "Add to\nfavorites",
    "Sık kullanılanlara eklenecek klasör":
        "Folder to add to favorites",
    "Toplu seçip Alt → Gönder ile bu klasörlere taşıyın ya da kopyalayın.":
        "Select files and use Alt → Send to move or copy them to these folders.",
    "Tüm dosyalar":
        "All files",
    "Windows'ta klavye dili Alt+Shift ile değişiyorsa bu kısayol onun yerine geçer.":
        "If Alt+Shift switches the keyboard language in Windows, this shortcut takes its place.",
    "Yeni pencerede aç":
        "Open in new window",
    "Yönetici olarak aç":
        "Run as administrator",
    "ffmpeg bulunamadı. Ayarlardan ffmpeg.exe yolunu belirtin veya PATH'e ekleyin ya da Ayarlar → ffmpeg → Kur deyin.":
        "ffmpeg not found. Set the ffmpeg.exe path in Settings, add it to PATH, or use Settings → ffmpeg → Install.",
    "ffmpeg hazır:":
        "ffmpeg is ready:",
    "ffmpeg kur":
        "Install ffmpeg",
    "ffmpeg kurulamadı.":
        "ffmpeg could not be installed.",
    "ffmpeg'i winget ile kurar (yönetici izni gerekmez).":
        "Installs ffmpeg with winget (no admin rights needed).",
    "winget bulunamadı. ffmpeg'i https://www.gyan.dev/ffmpeg/builds/ adresinden indirip Ayarlar'dan ffmpeg.exe yolunu seçin.":
        "winget not found. Download ffmpeg from https://www.gyan.dev/ffmpeg/builds/ and choose the ffmpeg.exe path in Settings.",
    "winget bulunamadı. İndirme sayfası açılsın mı? İndirdikten sonra Ayarlar'dan ffmpeg.exe yolunu seçin.":
        "winget not found. Open the download page? After downloading, choose the ffmpeg.exe path in Settings.",
    "winget ile kuruluyor…":
        "Installing with winget…",
    "winget ile şimdi kurulsun mu? (yaklaşık 100 MB, yönetici izni gerekmez)":
        "Install it now with winget? (about 100 MB, no admin rights needed)",
    "{sayi} klasör":
        "{sayi} folders",
    "{sayi} program eklendi.":
        "{sayi} programs added.",
    "Çıkarıldı:":
        "Removed:",
    # Başlat menüsünden seçme ve Gezgin sağ tık menüsü
    "\"Ekle…\" Başlat menüsündeki uygulamaları arayarak seçtirir. Gezgin'den buraya sürükleyip bırakabilir, dosyaya sağ tıklayıp \"Fırıldak programlarına ekle\" diyebilir ya da dosyaları seçip Alt+Shift → Ekle diyebilirsiniz. Menüde Ctrl+tıklama yönetici olarak açar.":
        "\"Add…\" lets you search the apps in the Start menu. You can also drag files here from Explorer, right-click a file and choose \"Add to Fırıldak programs\", or select files and use Alt+Shift → Add. In the menu, Ctrl+click runs as administrator.",
    "Ara… (örn. photoshop)":
        "Search… (e.g. photoshop)",
    "Başlat menüsündeki uygulamalar. Ctrl ile birden çok seçebilirsiniz.":
        "Apps in the Start menu. Hold Ctrl to select several.",
    "Başlat menüsünden\nya da dosyadan seç":
        "Pick from Start menu\nor a file",
    "Bu klasörü Fırıldak'a ekle (Alt+Ctrl)":
        "Add this folder to Fırıldak (Alt+Ctrl)",
    "Dosyadan…":
        "From file…",
    "Ekle":
        "Add",
    "Fırıldak klasörlerine ekle (Alt+Ctrl)":
        "Add to Fırıldak folders (Alt+Ctrl)",
    "Fırıldak programlarına ekle (Alt+Shift)":
        "Add to Fırıldak programs (Alt+Shift)",
    "Fırıldak'a eklendi":
        "Added to Fırıldak",
    "Gezgin açıkken seçilen klasör aynı pencerede açılır (Ctrl+tıklama: yeni pencere). Eklemek için klasöre sağ tıklayıp \"Fırıldak klasörlerine ekle\" deyin, Gezgin'de Alt+Ctrl → Ekle deyin ya da klasörü buraya sürükleyin.":
        "When Explorer is in front, the chosen folder opens in that window (Ctrl+click: new window). To add a folder, right-click it and choose \"Add to Fırıldak folders\", use Alt+Ctrl → Add in Explorer, or drag it here.",
    "Gezgin sağ tık menüsünde \"Fırıldak'a ekle\"":
        "\"Add to Fırıldak\" in the Explorer right-click menu",
    "Program ekle":
        "Add programs",
    "Windows 11'de \"Daha fazla seçenek göster\" (Shift+sağ tık) menüsünde görünür.":
        "On Windows 11 it appears under \"Show more options\" (Shift+right-click).",
}
