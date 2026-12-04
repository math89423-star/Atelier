#!/usr/bin/env bash
# dsh 运行时管理 —— dsh 版本与后端镜像解耦。
#
# 背景：dsh CLI 原先由 backend 镜像构建期 `npm i -g` 装死，升级 dsh 要重建整个后端镜像
# （重装 600+ 包 + node24 apt 层）。本脚本把 dsh 装到宿主 dsh-runtime/<版本>/ 目录，
# 容器只挂载该目录并按 DSH_VERSION 选版本 —— 升版本 = 宿主装一次 + 改 env + 重启容器，
# 不碰镜像、不动 Flask。
#
# 每版本目录自带完整的 @deepseek-ai/* bundle（profile 的 dsh-base/dsh-headless 从这里解析），
# 所以不同版本的 bundle 互不干扰。
#
# 用法：
#   scripts/dsh-runtime.sh install <版本>    装一个版本（幂等）
#   scripts/dsh-runtime.sh list              列已装版本
#   scripts/dsh-runtime.sh status [版本]     看某版本状态（默认 DSH_VERSION）
#   scripts/dsh-runtime.sh use <版本>        切默认版本（写 .env 的 DSH_VERSION）
set -u

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
RUNTIME_DIR="$ROOT/dsh-runtime"
DSH_HOME_DIR="$ROOT/dsh-home"
# 宿主 node 的 ABI 需与容器内 node 一致（两者同为 node 24 → modules ABI 137）
NODE_ABI_MIN=137

die() { echo "✗ $*" >&2; exit 1; }

# 该版本的 @deepseek-ai 包根
ai_base_of() {
  local ver="$1"
  echo "$RUNTIME_DIR/$ver/lib/node_modules/@deepseek-ai/dsh/node_modules/@deepseek-ai"
}

# 该版本的 dsh 可执行文件
bin_of() {
  echo "$RUNTIME_DIR/$1/bin/dsh"
}

# 从 .env 读当前 DSH_VERSION（未设则用 default）
current_version() {
  local v=""
  [ -f "$ROOT/.env" ] && v="$(grep -E '^DSH_VERSION=' "$ROOT/.env" 2>/dev/null | head -1 | cut -d= -f2- | tr -d '"'"'"' \r')"
  echo "${v:-0.2.0-rc.2}"
}

check_prereq() {
  command -v node >/dev/null 2>&1 || die "宿主缺 node（装 dsh 需要）"
  command -v npm >/dev/null 2>&1 || die "宿主缺 npm"
  local abi
  abi="$(node -p 'process.versions.modules' 2>/dev/null || echo 0)"
  [ "$abi" -ge "$NODE_ABI_MIN" ] || die "宿主 node ABI=$abi < $NODE_ABI_MIN（需 node 24+），装出的原生模块在容器里跑不了"
  [ -d "$DSH_HOME_DIR" ] || die "缺 $DSH_HOME_DIR（dsh 家目录）：先 cmd.bash start 建出来"
}

install_dsh() {
  local ver="$1"
  local prefix="$RUNTIME_DIR/$ver"
  check_prereq

  if [ ! -x "$(bin_of "$ver")" ]; then
    echo "→ 安装 dsh@$ver 到 $prefix（首次约 1 分钟）"
    rm -rf "$prefix"
    mkdir -p "$prefix"
    npm i -g --prefix "$prefix" "@deepseek-ai/dsh@$ver" --no-audit --no-fund \
      || die "npm i 失败（网络？版本号不存在？）"
  else
    echo "→ dsh@$ver 已装在 $prefix，跳过安装"
  fi

  # bundle 自检：profile 的 dsh-base/dsh-headless 从这里解析，缺了就等于没装
  local base; base="$(ai_base_of "$ver")"
  for pkg in dsh-base dsh-headless; do
    [ -d "$base/$pkg" ] || die "bundle 缺失：$base/$pkg（安装不完整，重装该版本）"
  done

  echo "✓ dsh@$ver 就绪"
}

case "${1:-status}" in
  install)
    [ -n "${2:-}" ] || die "用法：scripts/dsh-runtime.sh install <版本>"
    install_dsh "$2";;
  list)
    echo "已装版本（$RUNTIME_DIR）："
    if [ -d "$RUNTIME_DIR" ]; then
      for d in "$RUNTIME_DIR"/*/; do
        [ -d "$d" ] || continue
        v="$(basename "$d")"
        if [ -x "$d/bin/dsh" ]; then
          printf "  %-16s %s\n" "$v" "$("$d/bin/dsh" --version 2>/dev/null | head -1)"
        else
          printf "  %-16s (不完整)\n" "$v"
        fi
      done
    fi
    echo "当前 DSH_VERSION：$(current_version)";;
  status)
    ver="${2:-$(current_version)}"
    base="$(ai_base_of "$ver")"
    [ -d "$base" ] || die "版本 $ver 未装：$base"
    ( cd "$RUNTIME_DIR/$ver" && PATH="$RUNTIME_DIR/$ver/bin:/usr/bin:/bin" \
        DSH_HOME="$DSH_HOME_DIR" DSH_AI_BASE="$base" \
        "$RUNTIME_DIR/$ver/bin/dsh" --version );;
  use)
    [ -n "${2:-}" ] || die "用法：scripts/dsh-runtime.sh use <版本>"
    [ -x "$(bin_of "$2")" ] || die "版本 $2 未装：先 scripts/dsh-runtime.sh install $2"
    touch "$ROOT/.env"
    if grep -qE '^DSH_VERSION=' "$ROOT/.env"; then
      sed -i "s|^DSH_VERSION=.*|DSH_VERSION=$2|" "$ROOT/.env"
    else
      echo "DSH_VERSION=$2" >> "$ROOT/.env"
    fi
    echo "✓ DSH_VERSION → $2（cmd.bash restart 后生效）";;
  *) echo "用法: scripts/dsh-runtime.sh {install <版本>|list|status [版本]|use <版本>}"; exit 1;;
esac
