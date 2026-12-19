#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
SDK="${ANDROID_HOME:-$HOME/Android/Sdk}"
BUILD_TOOLS="${BUILD_TOOLS:-$SDK/build-tools/36.0.0}"
PLATFORM="${PLATFORM:-$SDK/platforms/android-37.2/android.jar}"
JAVA_HOME="${JAVA_HOME:-$HOME/opt/jdk-17}"
export JAVA_HOME
export PATH="$JAVA_HOME/bin:$PATH"

if [[ ! -f "$PLATFORM" ]]; then
  echo "missing android.jar: $PLATFORM" >&2
  exit 1
fi
if [[ ! -x "$BUILD_TOOLS/aapt2" ]]; then
  echo "missing aapt2: $BUILD_TOOLS" >&2
  exit 1
fi

rm -rf "$ROOT/build"
mkdir -p "$ROOT/build/gen" "$ROOT/build/classes" "$ROOT/build/dex" "$ROOT/assets"

if [[ ! -f "$ROOT/../frontend/dist/index.html" ]]; then
  echo "missing frontend dist; run: cd ../frontend && npm run build" >&2
  exit 1
fi
rm -rf "$ROOT/assets/dist"
cp -a "$ROOT/../frontend/dist" "$ROOT/assets/dist"

"$BUILD_TOOLS/aapt2" compile --dir "$ROOT/res" -o "$ROOT/build/res.zip"
"$BUILD_TOOLS/aapt2" link \
  -o "$ROOT/build/app-unsigned.apk" \
  -I "$PLATFORM" \
  --manifest "$ROOT/AndroidManifest.xml" \
  --java "$ROOT/build/gen" \
  --custom-package studio.lport.atelier \
  --min-sdk-version 26 \
  --target-sdk-version 36 \
  --auto-add-overlay \
  -A "$ROOT/assets" \
  "$ROOT/build/res.zip"

javac -source 17 -target 17 \
  -classpath "$PLATFORM" \
  -d "$ROOT/build/classes" \
  $(find "$ROOT/java" -name '*.java' -print)

jar cf "$ROOT/build/classes.jar" -C "$ROOT/build/classes" .
"$BUILD_TOOLS/d8" --lib "$PLATFORM" --min-api 26 --output "$ROOT/build/dex" "$ROOT/build/classes.jar"

(
  cd "$ROOT/build"
  cp app-unsigned.apk app-with-dex.apk
  python3 - "$ROOT/build/app-with-dex.apk" "$ROOT/build/dex/classes.dex" <<'PY'
import sys
import zipfile

apk, dex = sys.argv[1], sys.argv[2]
with zipfile.ZipFile(apk, "a", compression=zipfile.ZIP_DEFLATED) as z:
    z.write(dex, "classes.dex")
PY
  "$BUILD_TOOLS/zipalign" -f 4 app-with-dex.apk app-aligned.apk
)

VERSION="$(sed -n 's/.*android:versionName="\([^"]*\)".*/\1/p' "$ROOT/AndroidManifest.xml" | head -1)"
VERSION="${VERSION:-1.0.0}"
KEYSTORE="$ROOT/atelier-debug.keystore"
if [[ ! -f "$KEYSTORE" ]]; then
  keytool -genkeypair \
    -keystore "$KEYSTORE" \
    -alias atelier \
    -storepass atelier \
    -keypass atelier \
    -dname "CN=Atelier, OU=L-Port, O=Atelier, L=Chengdu, ST=Sichuan, C=CN" \
    -keyalg RSA \
    -keysize 2048 \
    -validity 10000
fi

"$BUILD_TOOLS/apksigner" sign \
  --ks "$KEYSTORE" \
  --ks-pass pass:atelier \
  --key-pass pass:atelier \
  --out "$ROOT/Atelier-${VERSION}-thin.apk" \
  "$ROOT/build/app-aligned.apk"

"$BUILD_TOOLS/apksigner" verify --print-certs "$ROOT/Atelier-${VERSION}-thin.apk"
echo "--- badging ---"
"$BUILD_TOOLS/aapt2" dump badging "$ROOT/Atelier-${VERSION}-thin.apk" | head -8
echo "apk: $ROOT/Atelier-${VERSION}-thin.apk"
