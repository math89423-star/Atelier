#!/usr/bin/env bash
# 构建完整内置版 Atelier APK（旧的远程薄壳脚本保留在 build-thin.sh）。
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec bash "$HERE/full/build.sh" "$@"
