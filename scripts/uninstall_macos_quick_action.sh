#!/bin/bash
# 卸载 macOS 的 Finder 快速操作。
set -euo pipefail
NAME="召唤奶蛙吃掉它"
WORKFLOW="$HOME/Library/Services/$NAME.workflow"
OLD_WORKFLOW="$HOME/Library/Services/召唤奶蛙摧毁.workflow"
rm -rf "$WORKFLOW"
rm -rf "$OLD_WORKFLOW"
/System/Library/CoreServices/pbs -flush 2>/dev/null || true
echo "已移除：$WORKFLOW"
