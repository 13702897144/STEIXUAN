#!/usr/bin/env bash
# WatchForge — iOS App 打包脚本
# 必须在 macOS + Xcode 上运行。
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/ios"

SCHEME="WatchForge"
ARCHIVE="$ROOT/ios/build/WatchForge.xcarchive"
EXPORT_DIR="$ROOT/ios/build/ipa"

echo "==> 检查签名配置（请先在 Xcode 中打开工程设置 Team）"
xcodebuild -project WatchForge.xcodeproj -scheme "$SCHEME" -showBuildSettings \
  | grep -E "DEVELOPMENT_TEAM|PRODUCT_BUNDLE_IDENTIFIER" || true

echo "==> Archive"
xcodebuild -project WatchForge.xcodeproj \
  -scheme "$SCHEME" \
  -configuration Release \
  -destination 'generic/platform=iOS' \
  -archivePath "$ARCHIVE" \
  archive

echo "==> Export IPA"
mkdir -p "$EXPORT_DIR"
xcodebuild -exportArchive \
  -archivePath "$ARCHIVE" \
  -exportOptionsPlist "$ROOT/ios/ExportOptions.plist" \
  -exportPath "$EXPORT_DIR"

echo "==> 产物"
ls -lh "$EXPORT_DIR"
