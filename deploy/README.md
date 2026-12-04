# Atelier 云服务器部署（443 子路径 + 登录）

## 拓扑

```
公网 https://117.72.162.27/atelier/
  -> 宿主 Nginx 443（复用现有管理台站点，仅 /atelier/ 等指定 location 绕过管理台 Basic Auth）
       -> 127.0.0.1:5174（frontend 容器 nginx，子路径构建产物）
            -> /api/* -> backend:5001（仅 Docker 内网）
            -> /      -> Vue dist-path
backend -> mysql:3306（仅 Docker 内网）
```

- 云主机 80/443 已被 SuliFamily / 管理台占用，Atelier 挂在 **443 的 `/atelier/` 子路径**，不新增公网端口，也不动管理台根路径。
- `deploy/nginx-atelier-path.conf` 只接管 `/atelier/`、`/atelier/api/`、`/api/images/`、`/api/v1/files/`，并显式关闭管理台的 IP 白名单 / Basic Auth；Atelier 自身登录守卫负责鉴权。
- 备用入口 `8443` 仍保留（`deploy/nginx-atelier.conf`），若云厂商安全组放行 TCP 8443，可访问 `https://117.72.162.27:8443/atelier/`；根路径会 301 到 `/atelier/`。
- MySQL 和后端不 publish；公网只能到前端 5174（仅 127.0.0.1）。
- 现有 `CN=117.72.162.27` 自签证书已补 SAN：`IP:117.72.162.27`、`DNS:117.72.162.27`、`DNS:atelier.117-72-162-27.sslip.io`。浏览器首次访问仍需手动信任自签证书。

## 首次部署

本地（WSL）：

```bash
cd /home/administrator/projects/Atelier

# 1. 前端必须用子路径构建；不要覆盖本地根路径 dist
cd frontend
npx vue-tsc --noEmit
VITE_BASE_PATH=/atelier/ VITE_API_BASE=/atelier/api npx vite build --outDir dist-path
cd ..

# 2. 同步（排除 git / node_modules；保留 backend/data、dsh-runtime、dsh-home）
rsync -az --info=progress2 \
  -e "ssh -i /tmp/suli_key" \
  --exclude '.git' --exclude 'frontend/node_modules' \
  --exclude '**/__pycache__' --exclude '.pytest_cache' \
  ./ root@117.72.162.27:/opt/atelier/

# 3. auth.sqlite3 可能因宿主 600 root 无法 rsync，单独 scp 干净快照
scp -i /tmp/suli_key /tmp/atelier_auth_snapshot.sqlite3 \
  root@117.72.162.27:/opt/atelier/backend/data/auth.sqlite3
ssh -i /tmp/suli_key root@117.72.162.27 \
  'chmod 600 /opt/atelier/backend/data/auth.sqlite3'
```

服务器：

```bash
ssh root@117.72.162.27
bash /opt/atelier/deploy/install-atelier.sh
```

`install-atelier.sh` 会：

1. 校验 `backend/data/auth.sqlite3` 和 `frontend/dist-path/index.html`；
2. 安装 8443 站点、443 子路径 snippet，并把它 include 进 `/etc/nginx/sites-available/suli-panel.conf`（已 include 则跳过，改前备份 `.bak-atelier`）；
3. `nginx -t` + reload；
4. `ufw allow 8443/tcp`（443 已有规则）；
5. `docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build`；
6. 检查 `127.0.0.1:5174/login` 与未登录 API 401。

云厂商安全组只需保证 **TCP 443** 放行；8443 是可选备用。

访问：`https://117.72.162.27/atelier/`

首次登录：用户名 `admin`，初始密码见交付说明；由于已设置 `must_change_password=1`，登录后会强制跳到 `/atelier/account?force=1` 改密，改密前除改密/登出/me 外的 API 都返回 `4031`。

## 账号与权限

- 角色只有 `admin` / `member`；管理员可用 Agent、技能、全局设置。
- 成员只能看 owner/member 包含自己的项目；`agent`、`tools`、`dsh` 全 403；`settings/models` 只读。
- 首次登录强制改密；改密会撤销该账号全部旧会话。
- 管理员在「账号与成员」页建号/发邀请/重置密码/停用/删除。

CLI（容器内）：

```bash
docker exec -it sulianimecreator-backend-1 python -m app.auth.cli list-users
docker exec -it sulianimecreator-backend-1 python -m app.auth.cli passwd --username admin
docker exec -it sulianimecreator-backend-1 python -m app.auth.cli invite --role member --hours 72
```

## 必须保持的生产环境变量

```env
ATELIER_ENV=production
ATELIER_SECURE_COOKIES=1
ATELIER_TRUST_PROXY=1
ATELIER_PUBLIC_ORIGIN=https://117.72.162.27
```

`ATELIER_ENV=production` 下，空库且没有 `ATELIER_BOOTSTRAP_ADMIN_PASSWORD` 会拒绝启动，避免“无账号裸奔”。
`ATELIER_PUBLIC_ORIGIN` 可由 `ATELIER_PROD_ORIGIN` 覆盖；当前默认还包含 `https://117.72.162.27:8443` 与 sslip 主机名，便于备用入口同源校验。

## 证书

当前证书是自签，但已含 IP SAN（浏览器仍会提示“不受信任”，不是域名不匹配）。续期 / 换证书时至少保留：

```bash
openssl req -x509 -new -nodes -days 3650 \
  -key /etc/nginx/ssl/suli-panel.key \
  -out /etc/nginx/ssl/suli-panel.crt \
  -subj "/CN=117.72.162.27" \
  -addext "subjectAltName=IP:117.72.162.27,DNS:117.72.162.27,DNS:atelier.117-72-162-27.sslip.io"
```

## 更新

```bash
# 本地重新构建子路径 dist-path 后 rsync，再在服务器：
cd /opt/atelier
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
```

只改后端代码可 `docker restart sulianimecreator-backend-1`（`backend/app` 是热挂载）。

## 备份

至少备份 `backend/data/`（含 `auth.sqlite3`、项目 JSON、上传图）和 MySQL volume。
`backend/data/auth.sqlite3` 丢了等于所有账号丢失；恢复后旧 Cookie 也全部失效。
**不要用初始快照覆盖已经在用的 `auth.sqlite3`**——那会把管理员密码/成员/会话回滚到初始状态。
