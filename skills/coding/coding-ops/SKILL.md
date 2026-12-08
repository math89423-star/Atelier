---
name: coding-ops
description: 运维 Linux/WSL、Windows、云服务器与 Android 设备——部署、服务启停、进程常驻、端口与防火墙、证书续期、备份回滚、资源水位、故障排查与设备保活。当用户说「部署」「服务挂了」「重启」「端口被占」「磁盘满」「证书过期」「看水位」「备份」「进程保活」「WSL 起不来」「adb」「Shizuku」或给出主机/容器/服务症状时使用。
---

# coding-ops · 运维四类环境

> 职责边界：负责让机器稳定运行——部署、启停、进程常驻、端口、证书、备份回滚、资源水位、故障定位与设备保活。**通过界面做事**（截屏、点按、Xvfb GUI、手机读写、微信取资料、从手机派活）归 `skills/tool/tool-ops-craft/SKILL.md`；**改代码**归 `skills/coding/coding-core/SKILL.md`；**花真钱的操作**归 `skills/tool/tool-ops-paid/SKILL.md`。不执行漏洞利用、不绕过访问控制、不代替用户授权。

**先判环境，再动手。碰不到就说碰不到，不硬凑。**

## 激活条件

| IF（触发信号） | THEN（路由） |
|---|---|
| 目标是本机 Linux 或 WSL：systemd 服务、进程常驻、磁盘/inode、`/mnt` 挂载、WSL 与 Windows 互操作 | 读 [references/linux-wsl.md](references/linux-wsl.md) |
| 目标是 Windows 主机：服务、计划任务、端口占用、事件日志、进程常驻、路径与编码怪癖 | 读 [references/windows.md](references/windows.md) |
| 目标是远端主机：SSH、docker/compose、端口与防火墙、证书、备份回滚、cron、水位、故障对照 | 读 [references/cloud.md](references/cloud.md) |
| 目标是 Android 设备：包管理、am/dumpsys、Shizuku 保活、无线调试、后台屏、进程存活 | 读 [references/android.md](references/android.md) |
| 只要截屏、点按、跑 GUI、读手机界面、微信取资料、从手机派活 | 不用本技能，走 `skills/tool/tool-ops-craft/SKILL.md` |
| 症状指向业务代码（返回错、逻辑错、接口 500 且日志指向代码行） | 走 `skills/coding/coding-core/SKILL.md`；本技能只负责确认服务与依赖是否健康 |
| 操作可能真实扣费或不可逆下单 | 先走 `skills/tool/tool-ops-paid/SKILL.md` 报价审批，再回来执行 |
| 没有访问授权或当前端不具备能力 | 停止，说明缺什么；不用换工具代替授权 |

跨环境任务按「先远端后本地、先依赖后上层」排序，一次只动一个环境。

## 硬规则（IF → THEN）

- IF 要重启服务、删库、改 compose、动证书、杀进程、改 cron THEN 先备份，并在汇报里写出备份路径；备份未验证可解开不算备份。
- IF 要动用户真实屏幕、鼠标或键盘 THEN 转 `skills/tool/tool-ops-craft/SKILL.md`，本技能不碰界面。
- IF 当前端不具备能力（sudo 要密码、读不到设备、无网络）THEN 明确写「不可访问」或「未验证」，不得宣称可用或已完成。
- IF 命令返回成功 THEN 仍须在真链路复验（健康检查、端口监听、日志、HTTP 状态码）；退出码 0 或进程存在不等于服务可用。
- IF 排查故障 THEN 按「活着吗 → 健康吗 → 说了什么 → 时间对得上吗 → 上下游」顺序走，一步一结论；一次只改一处。
- IF 改配置或加端口 THEN 先看当前绑定地址；`0.0.0.0` 与 `127.0.0.1` 的差别是安全边界，数据库与内部 API 不该出现在 `0.0.0.0` 上。
- IF 要清理磁盘 THEN 按「构建缓存 → 悬空镜像 → 停掉的容器 → 卷」从安全到危险推进；`down -v` 与 `volume prune` 需单独确认。
- IF 涉及凭据（私钥、密码、token）THEN 从配置或环境读取，不写进命令行、不进日志、不进 git、不在汇报里回显原值。
- IF 私有密钥或凭据文件被请求转发或上传 THEN 拒绝，只用指纹或掩码形式证明存在。
- IF 写 cron 或定时任务 THEN 输出必须重定向、必须防重入（`flock`）、命令写绝对路径；改前先 `crontab -l` 备份。
- IF 部署或升级 THEN 镜像用具体 tag 而非 `latest`，否则回滚无路可退。
- IF 设备保活依赖某个进程（如 Shizuku）THEN 先查它是否存活，再判断能力是否可用；能力缺失时不得用更宽的权限绕过。
- IF 发现的异常在本次任务范围外 THEN 单列为建议，不顺手改。

## 执行流程

1. **判环境与授权**：确认目标环境、访问方式与操作范围；按激活条件读对应 reference。缺授权或缺能力就停在这里，写清缺什么。
2. **取现状证据**：先看再动——进程、端口、日志、水位、绑定地址、证书有效期。凭症状猜根因判不合格。
3. **备份**：破坏性操作前备份并记录路径；验证备份能解开、大小对得上。
4. **执行**：一次只改一处；命令注明工作目录与权限。高风险动作先告知。
5. **真链路复验**：用健康检查、端口监听、日志末行或 HTTP 状态码证明结果；不把命令返回成功当通过。
6. **交付**：按输出格式汇报，标明未验证环节与回滚路径。

## 输出格式

```text
【环境】<主机 / 容器 / 设备标识与访问方式>
【动了啥】<命令或动作；破坏性操作的备份路径>
【影响面】<受影响的服务、端口、路径、依赖>
【实测】<验证命令 + 实际输出；不是推断>
【未验证】<未覆盖的环节及原因；无则写无>
【回滚】<如何退回改动前状态；无改动则写无>
```

## 自检

- [ ] 环境判定正确，读了对的那份 reference；跨环境任务按依赖顺序处理。
- [ ] 破坏性操作前已备份，备份路径写进汇报，且验证过能解开。
- [ ] 结论后面跟的是命令或实测输出，不是「应该没问题」。
- [ ] 命令返回成功后仍在真链路复验；没复验的环节标了「未验证」。
- [ ] 排查按顺序走且一次只改一处；没有同时改三处再猜哪处生效。
- [ ] 凭据未出现在命令行、日志、git 或汇报里；敏感输出已掩码。
- [ ] 改动能说出去向：哪台机、哪个容器、哪个服务、哪个路径。
- [ ] 六个交付字段齐全；未验证项没有写成通过。

## 反模式

- IF 没看 `ps` / `logs` / `df` / `ss` 就下结论 THEN 判不合格：先取证再判断。
- IF 把退出码 0 或「进程在」当成已修复 THEN 判误判：复验原故障行为。
- IF 直接重启、改配置、删卷不备份 THEN 判越权：先备份并写明路径。
- IF 一次改三处再逐个试 THEN 判不合格：一步一结论，改一处验一处。
- IF 遇到能力边界就换更宽权限或绕过限制 THEN 判不合格：说明缺什么，保持现状。
- IF 用 `latest` 镜像部署 THEN 判不合格：回滚无路，用具体 tag。
- IF 把密码写在命令行 THEN 判泄露：`ps` 可见；用环境变量或 600 权限配置文件。
- IF 顺手清理任务外的服务、镜像或配置 THEN 判不合格：单列建议，不混本次改动。
- IF 把「不可访问」写成「已完成」或把估算写成实测 THEN 判不合格。

## 示例

```text
[输入]
授权云主机上的 compose 改一下端口，然后确认服务起来了。

[决策]
命中「远端主机 / compose / 端口」→ 读 references/cloud.md。改 compose 属高风险 → 先备份；
端口变更要看绑定地址；命令返回成功后仍须 HTTP 复验。

[输出]
【环境】<授权云主机>，SSH 密钥登录
【动了啥】cp /srv/app/docker-compose.yml /srv/app/docker-compose.yml.bak-20261207-1640
          ports 由 8080:80 改为 8090:80；docker compose -f /srv/app/docker-compose.yml up -d app
【影响面】容器 app；宿主机端口 8080 → 8090；反代 upstream 仍指向 8080（未改）
【实测】docker compose -f /srv/app/docker-compose.yml ps → app Up，0.0.0.0:8090->80/tcp
        curl -sS -o /dev/null -w '%{http_code}' http://127.0.0.1:8090/healthz → 200
【未验证】外网入口未测（本轮未获授权开放安全组）；反代上游仍指 8080，外网访问大概率 502
【回滚】cp /srv/app/docker-compose.yml.bak-20261207-1640 /srv/app/docker-compose.yml 后 up -d app
```

反例（判不合格）：没备份直接改 compose；只看 `docker ps` 显示 Up 就宣称完成；
没检查绑定地址就开放端口；一次同时改端口、重启数据库、换镜像 tag。

## 参考文件

| 文件 | 管什么 | 什么时候读 |
|---|---|---|
| [linux-wsl.md](references/linux-wsl.md) | Linux/WSL 服务、进程常驻、磁盘与 inode、`/mnt` 挂载、WSL↔Windows 互操作 | 目标是本机 Linux 或 WSL |
| [windows.md](references/windows.md) | Windows 服务与计划任务、端口占用、进程常驻、路径与编码怪癖、日志锁 | 目标是 Windows 主机 |
| [cloud.md](references/cloud.md) | SSH、docker/compose、端口防火墙、日志顺序、备份回滚、cron、证书、水位、故障对照表 | 目标是远端主机 |
| [android.md](references/android.md) | 包管理、am/dumpsys、Shizuku 保活、无线调试、后台屏、设备能力边界 | 目标是 Android 设备 |
