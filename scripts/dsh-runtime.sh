#!/usr/bin/env bash
# dsh 运行时管理 —— 运行时打进各项目自己的后端镜像，不再装到宿主。
#
# 背景：dsh CLI 由 backend/Dockerfile 的 dsh-runtime 阶段在构建期安装到
# /opt/dsh/<版本>，容器直接用镜像内的一份。升版本 = 用 --build-arg 重建镜像 +
# 改 .env 的 DSH_VERSION + 重启容器；容器不再挂载宿主 dsh-runtime/。
#
# 用法：
#   scripts/dsh-runtime.sh install <版本>    用该版本重建后端镜像（幂等）
#   scripts/dsh-runtime.sh list              列镜像内已带的版本
#   scripts/dsh-runtime.sh status [版本]     在镜像里跑 dsh --version（默认 DSH_VERSION）
#   scripts/dsh-runtime.sh use <版本>        切默认版本（写 .env 的 DSH_VERSION，需重建）
set -u

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SERVICE=atelier-backend

die() { echo "✗ $*" >&2; exit 1; }

current_version() {
  local v=""
  [ -f "$ROOT/.env" ] && v="$(grep -E '^DSH_VERSION=' "$ROOT/.env" 2>/dev/null | head -1 | cut -d= -f2- | tr -d '"'"'"' \r')"
  echo "${v:-0.2.2-rc.5}"
}

# 在镜像里执行命令，不依赖容器是否在跑
in_image() {
  (cd "$ROOT" && docker compose run --rm --no-deps --entrypoint sh "$SERVICE" -c "$1")
}

install_dsh() {
  local ver="$1"
  echo "→ 用 dsh@$ver 重建 $SERVICE 镜像（构建期装到 /opt/dsh/$ver）"
  (cd "$ROOT" && docker compose build --build-arg "DSH_VERSION=$ver" "$SERVICE") \
    || die "镜像构建失败（网络？版本号不存在？）"
  echo "✓ 镜像内 dsh@$ver 就绪（.env 当前为 $(current_version)；切换用 use，然后 cmd.bash restart）"
}

case "${1:-status}" in
  install)
    [ -n "${2:-}" ] || die "用法：scripts/dsh-runtime.sh install <版本>"
    install_dsh "$2";;
  list)
    echo "镜像内已带版本（/opt/dsh）："
    in_image 'ls -1 /opt/dsh' || die "读取镜像失败（先确认镜像已构建）"
    echo "当前 DSH_VERSION：$(current_version)";;
  status)
    ver="${2:-$(current_version)}"
    in_image "test -x /opt/dsh/$ver/bin/dsh || { echo '✗ 镜像内没有 dsh@$ver（先 install）'; exit 1; }; /opt/dsh/$ver/bin/dsh --version";;
  use)
    [ -n "${2:-}" ] || die "用法：scripts/dsh-runtime.sh use <版本>"
    touch "$ROOT/.env"
    if grep -qE '^DSH_VERSION=' "$ROOT/.env"; then
      sed -i "s|^DSH_VERSION=.*|DSH_VERSION=$2|" "$ROOT/.env"
    else
      echo "DSH_VERSION=$2" >> "$ROOT/.env"
    fi
    echo "✓ DSH_VERSION → $2（镜像内没有就先 install $2；然后 cmd.bash restart）";;
  *) echo "用法: scripts/dsh-runtime.sh {install <版本>|list|status [版本]|use <版本>}"; exit 1;;
esac
