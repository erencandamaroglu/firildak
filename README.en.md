# Fırıldak

[Türkçe](README.md) | English

[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
![Platform: Windows](https://img.shields.io/badge/platform-Windows-blue.svg)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-yellow.svg)

Fırıldak runs in the background on Windows. Select a file or copy a link, **tap the left Alt key once**, and a radial menu opens right at your cursor.

| Shortcut | Menu |
|---|---|
| **Alt** | Actions for the selected file, or for the link/text on the clipboard |
| **Alt+Shift** | Your favorite programs |
| **Alt+Ctrl** | Your favorite folders |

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

## Portable version (no installation)
No Python needed.

1. Download `Firildak-<version>-portable-win64.zip` from the [Releases](https://github.com/erencandamaroglu/firildak/releases/latest) page.
2. Extract it to a writable folder (for example `Documents\Firildak` or a USB stick).
3. Run `Firildak\Firildak.exe`.

- Settings and the log are kept in the `veri\` folder next to the exe, so they move with the folder. Delete `portable.txt` to use `%APPDATA%\Firildak` instead.
- Start with Windows and the Explorer right-click commands record where the exe is. If you move the folder, open the program once from its new location.
- ffmpeg and ffprobe are included (`bin\`, the gyan.dev essentials build, GPL; license in `bin\FFMPEG-LICENSE.txt`). You don't need to install them.
- Windows SmartScreen may warn about an unrecognized app because the exe is not signed: choose **More info → Run anyway**.

## Installing from source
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

## Programs (Alt+Shift) and folders (Alt+Ctrl)
Press the keys together briefly and let go; the menu opens at your cursor.

| | |
|---|---|
| ![Alt+Shift: programs](docs/ekran/en_menu_programlar.png) | ![Alt+Ctrl: folders](docs/ekran/en_menu_klasorler.png) |

- **Programs:** click to open, **Ctrl+click to run as administrator**. You can add programs, shortcuts (`.lnk`) or any file.
- **Folders:** if Explorer is in front, the folder opens **in that same window** (Ctrl+click: new window). Otherwise a new window opens.
- **Adding programs:** Alt+Shift → **Add…** opens every app in the Start menu (Store apps included) in a searchable list; type "photoshop", for example, and pick it.
- **Explorer right-click:** right-click a program or shortcut and choose **Add to Fırıldak programs**, or right-click a folder (or the empty area inside one) and choose **Add to Fırıldak folders**. On Windows 11 these are under **Show more options** (Shift+right-click opens it directly). You can turn this off in Settings → General, which removes it from the registry.
- Windows does not let apps add items to the right-click menu in Start menu search. Use **Open file location** there: the shortcut is selected in Explorer, then right-click → Add to Fırıldak, or Alt+Shift → Add.
- You can also select files or a folder in Explorer and choose **Add** in the menu. With nothing selected, Alt+Ctrl → Add adds the folder that is open. You can also drag items onto Settings → **Programs** / **Folders**, where you can reorder and rename them.
- With more than 12 entries, the rest go into a **More** slice.
- If Alt+Shift switches your keyboard language in Windows, this shortcut takes its place. You can turn Alt+Shift or Alt+Ctrl off in Settings → General.

![Settings: Programs tab](docs/ekran/en_ayarlar_programlar.png)

## Crop / custom size
In the image menu, **Edit → Crop / Size…** opens a crop window: preset ratios (1:1, 16:9, 9:16…), rotation, output size and format. With several images selected, the same crop and scale can be applied to all of them. The original file is not changed.

![Crop window](docs/ekran/en_kirpma.png)

## Settings and interface language
Double-click the tray icon or right-click → **Settings…**. Change **Interface language** to switch between English and Turkish (Fırıldak restarts itself).

![Settings](docs/ekran/en_ayarlar.png)

## Using the menu
- Hover over a slice to open its submenu (outer ring); click to run the action.
- Keys `1`–`9` pick a slice, `Esc` closes, `Backspace` or a right-click closes the submenu.
- Combinations such as Alt+Tab, Alt+F4, Ctrl+Alt+Del and AltGr (`@`, `€`) work as usual. The menus open only on a short tap of the left Alt key alone (or together with Shift/Ctrl), released **without pressing any other key**.
- The menu does not open in full-screen apps (games, full-screen video). This can be turned off in Settings.

## Running manually (for developers)
```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\pythonw main.py      # to close the running instance: main.py --quit
```
ffmpeg is needed for audio conversion and MP3 downloads. If it is missing, Fırıldak offers to install it with winget (Settings → ffmpeg → **Install**; no admin rights needed). If you installed it yourself, add it to PATH or choose `ffmpeg.exe` in Settings.

For all YouTube qualities a JavaScript runtime is recommended: `winget install DenoLand.Deno`. It is used automatically when found.

For Instagram and Facebook content that requires signing in, choose the browser you are signed in with under Settings → **Use cookies from browser**.

## Building an exe
```
pip install pyinstaller
python derle.py         # dist\Firildak\Firildak.exe  (ffmpeg included)
python derle.py --ffmpeg <ffmpeg bin folder> --zip   # portable zip: dist\Firildak-<version>-portable-win64.zip
python derle.py --no-ffmpeg --zip                     # smaller zip without ffmpeg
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
The tests compare the menu tree with a reference (`tests/veri/menu_referans.json`) and check for missing translations, the keyboard hook's shortcut detection (with simulated key events), file operations and the windows. They never touch your real settings. If you changed the menu on purpose, refresh the reference with `python tests\menu_dokumu.py`.

## License
[MIT](LICENSE)
