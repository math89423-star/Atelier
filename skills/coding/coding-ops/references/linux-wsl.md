# linux-wsl · Linux 与 WSL 运维

本文件管：本机 Linux 与 WSL 环境的 systemd 服务、进程常驻、磁盘与 inode、挂载点、WSL 与 Windows 互操作。远端主机见 `cloud.md`；Windows 侧见 `windows.md`。

**判据先行**：动手前先确认这是 WSL1、WSL2 还是裸 Linux——三者的进程模型、网络和文件系统都不一样。

## 0 · 先确认自己在哪

```bash
uname -a                                   # 内核与架构
cat /proc/version | grep -i microsoft      # 有 microsoft 字样 = WSL
wsl.exe --status                           # WSL 版本与默认发行版（Windows 侧执行）
cat /etc/wsl.conf                          # 发行版级配置（可能不存在）
```

WSL2 是**虚拟机**，WSL1 是**转换层**。差别决定后面几条：WSL2 有独立 IP 与虚拟磁盘，WSL1 直接访问 Windows 文件系统。

## 1 · 服务与进程常驻

### 1.1 systemd 是否可用

WSL2 默认**不启动 systemd**。查：

```bash
ps -p 1 -o comm=                          # 输出 init = 无 systemd；systemd = 有
```

没有 systemd 时，`systemctl` 全部报 `System has not been booted with systemd`。开启方式是在 `/etc/wsl.conf` 写：

```ini
[boot]
systemd=true
```

改完需 `wsl.exe --shutdown` 后重进才生效。**不要在没确认当前状态时假设 systemctl 可用。**

### 1.2 进程常驻：什么会死

这是 WSL 最贵的一课。常见失败模式：

| 起法 | 结果 |
|---|---|
| 直接 `cmd &` 后退出 shell | 会话结束即死 |
| `nohup cmd &` | 多数情况能活，但 stdin 未重定向时仍可能被挂住 |
| `setsid nohup cmd </dev/null >/dev/null 2>&1 &` | 脱离会话，能活 |
| WSL 里拉 Windows 程序常驻 | 不可靠，别这么干 |
| 需要 Windows 侧常驻 | 用计划任务或 Windows 服务，见 `windows.md` §2 |

**判据**：起完进程后**另开一个会话**查 `ps -p <pid>`，并看日志是否在增长。别在同一个 shell 里看——同 shell 里它还活着不代表会话结束后还活着。

### 1.3 日志缓冲陷阱

Python 等语言重定向到文件时**输出有缓冲**。进程刚起时日志可能是 0 字节，判活要看进程和端口，别只信日志。缓解：`python3 -u`、`PYTHONUNBUFFERED=1`，或让程序自己 flush。

## 2 · 磁盘、inode 与挂载

```bash
df -h /                                    # 空间
df -i /                                    # inode
du -xhd1 /path | sort -h | tail -10        # 谁占地方（-x 不跨文件系统）
find /path -xdev -type f -size +100M -printf '%s %p\n' | sort -rn | head -20
```

**inode 满是隐形杀手**：`df -h` 显示还有空间，`df -i` 已经 100%，写入照样失败。小文件极多的目录（缓存、node_modules、邮件队列）最容易撞上。

### 2.1 WSL2 虚拟磁盘只涨不缩

WSL2 的发行版装在 `.vhdx` 虚拟磁盘里。**在 WSL 内删文件不会让 Windows 侧磁盘占用立刻变小**，vhd 不会自动收缩。回收需要：

1. 在 WSL 内清理空间（`docker system prune`、删大文件、清日志）
2. 关闭 WSL：`wsl.exe --shutdown`
3. 压缩 vhd（需 Hyper-V 模块或 `diskpart`；具体命令以当前 Windows 版本为准）

**别在没做第 1 步时直接压缩**——压缩的是已分配空间，没释放的删了也压不掉。

### 2.2 drvfs 挂载点（`/mnt/c` 等）

Windows 盘通过 drvfs 挂在 `/mnt/` 下，有几个必须知道的怪癖：

| 怪癖 | 表现 | 对策 |
|---|---|---|
| `sed -i` 会丢文件 | 它「建临时文件再 rename」，drvfs 上 rename 失败时**原文件直接没了** | 改文本一律 `grep/sed … > 新文件` 再替换，或先 `cp` 到 Linux 侧改完再拷回 |
| 权限位无意义 | `chmod` 在 drvfs 上基本不生效 | 权限敏感的文件放 Linux 侧原生路径 |
| 大小写与换行符 | Windows 程序按自己的规则处理 | 跨侧传递文本后校验 |
| 性能差 | 大量小文件读写明显慢于原生 | 构建、依赖安装放原生路径（`~/`），别放 `/mnt/` |
| 符号链接受限 | 创建软链可能失败或行为异常 | 需要软链时在 Linux 侧建 |

## 3 · WSL ↔ Windows 互操作

### 3.1 路径形态

**Windows 程序只认 Windows 路径。** 在 WSL 里给 `python.exe`、`node.exe`、`docker.exe` 传 `/mnt/d/x` 会报 `No such file or directory`，要写 `D:\x`，或先 `cd /mnt/d` 再给相对路径。

反向：从 Windows 访问 WSL 文件用 UNC `\\wsl.localhost\<发行版>\home\<用户>`。`\\wsl$\` 是旧写法，仍可用。

### 3.2 命令行引号会被吃一层

`wsl.exe -e bash -lc "python -c \"print(1)\""` 这类嵌套引号会被 cmd.exe 拆断，报出莫名其妙的「不是内部或外部命令」。

**定式：脚本先落盘再执行。** 写 `t.sh` 到 WSL 侧，然后 `wsl.exe -e bash /home/<用户>/t.sh`。不要在命令行里嵌多层引号。

### 3.3 网络互通

- **WSL2 → Windows**：用 Windows 主机在 WSL 侧的地址（`/etc/resolv.conf` 里的 nameserver 通常指向它），不是 `localhost`。
- **Windows → WSL2**：localhost 转发可用（Windows 侧访问 `127.0.0.1:<port>` 会转发到 WSL 内监听该端口的服务），但**只在 WSL 内服务监听 `0.0.0.0` 或 `127.0.0.1` 时可靠**，且 WSL 重启后端口映射会重建。
- **局域网访问 WSL2 服务**：WSL2 在 NAT 后面，外部设备访问不到。需要 `netsh interface portproxy` 转发或改用镜像网络模式（`networkingMode=mirrored`，需较新 WSL 版本）。

**验证只用真链路**：从对端实际 `curl` 一次，别拿本机回环的结果代替。

## 4 · 常见故障对照

| 症状 | 先查 | 常见原因 | 处理 |
|---|---|---|---|
| `systemctl` 报未以 systemd 启动 | `ps -p 1 -o comm=` | WSL2 默认无 systemd | 配 `wsl.conf` 的 `[boot] systemd=true` 后 `--shutdown` 重进 |
| 后台进程会话结束就死 | 另开会话 `ps -p <pid>` | 没用 `setsid nohup` 或 stdin 未重定向 | 改用 §1.2 的定式；Windows 侧常驻见 `windows.md` |
| 写入失败但 `df -h` 有空间 | `df -i /` | inode 满 | 找小文件密集目录清理 |
| 删了文件 Windows 盘不释放 | WSL 侧 `df -h` | vhdx 只涨不缩 | 清理 → `wsl --shutdown` → 压缩 vhd |
| `sed -i` 后原文件消失 | 路径是否在 `/mnt/` | drvfs rename 失败 | 用 `> 新文件` 再替换；改前先 `cp` 备份 |
| Windows 程序报找不到文件 | 传的是否 `/mnt/` 路径 | 路径形态不对 | 换 Windows 形态或先 `cd` |
| 局域网访问不到 WSL 服务 | `ss -tlnp` 看绑定 + 宿主机防火墙 | NAT 隔离 / 监听 127.0.0.1 | 监听 `0.0.0.0` 并配 portproxy 或镜像网络 |
| 日志一直是 0 字节 | `ps` 与端口监听 | 输出缓冲 | 用 `-u` / `PYTHONUNBUFFERED=1`；判活看进程与端口 |

## 5 · 纪律

1. **先确认环境类型**（WSL1 / WSL2 / 裸 Linux），再选工具链。
2. **破坏性操作先备份**，路径写进汇报；在 `/mnt/` 上操作前尤其要备份。
3. **进程常驻必须另开会话验证**，同 shell 里活着不算。
4. **不把 `/mnt/` 当工作目录**——构建与依赖放原生路径。
5. **能力边界直说**：sudo 要密码、systemd 没开、vhd 压不了——都是事实，不绕。
