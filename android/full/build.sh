#!/usr/bin/env bash
# 构建完整内置版 Atelier APK（Chaquopy Python/Flask + Node/dsh 引擎 + 前端 dist）。
#
# 前置（本机已备好，均不入库）：
#   frontend/dist/                        前端构建产物
#   android/full/.work/{engine,backend,dsh-home}.zip
#   android/full/app/src/main/jniLibs/arm64-v8a/  （缺省时从 DSH-Android 复制）
# 产物：android/Atelier-<versionName>.apk（如 Atelier-1.0.0.apk，v1+v2+v3 签名）。
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
APP="$HERE/app/src/main"

if [ ! -f "$ROOT/frontend/dist/index.html" ]; then
  echo "缺少 frontend/dist，先执行：cd frontend && npm ci && npm run build" >&2
  exit 1
fi
rm -rf "$APP/assets/dist"
mkdir -p "$APP/assets/dist"
cp -a "$ROOT/frontend/dist/." "$APP/assets/dist/"

mkdir -p "$APP/assets/local"
for z in engine.zip backend.zip dsh-home.zip; do
  if [ -f "$HERE/.work/$z" ]; then
    cp -a "$HERE/.work/$z" "$APP/assets/local/$z"
  fi
  [ -f "$APP/assets/local/$z" ] || { echo "缺少资源包 $HERE/.work/$z" >&2; exit 1; }
done

JNI="$APP/jniLibs/arm64-v8a"
if [ ! -f "$JNI/libdshnode.so" ]; then
  SRC_JNI="${DSH_ANDROID_NATIVE_DIR:-$ROOT/../tools/DSH-Android/toolchains/out/jniLibs/arm64-v8a}"
  mkdir -p "$JNI"
  for f in libnode.so libdshnode.so libc++_shared.so libdsh_flock.so libdsh_pty.so librg.so; do
    cp -a "$SRC_JNI/$f" "$JNI/$f"
  done
fi

export JAVA_HOME="${JAVA_HOME:-$HOME/opt/jdk-21}"
(cd "$HERE" && ./gradlew :app:assembleDebug --console=plain)

BT="${ANDROID_BUILD_TOOLS:-$HOME/Android/Sdk/build-tools/36.0.0}"
KS="${ATELIER_ANDROID_KEYSTORE:-$ROOT/android/atelier-debug.keystore}"
if [ ! -f "$KS" ]; then
  "$JAVA_HOME/bin/keytool" -genkeypair -keystore "$KS" -alias atelier \
    -storepass atelier -keypass atelier \
    -dname "CN=Atelier, OU=L-Port, O=Atelier, L=Chengdu, ST=Sichuan, C=CN" \
    -keyalg RSA -keysize 2048 -validity 10000
fi
TMP_ALIGNED="${TMPDIR:-/tmp}/atelier-full-aligned.apk"
"$BT/zipalign" -f 4 "$HERE/app/build/outputs/apk/debug/app-debug.apk" "$TMP_ALIGNED"
VERSION="$(sed -n 's/.*versionName = "\([^"]*\)".*/\1/p' "$HERE/app/build.gradle.kts" | head -1)"
[ -n "$VERSION" ] || { echo "无法读取 versionName" >&2; exit 1; }
OUT="$ROOT/android/Atelier-${VERSION}.apk"
"$BT/apksigner" sign \
  --ks "$KS" --ks-pass pass:atelier --key-pass pass:atelier --ks-key-alias atelier \
  --v1-signing-enabled true --v2-signing-enabled true --v3-signing-enabled true \
  --out "$OUT" "$TMP_ALIGNED"
"$BT/apksigner" verify --print-certs "$OUT" >/dev/null
echo "apk: $OUT ($(du -h "$OUT" | cut -f1))"
sha256sum "$OUT"
