#!/bin/bash
# 将 App、双击安装/卸载入口和使用说明一起打包为 GitHub Release 附件。
set -euo pipefail
PROJECT="$(cd "$(dirname "$0")/.." && pwd)"
APP="${1:-$PROJECT/dist/NaiwaDeleter.app}"
if [ ! -d "$APP" ]; then
  echo "找不到 App，请先运行 scripts/build_macos.sh。" >&2
  exit 1
fi
ARCH="$(/usr/bin/lipo -archs "$APP/Contents/MacOS/NaiwaDeleter")"
case "$ARCH" in
  x86_64|arm64) ;;
  *) echo "发布包需要单一原生架构，实际为：$ARCH" >&2; exit 1 ;;
esac
OUTPUT="$PROJECT/dist/releases"
PACKAGE_NAME="NaiwaDeleter-macOS-$ARCH"
mkdir -p "$OUTPUT" "$PROJECT/build"
STAGING="$(mktemp -d "$PROJECT/build/macos-release.XXXXXX")"
trap 'rm -rf "$STAGING"' EXIT
PACKAGE="$STAGING/$PACKAGE_NAME"
mkdir -p "$PACKAGE/scripts"
/usr/bin/ditto "$APP" "$PACKAGE/NaiwaDeleter.app"
cp "$PROJECT/scripts/install_macos_quick_action.sh" "$PROJECT/scripts/uninstall_macos_quick_action.sh" "$PACKAGE/scripts/"
cp "$PROJECT/scripts/macos-release/Install Finder Menu.command" "$PROJECT/scripts/macos-release/Uninstall Finder Menu.command" "$PROJECT/scripts/macos-release/README-使用说明.txt" "$PACKAGE/"
chmod 755 "$PACKAGE/Install Finder Menu.command" "$PACKAGE/Uninstall Finder Menu.command"
/usr/bin/codesign --verify --deep --strict "$PACKAGE/NaiwaDeleter.app"
COPYFILE_DISABLE=1 /usr/bin/ditto --norsrc --noextattr -c -k --keepParent "$PACKAGE" "$OUTPUT/$PACKAGE_NAME.zip"
(cd "$OUTPUT" && /usr/bin/shasum -a 256 "$PACKAGE_NAME.zip" > "$PACKAGE_NAME.zip.sha256")
echo "发布包已生成：$OUTPUT/$PACKAGE_NAME.zip"
