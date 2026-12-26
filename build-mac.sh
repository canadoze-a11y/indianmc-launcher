#!/bin/bash
# Build "IndianMC Launcher.app" on macOS (Python 3.10+, Tkinter included in python.org build)
set -e
cd "$(dirname "$0")"
command -v python3 >/dev/null || { echo "Install Python from https://www.python.org/downloads/macos/"; exit 1; }
python3 -c "import tkinter" || { echo "Tkinter missing - use python.org Python, not Homebrew-only"; exit 1; }
python3 -m pip install --upgrade pyinstaller pillow certifi
# .icns from icon.png
if command -v iconutil >/dev/null && [ -f icon.png ]; then
  rm -rf icon.iconset && mkdir icon.iconset
  for s in 16 32 64 128 256 512; do
    sips -z $s $s icon.png --out icon.iconset/icon_${s}x${s}.png >/dev/null
    sips -z $((s*2)) $((s*2)) icon.png --out icon.iconset/icon_${s}x${s}@2x.png >/dev/null
  done
  iconutil -c icns icon.iconset -o icon.icns || true
fi
python3 -m PyInstaller --noconfirm --clean IndianMC-Launcher.spec
echo ""
echo "DONE: dist/IndianMC Launcher.app"
echo "Drag to Applications. First open: right-click > Open (unsigned app)."
open dist 2>/dev/null || true
