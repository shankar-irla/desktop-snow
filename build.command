#!/bin/bash
cd "$(dirname "$0")"
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt pyinstaller
pyinstaller --noconfirm --windowed --name DesktopSnow desktop_snow.py
echo "Done. Your app is dist/DesktopSnow.app"
