@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
    echo Fırıldak henüz kurulmamış, kurulum başlatılıyor...
    call kurulum.bat
    exit /b
)
rem Zaten çalışıyorsa yeni örnek kapanır ve Ayarlar penceresini açar.
start "" ".venv\Scripts\pythonw.exe" "%~dp0main.py"
