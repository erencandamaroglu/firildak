@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title Fırıldak kurulum

echo.
echo  ===  Fırıldak kurulumu  ===
echo.

rem --- Python bul ---------------------------------------------------------
set "PY="
where py >nul 2>&1 && set "PY=py -3"
if not defined PY (
    where python >nul 2>&1 && set "PY=python"
)
if not defined PY (
    echo [HATA] Python bulunamadı. https://www.python.org/downloads/ adresinden Python 3.10+ kurun
    echo        ve kurulumda "Add python.exe to PATH" kutusunu işaretleyin.
    goto :end
)

rem --- Çalışan Fırıldak'ı kapat ------------------------------------------
call :stop_app

rem --- Sanal ortam ---------------------------------------------------------
if not exist ".venv\Scripts\python.exe" (
    echo [1/4] Sanal ortam oluşturuluyor ^(.venv^)...
    %PY% -m venv .venv
    if errorlevel 1 (
        echo [HATA] Sanal ortam oluşturulamadı.
        goto :end
    )
) else (
    echo [1/4] Sanal ortam zaten var.
)

echo [2/4] Paketler kuruluyor, bu birkaç dakika sürebilir...
".venv\Scripts\python.exe" -m pip install --upgrade pip --quiet --disable-pip-version-check
".venv\Scripts\python.exe" -m pip install -r requirements.txt --quiet --disable-pip-version-check
if errorlevel 1 (
    echo [HATA] Paketler kurulamadı. İnternet bağlantınızı kontrol edip tekrar deneyin.
    goto :end
)

rem --- ffmpeg ---------------------------------------------------------------
echo [3/4] ffmpeg kontrol ediliyor...
where ffmpeg >nul 2>&1
if errorlevel 1 (
    echo        ffmpeg bulunamadı. Ses/video dönüştürmek için gerekli.
    where winget >nul 2>&1
    if errorlevel 1 (
        echo        https://www.gyan.dev/ffmpeg/builds/ adresinden indirip Ayarlar'dan ffmpeg.exe yolunu seçin.
    ) else (
        choice /M "       winget ile ffmpeg kurulsun mu"
        if not errorlevel 2 winget install --id Gyan.FFmpeg -e --accept-source-agreements --accept-package-agreements
    )
) else (
    echo        ffmpeg bulundu.
)

rem --- Windows ile başlat + çalıştır ---------------------------------------
echo [4/4] Windows açılınca otomatik başlatma ayarlanıyor...
".venv\Scripts\python.exe" -c "from firildak.ayarlar import otomatik_baslatma_ayarla; otomatik_baslatma_ayarla(True)"
if errorlevel 1 (
    echo [UYARI] Otomatik başlatma ayarlanamadı.
) else (
    echo        Tamam: Fırıldak artık Windows açılınca kendiliğinden başlayacak.
)

start "" ".venv\Scripts\pythonw.exe" "%~dp0main.py"
echo.
echo  Kurulum tamamlandı, Fırıldak çalışıyor ^(sağ alttaki tepsi simgesi^).
echo  Bir dosya seçip ya da bir video linki kopyalayıp sol Alt'a bir kez basın.
echo.

:end
if not defined NOPAUSE pause
endlocal
exit /b

:stop_app
if exist ".venv\Scripts\python.exe" ".venv\Scripts\python.exe" "%~dp0main.py" --quit
rem Yedek: --quit komutunu bilmeyen eski sürümleri kapat
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { $_.Name -like 'python*' -and $_.CommandLine -and $_.CommandLine.Contains('%~dp0main.py') } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }" >nul 2>&1
exit /b
