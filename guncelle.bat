@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title Fırıldak güncelleme

echo.
echo  ===  Fırıldak güncelleniyor  ===
echo.
if not exist ".venv\Scripts\python.exe" (
    echo Fırıldak henüz kurulmamış, kurulum başlatılıyor...
    call kur.bat
    goto :end
)

echo [1/3] Fırıldak kapatılıyor...
if exist ".venv\Scripts\python.exe" ".venv\Scripts\python.exe" "%~dp0main.py" --quit
rem Yedek: --quit komutunu bilmeyen eski sürümleri kapat
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { $_.Name -like 'python*' -and $_.CommandLine -and $_.CommandLine.Contains('%~dp0main.py') } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }" >nul 2>&1

echo [2/3] Kod güncelleniyor...
if exist ".git" (
    where git >nul 2>&1
    if errorlevel 1 (
        echo        git bulunamadı, kod güncellemesi atlandı.
    ) else (
        git pull --ff-only
        if errorlevel 1 echo [UYARI] git pull başarısız. Yerelde değiştirilmiş dosyalar olabilir.
    )
) else (
    echo        Bu klasör bir git deposu değil, kod güncellemesi atlandı.
)

echo [3/3] Paketler güncelleniyor ^(yt-dlp dahil^)...
".venv\Scripts\python.exe" -m pip install --upgrade pip --quiet --disable-pip-version-check
".venv\Scripts\python.exe" -m pip install --upgrade -r requirements.txt --quiet --disable-pip-version-check
if errorlevel 1 echo [UYARI] Bazı paketler güncellenemedi.

rem Otomatik başlatma kaydını bu klasöre göre tazele
".venv\Scripts\python.exe" -c "from app.config import set_autostart, is_autostart_enabled; is_autostart_enabled() and set_autostart(True)"

start "" ".venv\Scripts\pythonw.exe" "%~dp0main.py"
echo.
echo  Güncelleme tamamlandı, Fırıldak yeniden başlatıldı.
echo.

:end
if not defined NOPAUSE pause
endlocal
