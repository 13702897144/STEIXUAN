#!/usr/bin/env bash
# WatchForge — macOS 客户端打包脚本
# 必须在 macOS 上运行（electron-builder 的 dmg/zip 目标依赖 macOS 原生工具）。
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/desktop"

echo "==> 安装依赖"
npm install --no-audit --no-fund

echo "==> 构建 macOS 客户端（x64 + arm64）"
npx electron-builder --mac --x64 --arm64

echo "==> 产物"
ls -lh "$ROOT/dist/desktop"
echo "完成：WatchForge-<version>-x64.dmg / WatchForge-<version>-arm64.dmg"
