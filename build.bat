@echo off
cd /d "%~dp0"
py -m pip install -r requirements.txt pyinstaller
py -m PyInstaller --noconsole --onefile --name DesktopSnow desktop_snow.py
echo.
echo Done. Your app is at dist\DesktopSnow.exe
pause
