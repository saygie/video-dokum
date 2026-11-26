@echo off
cd /d "%~dp0"
python -m venv .venv
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
echo Kurulum tamamlandi. Baslat.cmd ile acin.
pause
exit /b 0
:failed
echo Kurulum tamamlanamadi. Python 3.11+ ve internet baglantisini kontrol edin.
pause
exit /b 1
