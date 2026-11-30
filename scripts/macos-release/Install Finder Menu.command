#!/bin/bash
# 双击安装 Finder 快速操作；优先使用已经复制到「应用程序」的 App。
set -euo pipefail
PACKAGE_DIR="$(cd "$(dirname "$0")" && pwd)"
TARGET=""
for candidate in "/Applications/NaiwaDeleter.app" "$HOME/Applications/NaiwaDeleter.app" "$PACKAGE_DIR/NaiwaDeleter.app"; do
  if [ -d "$candidate" ]; then
    TARGET="$candidate"
    break
  fi
done
if [ -z "$TARGET" ]; then
  echo "找不到 NaiwaDeleter.app，请先解压完整安装包。" >&2
  exit 1
fi
/bin/bash "$PACKAGE_DIR/scripts/install_macos_quick_action.sh" "$TARGET"
/usr/bin/open -a "$TARGET"
echo "安装完成。现在可以在 Finder 里右键文件 → 快速操作 → 召唤奶蛙吃掉它。"
