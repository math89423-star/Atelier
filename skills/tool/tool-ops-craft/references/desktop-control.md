# desktop-control · Windows 真桌面与 Linux 侧边界

本文件管：在 WSL 里怎么碰 Windows 真桌面（`~/.dsh/tools/win.ps1` + `win` 包装），以及 Linux 侧能碰什么、碰不到什么。要跑 GUI 又不想碰真屏，走 `isolated-vdesk.md`。

## 1 · 先分清两条路

| | Windows 真桌面 | 隔离虚拟屏 |
|---|---|---|
| 入口 | `win`（`~/.dsh/tools/win`） | `vdesk`（`~/.dsh/tools/vdesk.py`） |
| 跑在哪 | 主人的真实会话、真实显示器 | Xvfb `:99`，纯后台 |
| 主人看得见吗 | 看得见，还会被抢焦点 | 看不见 |
| 能测什么 | Windows 原生程序、真浏览器、真窗口 | Linux GUI、无头浏览器、不可信脚本 |
| 风险 | 会动他的鼠标键盘 | 只碰自己的虚拟屏 |

**判据**：目标是 Windows 程序 → 只能走 `win`，没有第二条路。目标是 Linux GUI → 一律走 `vdesk`，别拿真桌面练手。

## 2 · Linux / WSL 侧边界

我是 WSL2 里的 Ubuntu，不是独立工作站。宿主是 Windows，interop 通着。

| 能做 | 怎么做 |
|---|---|
| 读写 Linux 全盘 | 含 `~/` 下所有项目 |
| 跑命令 | shell / python3 / node / pnpm / git / ssh / curl / rsync 都在 PATH |
| 管容器 | `docker ps/start/stop/exec/logs`，在 docker 组，不用 sudo |
| 看进程和端口 | `ps`、`ss -tlnp` |
| 摸 Windows 文件 | `/mnt/c`、`/mnt/d` 直接读写 |
| 调 Windows 程序 | `powershell.exe`、`.exe` 直接执行 |

| 碰不到 | 说明 |
|---|---|
| sudo 免密 | 要 root 得主人给密码，或换用户级做法（conda / pip --user） |
| GNOME / mutter | WSLg 里没有桌面环境，别假设有 |
| `xdotool` / `xterm` / ImageMagick | 都没装 |
| Windows 的可捕获隐藏桌面 | `CreateDesktop` 能开，截图是黑的 |

## 3 · `win` 包装怎么工作

```bash
cat ~/.dsh/tools/win
# exec /mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe \
#   -NoProfile -ExecutionPolicy Bypass \
#   -File "C:\Users\Administrator\AppData\Local\Temp\win.ps1" "$@"
```

链路：bash → interop → Windows PowerShell 5.1 → 加载 `System.Windows.Forms` + `System.Drawing` → 内联 C# 调 `user32.dll`。

**部署副本是硬坑**：包装执行的是 `C:\Users\Administrator\AppData\Local\Temp\win.ps1`，**不是** `~/.dsh/tools/win.ps1`。改完源文件必须重新拷：

```bash
cp ~/.dsh/tools/win.ps1 /mnt/c/Users/Administrator/AppData/Local/Temp/win.ps1
```

不拷就等于没改。路径里的用户名写死了，换机器要一起改包装。

## 4 · 子命令

参数上限 4 个（`$a1`–`$a4`），`drag` 刚好用满。

| 命令 | 形态 | 实际做什么 |
|---|---|---|
| `info` | `win info` | 屏数、虚拟屏原点与尺寸、光标坐标、前台窗口标题 |
| `shot` | `win shot <win路径>` | 截整个虚拟屏存 PNG；不传路径落 `%TEMP%\shot.png` |
| `move` | `win move x y` | `SetCursorPos` |
| `click` | `win click x y [left\|right\|middle\|double]` | 移过去，等 60ms，`mouse_event` 按下抬起 |
| `drag` | `win drag x1 y1 x2 y2` | 按下 → 12 等分插值移动（每步 15ms）→ 抬起 |
| `wheel` | `win wheel n` | `mouse_event(0x0800)`，正数上滚、负数下滚 |
| `key` | `win key ctrl+shift+t` | `keybd_event` 顺序按下、倒序抬起，每步 20ms |
| `type64` | `win type64 <base64>` | base64 → UTF-8 → 逐字符 `SendInput`，每字 2ms |

`info` 实测（2026-11-16），`shot` 那行按脚本里的模板给形态：

```text
$ win info
screens=1 virtual=0,0 3840x2160 cursor=2164,1581 foreground=[...]

$ win shot 'C:\Users\Administrator\AppData\Local\Temp\s.png'
saved=C:\Users\Administrator\AppData\Local\Temp\s.png size=3840x2160
```

`key` 的白名单只有 25 个键：`ctrl alt shift win enter tab esc space backspace delete up down left right home end pageup pagedown f1 f2 f3 f4 f5 f11 f12`。**f6–f10 没有**，写了会 `throw unknown key`。单个 ASCII 字符走 `[char]::ToUpper` 转 VK，中文一律走 `type64`。

## 5 · 原理（知道原理才知道什么时候失效）

- **DPI**：脚本先 `SetProcessDPIAware()`，所以坐标按**物理像素**算，不受 125% / 150% 缩放影响。截图和点击用同一套坐标，能对上。
- **坐标系**：`SystemInformation.VirtualScreen` 把多显示器合成一个矩形。副屏在主屏左边时原点可能是**负坐标**，`x` 别写死 0。
- **截图**：`Graphics.CopyFromScreen(虚拟屏左上, 0,0, 尺寸)`。它抓的是**当前桌面像素**，不是窗口内容——被遮住的部分截不到。
- **鼠标**：`SetCursorPos` 定位 + `mouse_event` 按下/抬起。事件塞进系统输入队列，不是往窗口发消息——所以目标必须在**前台**，而且得是真能收输入的程序。
- **键盘**：`keybd_event` 走虚拟键码，受键盘布局影响；`SendInput(KEYEVENTF_UNICODE)` 绕过布局，直接送 Unicode 码点，所以中文只有这条路。
- **中文**：`type64` 每字符发一对 `INPUT`（按下 flags=4，抬起 flags=6），间隔 2ms。太快的输入框可能丢字，长文本要分段。

## 6 · 标准动作序列

**看不见就点不准。** 每一步都先截图，再决定坐标。

```bash
# 1 环境：几块屏、多大、光标在哪
win info

# 2 现状：截一张，自己看
win shot 'C:\Users\Administrator\AppData\Local\Temp\step1.png'
ls -la /mnt/c/Users/Administrator/AppData/Local/Temp/step1.png

# 3 定位：从图上量出目标点的物理像素坐标，再动
win move 1900 900
win click 1900 900 left

# 4 验证：再截一张，确认状态变了
win shot 'C:\Users\Administrator\AppData\Local\Temp\step2.png'
```

截图存 Windows 路径，Linux 侧从 `/mnt/c/...` 读同一份文件，可以直接看。

## 7 · 什么时候不许用

| 情况 | 为什么 |
|---|---|
| 主人在用这台机器 | 会抢鼠标、抢焦点、抢键盘，他打字打到一半就断了 |
| 锁屏 / 息屏 | 截图全黑，输入进不去 |
| UAC 提权窗 / 安全桌面 | 普通进程注入不进去，点了没反应 |
| 全屏独占游戏 | 截图黑、输入被吞 |
| RDP 已断开 | 没有活动会话，桌面根本不存在 |
| 想「偷偷」跑 | Windows 没有可捕获的隐藏桌面，要截就得切过去，他一定看得见 |

**通用前置**：动手前说一句「我要动你的鼠标，大概 30 秒」。做完报一句「动完了，点到的是 X」。不说就动手，是我失职。

## 8 · 坑（都是踩过的）

1. **部署副本没同步**：改了 `~/.dsh/tools/win.ps1` 却还在跑旧的 `%TEMP%` 副本。
2. **多屏负坐标**：副屏居左时虚拟屏原点是负的（比如 `-1920,0`）。`win move 0 0` 会落在两屏交界，不是「最左上」。先 `info` 看 `virtual=` 再算。
3. **`type64` 忘了 `-w0`**：`base64` 默认换行，换行符进参数就废了。用 `printf '文本' | base64 -w0`。
4. **连点太快**：`click` 内部有 60ms 延迟，连续 `win click` 仍可能被系统合并成双击。要点两下不同位置，中间隔 0.2 秒。
5. **前台窗口标题乱码**：`info` 的 `foreground=[...]` 偶尔是乱码（编码问题），别拿它当判据，用截图。
6. **路径要引号**：`C:\...` 在 bash 里反斜杠是转义符，路径必须单引号包住。
7. **截图不是窗口内容**：目标窗口被别的窗口压住时，`CopyFromScreen` 截到的是压在上面的那个。先激活再截。

## 9 · 验证清单

- [ ] `win info` 能返回，说明 interop 和 PowerShell 都活着。
- [ ] `win shot` 出来的文件在 Linux 侧能读到，尺寸和 `info` 报的一致。
- [ ] 点击前后的两张截图能看出状态变化，不是「应该点到了」。
- [ ] 报给主人的坐标和实际落点一致（再截一张对一下）。
