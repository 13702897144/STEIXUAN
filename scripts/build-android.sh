#!/usr/bin/env bash
# WatchForge — Android APK 打包脚本
# 依赖：JDK 17、Android SDK（platforms;android-34 + build-tools;34.0.0）、Gradle 8.7
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SDK="${WATCHFORGE_SDK:-$ROOT/_sdk}"

export JAVA_HOME="${JAVA_HOME:-$SDK/jdk-17.0.21.1+2}"
export ANDROID_HOME="${ANDROID_HOME:-$SDK/android-sdk}"
export ANDROID_SDK_ROOT="$ANDROID_HOME"

GRADLE="${GRADLE_BIN:-$SDK/gradle-8.7/bin/gradle}"
cd "$ROOT/android"

echo "==> 构建 release APK"
"$GRADLE" assembleRelease --no-daemon --console=plain

echo "==> 产物"
ls -lh app/build/outputs/apk/release/
