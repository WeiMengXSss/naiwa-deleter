#!/bin/bash
# 打包 macOS App：dist/NaiwaDeleter.app + dist/NaiwaDeleter-macOS.zip
# 用法：bash scripts/build_macos.sh
set -euo pipefail
cd "$(dirname "$0")/.."

PYTHON="${PYTHON:-python3}"
"$PYTHON" -m pip install -r requirements.txt
ROOT="$(pwd)"
"$PYTHON" -m PyInstaller --noconfirm --clean --windowed \
    --name NaiwaDeleter \
    --icon "$ROOT/assets/icon.icns" \
    --add-data "$ROOT/assets/naiwa:assets/naiwa" \
    --add-data "$ROOT/assets/audio/naiwa_laugh.wav:assets/audio" \
    --add-data "$ROOT/assets/icon.png:assets" \
    --hidden-import send2trash \
    --distpath "$ROOT/dist" --workpath "$ROOT/build/work" --specpath "$ROOT/build" \
    "$ROOT/main.py"

APP="dist/NaiwaDeleter.app"
# 这只是个右键菜单唤起的小工具，不在 Dock 里显示图标
/usr/libexec/PlistBuddy -c "Add :LSUIElement bool true" "$APP/Contents/Info.plist" 2>/dev/null \
  || /usr/libexec/PlistBuddy -c "Set :LSUIElement true" "$APP/Contents/Info.plist"

rm -f dist/NaiwaDeleter-macOS.zip
ditto -c -k --keepParent "$APP" dist/NaiwaDeleter-macOS.zip

echo
echo "打包完成：$APP（同时压缩为 dist/NaiwaDeleter-macOS.zip）"
echo "接下来安装 Finder 快速操作：bash scripts/install_macos_quick_action.sh"