#!/usr/bin/env bash
# 在云服务器上执行：/opt/atelier/deploy/install-atelier.sh
# 前置：项目已 rsync 到 /opt/atelier，且 backend/data 内含 auth.sqlite3。
set -euo pipefail

ROOT=/opt/atelier
cd "$ROOT"

test -f docker-compose.prod.yml || { echo "missing $ROOT/docker-compose.prod.yml"; exit 1; }
test -f backend/data/auth.sqlite3 || {
  echo "missing backend/data/auth.sqlite3 — 先在本地建好管理员并同步上来"
  exit 1
}
test -f frontend/dist-path/index.html || { echo "missing frontend/dist-path — 先在本地用 VITE_BASE_PATH=/atelier/ 构建"; exit 1; }

install -m 0644 deploy/nginx-atelier-limit.conf /etc/nginx/conf.d/00-atelier-limit.conf
install -m 0644 deploy/nginx-atelier.conf /etc/nginx/sites-available/atelier.conf
install -m 0644 deploy/nginx-atelier-443.conf /etc/nginx/sites-available/atelier-443.conf
install -d /etc/nginx/snippets
install -m 0644 deploy/nginx-atelier-path.conf /etc/nginx/snippets/atelier-path.conf
ln -sfn /etc/nginx/sites-available/atelier.conf /etc/nginx/sites-enabled/atelier.conf
ln -sfn /etc/nginx/sites-available/atelier-443.conf /etc/nginx/sites-enabled/atelier-443.conf

# 把子路径入口挂进现有 443 管理台站点；已挂过则不重复插入。
PANEL=/etc/nginx/sites-available/suli-panel.conf
if [ -f "$PANEL" ] && ! grep -q 'atelier-path.conf' "$PANEL"; then
  cp -a "$PANEL" "$PANEL.bak-atelier"
  sed -i '/location \/ {/i \    include /etc/nginx/snippets/atelier-path.conf;' "$PANEL"
fi

nginx -t
systemctl reload nginx

ufw allow 8443/tcp
ufw status | sed -n '1,20p'

chmod 600 .env || true
chmod 700 backend/data || true

docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build

echo "--- containers ---"
docker compose -f docker-compose.yml -f docker-compose.prod.yml ps
echo "--- local health ---"
curl -s -o /dev/null -w "frontend=%{http_code}\n" http://127.0.0.1:5174/atelier/
api_code=000
for _ in $(seq 1 30); do
  api_code=$(curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:5174/api/v1/projects || true)
  [ "$api_code" = "401" ] && break
  sleep 1
done
echo "api_unauth=$api_code"
if [ "$api_code" != "401" ]; then
  echo "expected unauthenticated /api/v1/projects to be 401, got $api_code" >&2
  exit 1
fi
