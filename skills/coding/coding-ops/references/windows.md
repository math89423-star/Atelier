# windows · Windows 主机运维

本文件管：Windows 侧的服务、计划任务、端口占用、进程常驻、事件日志、路径与编码怪癖。WSL 内部运维见 `linux-wsl.md`；从手机派活给 PC 的通道细节见 `skills/tool/tool-ops-craft/references/pc-from-phone.md`（那里有大量实测坑表，本文件不重复）。

**判据先行**：Windows 的「服务」「计划任务」「进程」是三套独立机制，选错机制比写错命令更贵。

## 0 · 三套机制怎么选

| 需求 | 用什么 | 别用 |
|---|---|---|
| 开机自启、无人登录也要跑 | Windows 服务（`sc` / `New-Service`） | 计划任务 `ONLOGON` |
| 定时执行 | 计划任务（`schtasks` / `Register-ScheduledTask`） | 循环 `sleep` 的脚本 |
| 会话内起一个后台进程 | `Start-Process` 或计划任务一次性触发 | `start "" /min`（见 §2） |
| 跑完就退的一次性活 | 直接执行，或计划任务 `/sc once` | 装成服务 |

## 1 · 进程与端口

```powershell
Get-Process | Sort-Object CPU -Descending | Select-Object -First 15
tasklist /fi "imagename eq python.exe"           # 按镜像名筛
taskkill /pid <pid> /f                            # 按 pid
netstat -ano | findstr :<port>                    # 谁在听这个端口
Get-NetTCPConnection -LocalPort <port> | Select-Object LocalAddress,State,OwningProcess
```

`netstat -ano` 最后一列是 PID，拿去 `tasklist /fi "pid eq <pid>"` 查是谁。**先确认是谁再杀**——同一个镜像名可能有多个实例，杀错会连带别人的活。

## 2 · 后台进程常驻（最贵的一课）

Windows 上「让进程在会话结束后继续跑」有明确的好坏排序。以下是不同起法的实测结论，具体环境以 `pc-from-phone.md` §12 的记录为准：

| 起法 | 结论 |
|---|---|
| `cmd.exe /c start "" /min x.bat` | 在受限 exec 上下文里**不落地**：无日志、无进程 |
| `wmic process call create "cmd.exe /c x.bat"` | 返回成功但**不落地** |
| `powershell Start-Process -FilePath x.bat -WindowStyle Hidden` | 未验证成功，别当可靠方案 |
| `schtasks /create /tn <名> /tr "x.bat" /sc once /st <时间> /f` + `schtasks /run /tn <名>` | **可行**：进程落在用户会话里，端口真监听 |

计划任务路线的配套纪律：

- 重建用 `/f`；先 `/delete /f` 再建，避免旧定义残留。
- 判活看 `tasklist` 与 `netstat`，**别只信日志**（见 §4）。
- 任务要跑在哪个账户下决定它能不能碰网络与桌面，动手前确认。

### 2.1 `start "" /min` 的引号陷阱

`start "f" /min x.bat` 会翻车：引号在多层 shell 里被吃掉一层，cmd 把 `f` 当成要执行的程序，报「系统找不到文件 f」。**标题位永远写 `""`**，或干脆再套一层 launch.bat。

## 3 · 服务与计划任务

```powershell
Get-Service | Where-Object Status -eq 'Running'
sc.exe qc <服务名>                                 # 看启动类型与执行路径
sc.exe config <服务名> start= auto                # 注意 start= 后有空格
Restart-Service <服务名>
Get-ScheduledTask | Where-Object TaskName -like '*<关键字>*'
schtasks /query /tn <名> /v /fo LIST              # 看触发器与上次结果
```

改服务启动类型或执行路径前**先 `sc.exe qc` 存下原值**，回滚要靠它。

## 4 · 日志与证据

```powershell
Get-EventLog -LogName System -Newest 50 | Format-List TimeGenerated,EntryType,Message
Get-WinEvent -FilterHashtable @{LogName='System'; Level=2; StartTime=(Get-Date).AddHours(-2)}
Get-Content D:\job.log -Tail 50
```

**三个必须知道的坑**：

1. **Python 输出有缓冲**：重定向到日志后，刚起服的几分钟内日志可能是 0 字节。判活看 `tasklist` 和 `netstat`，别信日志。
2. **日志文件会被残留进程锁住**：报「另一个程序正在使用此文件」时，`taskkill /f /im python.exe` 或**换日志名**。
3. **长任务的完成信号要写进日志**：在脚本末尾 `echo DONE_JOB >> job.log`，轮询方才有确定判据。

## 5 · 路径、编码与参数怪癖

| 怪癖 | 表现 | 对策 |
|---|---|---|
| 喂给 Windows 程序的路径必须是 Windows 形态 | 传 `/mnt/d/x` 报 `No such file or directory` | 写 `D:\x`，或脚本里先 `cd` 再给相对路径 |
| bat 里 `%2B` 被当参数吃掉 | URL 里的 `+` 编码成 `%2B`，bat 里写成 `%2B` 会变成裸 `+` 丢失 | bat 中必须写 **`%%2B`** |
| 下载到 2318 字节的「轮子」 | 拿到的是 404 页面 | 看到这个大小就怀疑 `+` 被吃了；下大文件前后用 `curl -sI` 的 `Content-Length` 对字节数 |
| `cmd /c` 的 cwd 是 `C:\Windows` | 不把 UNC 当 cwd | 要跑 WSL 里的东西就 `wsl.exe -e bash …` |
| 续传出脏文件 | `curl -C -` 后文件比 `Content-Length` 大 | 别在脏文件上续；重下到新名，比对字节数再 `mv` |

## 6 · 环境搭建的判据（Python / 依赖）

跨侧装环境的实测坑表在 `pc-from-phone.md` §4。要点：

- **conda 用前缀环境**：`conda create -y -p D:\envs\<名> python=<版本>`。`conda create -n <名>` 可能建出只有 `conda-meta`、`etc` 的空壳，`python.exe` 不存在。
- **大文件走 curl，依赖走镜像**：pip 单连接慢时，同一 URL 用 curl 直下再本地装。
- **离线装要留依赖在线解析**：`--no-index` 会报找不到传递依赖；轮子给路径 + `-i` 指镜像。
- **校验一条**：下大文件前后都比对 `Content-Length`，对不上就是残的。

## 7 · 常见故障对照

| 症状 | 先查 | 常见原因 | 处理 |
|---|---|---|---|
| 进程起不来、无日志 | 计划任务上次结果、`Get-WinEvent` | 起法不落地（`start /min`、`wmic`） | 改用计划任务路线（§2） |
| 日志 0 字节但端口在听 | `tasklist` + `netstat` | 输出缓冲 | 用 `-u` 或 `PYTHONUNBUFFERED=1`；判活看端口 |
| 「另一个程序正在使用此文件」 | 残留进程 | 日志被锁 | `taskkill` 或换日志名 |
| 端口被占 | `netstat -ano` 拿 PID | 上个实例没退干净 | 确认 PID 归属再杀 |
| 拿到 2318 字节的安装包 | bat 里是否写了 `%2B` | `+` 被吃 | 改 `%%2B`，重下并比对字节数 |
| 服务改了起不来 | `sc.exe qc` 原值、`Get-WinEvent` | 启动类型或执行路径写错 | 用存下的原值回滚 |
| `start "f" /min` 报找不到文件 f | 标题位引号 | 多层 shell 吃掉引号 | 标题位写 `""` |

## 8 · 纪律

1. **先选对机制**（服务 / 计划任务 / 会话进程），再写命令。
2. **杀进程前先确认 PID 归属**，同镜像名多实例时尤其要查。
3. **改服务前存原值**，回滚靠它。
4. **判活看进程与端口**，日志可能因缓冲或锁而不可信。
5. **跨侧传路径用 Windows 形态**，跨侧传大文件比对字节数。
