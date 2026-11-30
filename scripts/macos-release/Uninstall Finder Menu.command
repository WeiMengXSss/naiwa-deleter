#!/bin/bash
set -euo pipefail
PACKAGE_DIR="$(cd "$(dirname "$0")" && pwd)"
/bin/bash "$PACKAGE_DIR/scripts/uninstall_macos_quick_action.sh"
echo "Finder 右键菜单已移除。可从菜单栏退出奶蛙，再把 App 移到废纸篓。"
