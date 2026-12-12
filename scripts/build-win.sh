#!/usr/bin/env bash
# WatchForge — Windows 客户端打包脚本（可在 Windows Git Bash 运行）
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/desktop"

echo "==> 安装依赖"
npm install --no-audit --no-fund

echo "==> 构建 Windows 客户端（NSIS 安装包 + 便携版）"
npx electron-builder --win --x64

echo "==> 产物"
ls -lh "$ROOT/dist/desktop"
