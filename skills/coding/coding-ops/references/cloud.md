# cloud-ops · 云服务运维

本文件管：SSH 与密钥、docker / compose、端口与防火墙、日志排查顺序、备份回滚、cron、证书、资源水位、常见故障对照。命令都是能直接跑的形态。

## 0 · 三条前置

1. **先说再动。** 重启容器、改 compose、动数据库、续证书——先说一句，再动手。
2. **先看现状，再做判断。** 不看 `ps` / `logs` / `df` 就下结论，是在猜。
3. **破坏性操作先备份，备份路径写进汇报。** 「我以为有备份」是最贵的四个字。

## 1 · SSH 与密钥

```bash
ssh -o BatchMode=yes -o ConnectTimeout=5 user@host 'uptime'   # 探活，不问密码
ssh-keygen -lf ~/.ssh/id_ed25519.pub                            # 指纹
ssh -J jump@bastion user@target 'hostname'                      # 跳板
ssh -N -L 8888:127.0.0.1:8888 user@host                         # 端口转发
```

纪律：

- `~/.ssh/` **只读不转发**。私钥内容不出本机、不进 git、不进日志、不进聊天。
- 命令行里**不写密码**。要免密就配密钥；要临时就 `ssh -o PreferredAuthentications=publickey`。
- `known_hosts` 报 `REMOTE HOST IDENTIFICATION HAS CHANGED` 时**停下来**，先问是不是换机，别 `-o StrictHostKeyChecking=no` 一把梭。
- `BatchMode=yes` 能让脚本在需要密码时立刻失败，而不是卡在提示符上。

## 2 · docker 与 compose

```bash
docker ps --format '{{.Names}}\t{{.Status}}\t{{.Ports}}'
docker inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}' <name>
docker logs --tail 100 --since 10m <name>
docker stats --no-stream
docker exec -it <name> sh
```

compose 一律**显式指定文件**，不在家目录裸跑：

```bash
docker compose -f /path/docker-compose.yml ps
docker compose -f /path/docker-compose.yml up -d
docker compose -f /path/docker-compose.yml up -d <service>     # 只动一个
docker compose -f /path/docker-compose.yml logs -f --tail 50 <service>
docker compose -f /path/docker-compose.yml config              # 先验证语法
```

规矩：

- **起停顺序**：依赖先起（db / redis → 后端 → 前端）。停反过来。
- **`down -v` 不要顺手敲**。它删卷，数据一起没。
- 改 compose 前先 `cp docker-compose.yml docker-compose.yml.bak.$(date +%F-%H%M)`。
- `restart: unless-stopped` 和 healthcheck 是标配；没有 healthcheck 的容器，`Up` 不代表能用。

## 3 · 端口与防火墙

```bash
ss -tlnp | grep :<port>                       # 谁在听
docker port <name>                            # 容器端口映射
docker ps --format '{{.Names}}\t{{.Ports}}' | grep <port>
```

**绑定地址就是安全边界**：

| 绑定 | 含义 |
|---|---|
| `127.0.0.1:8888->8080` | 只有本机能连，安全 |
| `0.0.0.0:3306->3306` | 整个局域网能连，必须配防火墙或强密码 |
| `[::]:8765->8765` | 同上，IPv6 侧 |

数据库、检索、内部 API **不该**出现在 `0.0.0.0` 上。看到了就记一笔，问主人要不要收。

`ufw` 要 sudo，我这边**没有免密**：

```bash
sudo ufw status verbose      # 会要密码，先问主人
```

## 4 · 日志排查顺序（照这个走，别跳）

1. **活着吗**：`docker ps -a | grep <name>`，看是 `Up` 还是 `Exited (1)`。
2. **健康吗**：`docker inspect -f '{{.State.Health.Status}}' <name>`。
3. **最后说了什么**：`docker logs --tail 100 --since 10m <name>`。
4. **时间对得上吗**：容器时间是 UTC，日志里的事件和「刚才」差 8 小时是常事。
5. **上下游**：后端 502 先看数据库和反代；数据库超时先看连接数和慢查询；证书报错先看有效期。

**一步一结论，别一次改三处。** 改三处还不好，就不知道是哪一处起的作用。

## 5 · 备份与回滚

```bash
# 数据库
docker exec <db> mysqldump -u root -p"$PW" --single-transaction --routines --triggers <db> \
  | gzip > /backup/<db>-$(date +%F-%H%M).sql.gz

# 卷
docker run --rm -v <vol>:/data -v /backup:/backup alpine \
  tar czf /backup/<vol>-$(date +%F-%H%M).tar.gz -C /data .

# 编排文件
cp docker-compose.yml docker-compose.yml.bak.$(date +%F-%H%M)
```

密码别写在命令行上，`ps` 一眼就能看见。用 `MYSQL_PWD` 环境变量，或者 `--defaults-extra-file` 指向一个 600 权限的配置文件。

回滚三步：

1. 镜像 tag 回退（所以**别用 `latest`**，用具体版本号）。
2. 恢复卷或库（先确认备份能解开：`tar tzf` / `zcat | head`）。
3. `docker compose up -d` 重起，再走一遍第 4 节的日志顺序。

**没演练过的备份不算备份。** 至少验证一次「能解开、大小对」。

## 6 · cron 与定时任务

```bash
crontab -l
```

四条硬规矩：

1. **输出必须重定向**，否则出错无声：`>> /path/x.log 2>&1`。
2. **防重入**：`flock -n /tmp/x.lock -c '...'`，不然上一轮没跑完下一轮又起。
3. **PATH 是精简的**：`python3`、`docker` 全写绝对路径。
4. **`@reboot` 只跑一次**，别拿它当守护进程；要常驻用 systemd 或容器的 restart 策略。

改 cron 之前先 `crontab -l > /tmp/cron.bak`，改完 `crontab -l` 再看一遍。

## 7 · 证书与续期

```bash
echo | openssl s_client -connect <host>:443 -servername <host> 2>/dev/null \
  | openssl x509 -noout -subject -dates
```

看 `notAfter`，剩余不到 14 天就该续。Let's Encrypt 走 certbot：

```bash
sudo certbot renew --dry-run     # 先演练，别直接续
```

这台机器上 **certbot 没装**（`which certbot` 空），`openssl` 是 miniconda3 里的那份。要装得 sudo 密码。

## 8 · 资源水位

```bash
free -h                    # 内存 + swap
df -h /                    # 磁盘
df -i /                    # inode（满了照样写不进，但 df -h 看不出来）
docker system df           # 镜像 / 容器 / 卷 / 构建缓存
du -xhd1 /path | sort -h | tail -10
journalctl --disk-usage
```

回收顺序（从最安全到最危险）：

```bash
docker builder prune -f          # 构建缓存，最安全
docker image prune -f            # 悬空镜像
docker container prune -f        # 停掉的容器
docker volume prune             # 小心，会删没挂载的卷
```

**inode 满**是隐形杀手：`df -h` 显示还有空间，`df -i` 已经 100%，写入照样失败。

## 9 · 故障对照表

| 症状 | 先查 | 常见原因 | 处理 |
|---|---|---|---|
| **502 Bad Gateway** | 反代日志 + 后端容器 | 后端挂了 / 端口写错 / 容器在重启 | 起后端，或改 upstream |
| **504 超时** | 后端日志 + DB | 慢查询、锁等待、下游卡住 | 查慢查询，加超时，别先重启 |
| **磁盘满** | `df -h` + `docker system df` | 日志、镜像、构建缓存 | `builder prune` → 清日志 → 再考虑镜像 |
| **OOM** | `docker inspect -f '{{.State.OOMKilled}}'` + `docker stats` | 内存上限太小 / 泄漏 | 提 limit 或查泄漏，别只重启 |
| **端口被占** | `ss -tlnp \| grep :port` | 上一个进程没退干净 | 找到 pid，确认是谁再杀 |
| **容器 unhealthy** | `docker inspect` 的 health log | healthcheck 命令写错 / 依赖没起 | 先修 healthcheck，别急着改业务 |
| **证书过期** | `openssl s_client` 看 `notAfter` | 自动续期没跑 | 手动续 + 查 cron |
| **DNS 解析失败** | `getent hosts <域名>` | 容器 DNS / 代理 | 查 `/etc/resolv.conf`、代理配置 |

## 10 · 本机实例（2026-11-16 实测）

| 服务 | 绑定 | 备注 |
|---|---|---|
| SearXNG | `127.0.0.1:8888` → 8080 | 只本机，`curl` 返回 200 |
| DSH Web | `127.0.0.1:3080` | 就是主人现在用的这个界面 |
| SuliBot MySQL | `0.0.0.0:3306` | 对局域网开放 |
| sulianimecreator MySQL | `0.0.0.0:3307` → 3306 | 第二套库，端口错开 |
| NapCat（洛普特 / 露娜） | `6098` / `6099` | 两个 QQ 网关 |
| L-Port 前端 | `0.0.0.0:8080` → 80 | 后端 5000 只在容器网内 |
| sulianimecreator 前端 / 后端 | `5173` / `5001` | |
| suli-dsh-runtime | `0.0.0.0:8765` | 另有 luna / loput 两个内部实例 |
| cloudflared | 无映射端口 | 出站隧道 |

水位（同一时刻，摘要，不是原样输出）：

```text
Mem: 15Gi total, 4.4Gi used, 11Gi available, swap 4.0Gi 未用
/:  1007G, 279G used (30%), 678G avail, inode 6%
docker: images 34 (93.4GB), build cache 78.6GB（可回收 44.8GB）, volumes 10.6GB
```

cron 里在跑的：图表清理（每天 3:00）、NapCat 守护（每分钟）、MySQL 守护（每 2 分钟）、周检（周日 9:30）、用户记忆备份（每天 4:00）、隧道守护（每分钟 + `@reboot`）。

**这张表会变。** 动手前用 `docker ps` 复核一遍，别拿旧表当事实。
