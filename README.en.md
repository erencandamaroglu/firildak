# Fırıldak

[Türkçe](README.md) | English

[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
![Platform: Windows](https://img.shields.io/badge/platform-Windows-blue.svg)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-yellow.svg)

Fırıldak runs in the background on Windows. Select a file or copy a link, **tap the left Alt key once**, and a radial menu opens right at your cursor.

The interface is available in English and Turkish (chosen from the Windows language on first start, changeable in Settings).

| | |
|---|---|
| ![Convert submenu with an image selected](docs/ekran/en_menu_resim.png) | ![Quality choice with a YouTube link copied](docs/ekran/en_menu_link.png) |
| ![Send menu with two PDFs selected](docs/ekran/en_menu_gonder.png) | ![Jobs panel](docs/ekran/en_isler.png) |

| Selected / copied | Menu |
|---|---|
| Image (PNG, JPG, WEBP, HEIC, AVIF…) | Convert, **crop / custom size** (crop window with the mouse, aspect lock, apply to all), resize, compress, rotate/flip, grayscale, strip EXIF, make PDF |
| Audio (MP3, WAV, FLAC, M4A…) | Convert (MP3 320/192/128, WAV, FLAC, M4A, OGG, OPUS, AAC), normalize loudness, ringtone, speed up/slow down |
| Video (MP4, MKV, MOV, WEBM…) | Convert (without re-encoding when possible), extract audio, make GIF, compress (1080p/720p/480p), grab frames, mute |
| PDF | Merge, convert to images, split into pages, compress, extract text |
| Any file / folder (multiple selection too) | **Send** (move/copy to saved folders), copy path/name, ZIP, extract ZIP, SHA-256, size |
| YouTube, Instagram, Facebook, TikTok, X… link | Download video (best/1080p/720p/480p/compatible MP4), MP3/M4A, thumbnail, playlist, QR code, remove tracking parameters |
| Text on the clipboard | UPPER/lower/Title case (correct Turkish i/ı), trim spaces, slug, QR code, character/word count |
| Image on the clipboard (screenshot) | Save as PNG/JPG |

Results are written next to the source file. If a file with the same name exists, the result becomes `name (1).ext`; nothing is ever overwritten. Downloads go to `Downloads\Firildak`.

## Installation
1. Install [Python 3.10+](https://www.python.org/downloads/) (tick "Add python.exe to PATH").
2. Download this repository (`git clone https://github.com/erencandamaroglu/firildak.git` or **Code → Download ZIP**).
3. Double-click **`kurulum.bat`** (Turkish for "setup").

`kurulum.bat`:
- creates a virtual environment (`.venv`) in the project folder and installs the packages,
- offers to install ffmpeg with winget if it is missing,
- sets Fırıldak to **start automatically with Windows**,
- starts the program.

After that you never need to start it by hand. Other scripts:

| File | What it does |
|---|---|
| `baslat.bat` ("start") | Starts Fırıldak (if you closed it). Runs the setup first if it is not installed. |
| `guncelle.bat` ("update") | Closes the running Fırıldak, updates the code with `git pull` and the packages (including yt-dlp), then restarts it. Run this first if downloads stop working. |

To turn off autostart: tray icon → Settings → "Start with Windows".

## Send: move a selection to shortcut folders
1. Add target folders: select a folder in Explorer and press Alt → **Make target**, or use Settings → **Send targets**.
2. Select any number of files/folders in Explorer, press Alt and hover over **Send**.
3. Pick a target in the outer ring: **click moves, Ctrl+click copies** (can be swapped in Settings).
   **Browse…** sends to a folder that is not in the list, once.
4. To remove a target: select that folder and press Alt → **Remove target**, or Send → **Edit**.

Moving on the same drive is instant; otherwise files are copied with a progress bar and can be cancelled. If the target already has a file with the same name, it is saved as `name (1)`; nothing is overwritten.

## Crop / custom size
In the image menu, **Edit → Crop / Size…** opens a crop window: preset ratios (1:1, 16:9, 9:16…), rotation, output size and format. With several images selected, the same crop and scale can be applied to all of them. The original file is not changed.

![Crop window](docs/ekran/en_kirpma.png)

## Settings and interface language
Double-click the tray icon or right-click → **Settings…**. Change **Interface language** to switch between English and Turkish (Fırıldak restarts itself).

![Settings](docs/ekran/en_ayarlar.png)

## Using the menu
- Hover over a slice to open its submenu (outer ring); click to run the action.
- Keys `1`–`9` pick a slice, `Esc` closes, `Backspace` or a right-click closes the submenu.
- Combinations such as Alt+Tab, Alt+F4 and AltGr (`@`, `€`) work as usual. Only a short tap of the left Alt key on its own opens the menu.
- The menu does not open in full-screen apps (games, full-screen video). This can be turned off in Settings.

## Running manually (for developers)
```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\pythonw main.py      # to close the running instance: main.py --quit
```
ffmpeg is required. It must be on PATH, or choose `ffmpeg.exe` in Settings.

For all YouTube qualities a JavaScript runtime is recommended: `winget install DenoLand.Deno`. It is used automatically when found.

For Instagram and Facebook content that requires signing in, choose the browser you are signed in with under Settings → **Use cookies from browser**.

## Building an exe
```
pip install pyinstaller
python derle.py         # dist\Firildak\Firildak.exe  (ffmpeg included)
```

## Files
- Settings: `%APPDATA%\Firildak\settings.json`
- Log: `%APPDATA%\Firildak\log.txt`
- The code uses Turkish identifiers. To add an action, add an `Eylem` (action) to the `kur()` (build) function of the matching module in `firildak/eylemler/` (actions). Write visible text as `_t('Turkish text')` and add the English version to `firildak/ceviri_en.py`.
- README screenshots are generated with sample data: `.venv\Scripts\python.exe tools\ekran_goruntusu.py en docs\ekran` (`tr` for Turkish).

## Tests
```
.venv\Scripts\python.exe -m unittest discover -s tests
```
The tests compare the menu tree with a reference (`tests/veri/menu_referans.json`) and check for missing translations, file operations and the windows. They never touch your real settings. If you changed the menu on purpose, refresh the reference with `python tests\menu_dokumu.py`.

## License
[MIT](LICENSE)
