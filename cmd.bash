#!/usr/bin/env bash
# Atelier 运维入口（容器模式）
#   cmd.bash start          拉起容器（不构建，镜像缺失时报错，用 rebuild 先建）
#   cmd.bash rebuild        构建镜像并重建容器
#   cmd.bash restart        只重启容器（不构建）
#   cmd.bash stop           停容器（数据卷保留）
#   cmd.bash status         容器状态 + 后端健康
#   cmd.bash logs [backend|frontend]   看容器日志（默认 backend）
#   cmd.bash build          只构建镜像不启动
#   cmd.bash test [参数]    快版测试（容器内跑，跳过 test_agent.py；会写测试数据）
#   cmd.bash dsh list       镜像内已带的 dsh 版本 + 当前使用版本
#   cmd.bash dsh install <版本>   用该版本重建后端镜像（镜像内置，不装宿主）
#   cmd.bash dsh use <版本>       切换默认 dsh 版本（写 .env 的 DSH_VERSION）
#   cmd.bash dsh status [版本]    在镜像里看版本状态
set -u
ROOT="$(cd "$(dirname "$0")" && pwd)"

preflight() {
  # 首次部署三件套：只提醒/建目录，不拦流程
  [ -d "$ROOT/dsh-home" ] || { mkdir -p "$ROOT/dsh-home"; echo "已建 dsh-home/（空）：把宿主 ~/.dsh/{profiles,.credentials.yaml} 拷进去后再 restart，dsh 会话才可用"; }
  [ -f "$ROOT/.env" ] || echo "提醒：缺 .env（cp .env.example .env 填 OPENCODE_API_KEY，不填则 LLM 全走本地模板回退）"
  # dsh CLI 打进后端镜像（/opt/dsh/<版本>），容器不再挂载宿主目录：
  # 镜像里没有 .env 指定的版本 → 后端起得来但一调 agent 就报 dsh binary not found。
  local ver img_ver
  ver="$(grep -E '^DSH_VERSION=' "$ROOT/.env" 2>/dev/null | head -1 | cut -d= -f2- | tr -d '"'"'"' \r')"
  ver="${ver:-0.2.2-rc.5}"
  img_ver="$(docker image inspect --format '{{index .Config.Labels "dsh.version"}}' atelier-atelier-backend:latest 2>/dev/null || true)"
  [ "$img_ver" = "$ver" ] || echo "提醒：镜像内 dsh 版本（${img_ver:-未知}）≠ DSH_VERSION=$ver → 跑 cmd.bash dsh install $ver 后 rebuild"
  # 技能只从 Agent-Skills 拉取；源缺失或清单不合法时直接停，不带着旧副本启动。
  echo "同步 Agent-Skills 技能..."
  bash "$ROOT/scripts/sync-skills.sh" || { echo "技能同步失败，已停止"; exit 1; }
}

health() {
  if curl -sf --max-time 5 http://127.0.0.1:5001/api/health >/dev/null 2>&1; then echo "后端健康 OK :5001"; else echo "后端未就绪（看日志：cmd.bash logs backend）"; fi
}

dsh_cmd() {
  case "${1:-list}" in
    list)       "$ROOT/scripts/dsh-runtime.sh" list;;
    install)    [ -n "${2:-}" ] || { echo "用法: cmd.bash dsh install <版本>"; return 1; }
                 "$ROOT/scripts/dsh-runtime.sh" install "$2";;
    use)        [ -n "${2:-}" ] || { echo "用法: cmd.bash dsh use <版本>"; return 1; }
                 "$ROOT/scripts/dsh-runtime.sh" use "$2";;
    status)     "$ROOT/scripts/dsh-runtime.sh" status "${2:-}";;
    *) echo "用法: cmd.bash dsh {list|install <版本>|use <版本>|status [版本]}"; return 1;;
  esac
}

case "${1:-status}" in
  start)
    preflight
    (cd "$ROOT" && docker compose up -d)
    for _ in 1 2 3 4 5 6; do sleep 3; curl -sf --max-time 3 http://127.0.0.1:5001/api/health >/dev/null 2>&1 && break; done
    health
    echo "前端地址 http://127.0.0.1:5174";;
  stop)
    (cd "$ROOT" && docker compose down)
    echo "已停（数据在 ./backend/data，dsh 会话在 ./dsh-home，均保留）";;
  rebuild)
    preflight
    (cd "$ROOT" && docker compose up --build -d --force-recreate)
    for _ in 1 2 3 4 5 6; do sleep 3; curl -sf --max-time 3 http://127.0.0.1:5001/api/health >/dev/null 2>&1 && break; done
    health
    echo "前端地址 http://127.0.0.1:5174";;
  restart)
    (cd "$ROOT" && docker compose restart)
    for _ in 1 2 3 4 5 6; do sleep 3; curl -sf --max-time 3 http://127.0.0.1:5001/api/health >/dev/null 2>&1 && break; done
    health;;
  status)
    (cd "$ROOT" && docker compose ps)
    health;;
  logs)
    # 对外仍用 backend/frontend 这两个友好名，内部映射到 compose service 名
    # （service 名是 suli-anime-backend，见 compose 里改名理由）。
    case "${2:-backend}" in
      backend)  svc="suli-anime-backend";;
      frontend) svc="frontend";;
      *)        svc="$2";;
    esac
    (cd "$ROOT" && docker compose logs --tail=80 "$svc");;
  build)
    (cd "$ROOT" && docker compose build);;
  test)
    cid="$(cd "$ROOT" && docker compose ps -q suli-anime-backend)"
    [ -n "$cid" ] || { echo "后端容器未运行：先 cmd.bash start"; exit 1; }
    img="$(docker inspect -f '{{.Config.Image}}' "$cid")"
    lport="${LPORT_LIB_PATH:-$ROOT/.local/lport-lib}"
    lport_mount=()
    if [ -d "$lport" ]; then
      lport_mount=(-v "$lport:/lport-lib")
    else
      echo "提醒：L-Port 素材库不存在（$lport），涉及 L-Port 的用例会失败"
    fi
    echo "测试会写 backend/data 的测试记录，正式演示集不动"
    # 仓库整体挂到 /workspace 跑，测试里的 Path(__file__).parents[1] 才是仓库根；
    # 之前拷到 /tmp 会让静态断言去找 /tmp/frontend、/tmp/backend，批量假失败。
    docker run --rm \
      --network "container:$cid" \
      -v "$ROOT:/workspace" \
      "${lport_mount[@]}" \
      -v "/usr/bin/git:/usr/bin/git:ro" \
      -e Suli_BASE=http://127.0.0.1:5001 \
      -e LPORT_LIB=/lport-lib \
      -e PYTHONDONTWRITEBYTECODE=1 \
      -e GIT_CONFIG_COUNT=1 \
      -e GIT_CONFIG_KEY_0=safe.directory \
      -e GIT_CONFIG_VALUE_0=/workspace \
      --entrypoint sh \
      "$img" -c '
        cd /workspace
        exec python -m pytest test -q --ignore=test/test_agent.py -p no:cacheprovider "$@"
      ' sh "${@:2}"
    ;;
  dsh)
    dsh_cmd "${2:-list}" "${3:-}";;
  check)
    # 推送前自检：扫敏感物 + 核对 gitignore 覆盖 + 列待推规模
    "$ROOT/scripts/pre-push-check.sh" "${2:-}";;
  push)
    # 自检 → 有命中就停下让人确认 → 推送（只推已跟踪 + 已 add 的，不自动 add 全部）
    "$ROOT/scripts/pre-push-check.sh" || { echo "自检未过，已停下"; exit 1; }
    echo
    # 交互确认：非交互 shell（无 tty）时 read 会直接失败 → 视为取消，不盲推
    ans=""
    if [ -t 0 ]; then
      read -r -p "确认推送？(y/N) " ans || ans=""
    else
      echo "非交互环境，不自动推送（要推请直接 git push）"
      exit 1
    fi
    [ "$ans" = "y" ] || [ "$ans" = "Y" ] || { echo "已取消"; exit 1; }
    (cd "$ROOT" && git push -u origin "$(git rev-parse --abbrev-ref HEAD)");;
  *) echo "用法: cmd.bash {start|stop|rebuild|restart|status|logs [backend|frontend]|build|test [pytest 参数]|dsh {list|install <版本>|use <版本>|status [版本]}|check|push}"; exit 1;;
esac
