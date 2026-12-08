# isolated-vdesk · 隔离虚拟屏

本文件管：`~/.dsh/tools/vdesk.py` 这一套 Xvfb 虚拟显示——怎么起、怎么跑 GUI、怎么截图和注入输入、什么时候该用、哪里有缺口。

## 1 · 定位

等价于手机侧的 display 7：**一块不属于主人的屏幕**。程序在里面开窗口、被点、被打字，主人的真桌面一点不动。

```text
Xvfb :99  ←── 无窗口管理器、无音频、纯后台
   ├── 应用窗口（没有标题栏，坐标自己摆）
   ├── vdesk shot   ← X get_image 抓根窗口
   └── vdesk click/type/key  ← XTEST 合成事件
```

## 2 · 什么时候用

| 场景 | 为什么放这里 |
|---|---|
| GUI 自动化 / 端到端测试 | 跑崩了也只是虚拟屏里的事 |
| 跑不信任的脚本 | 它看不到真桌面，也抢不到焦点 |
| 批量截图、批量点按 | 可以并发跑，不打断主人 |
| 无头浏览器 / Electron 程序 | 有 `DISPLAY` 就能起 |
| 验证「程序能不能正常渲染」 | 有图有真相，比读日志直观 |

**什么时候不用**：目标是 Windows 原生程序（虚拟屏里跑不了 Windows GUI），或者主人就在旁边看着、需要他接手的交互——那走 `win`（见 `desktop-control.md`）。

## 3 · 命令

| 命令 | 形态 | 做什么 |
|---|---|---|
| `start` | `vdesk start [WxHxD]` | 起 Xvfb `:99`，默认 `1600x900x24`；已在跑就只报 pid |
| `status` | `vdesk status` | `up :99 1600x900 pid=…` / `down` |
| `run` | `vdesk run "<shell 命令>"` | 带 `DISPLAY=:99` 后台起程序，stdout/stderr 丢弃 |
| `shot` | `vdesk shot [out.png]` | 截整屏，默认 `/tmp/vdesk-shot.png` |
| `move` | `vdesk move x y` | XTEST 移指针 |
| `click` | `vdesk click x y [btn]` | `1` 左、`3` 右，按下/抬起各停 60ms |
| `drag` | `vdesk drag x1 y1 x2 y2` | 按下 → 12 等分插值 → 抬起 |
| `wheel` | `vdesk wheel n` | 正数上滚（按钮 4）、负数下滚（按钮 5） |
| `key` | `vdesk key ctrl+shift+t` | keysym 查表，组合键按下/倒序抬起 |
| `type` | `vdesk type "任意文本"` | 逐字符注入，中文走临时 keysym 映射 |
| `stop` | `vdesk stop` | 杀 Xvfb 进程组，删 pidfile |

环境变量 `VDESK_DISPLAY` 可以换显示号，但 pidfile 写死 `/tmp/vdesk-99.pid`，换号要自己管。

## 4 · 一次完整流程

```bash
export PATH="$HOME/.dsh/tools:$PATH"

vdesk start 1600x900x24
vdesk status
vdesk run "python3 /tmp/app.py > /tmp/app.log 2>&1"   # 输出自己收，别指望 run 打印
sleep 1.5
vdesk shot /tmp/a.png
vdesk click 190 195
vdesk type "中文也行"
vdesk key ctrl+s
vdesk shot /tmp/b.png
vdesk stop
```

两步截图必须都看。**只看 after 不看 before，等于没验证。**

## 5 · 原理

| 动作 | 实现 |
|---|---|
| 起屏 | `Xvfb :99 -screen 0 1600x900x24 -nolisten tcp`，`start_new_session=True`，pid 写 `/tmp/vdesk-99.pid`，日志写 `/tmp/vdesk-99.log` |
| 就绪判定 | 起完轮询 50 次（每次 0.1s）连一次 `Xlib.display.Display`，连上才算好 |
| 截图 | `root.get_image(0,0,w,h, ZPixmap)` 拿原始像素 → `BGRX` → PIL `RGB` → PNG。**不经过任何外部工具**，快且无依赖 |
| 鼠标 | `Xlib.ext.xtest.fake_input(MotionNotify / ButtonPress / ButtonRelease)` |
| 键盘 | `keysym_to_keycode` 查键码，没有就走别名表 |
| 中文输入 | 从 255 往下找空闲键码，`change_keyboard_mapping` 临时绑 `0x01000000+ord(ch)`，按一下，收尾清空 |
| 收工 | `os.killpg` 杀整个进程组 |

`-nolisten tcp` 意味着**只有本机能连**，别想着从外面接进来。

## 6 · 实测（2026-11-16）

```text
$ vdesk start 1600x900x24          # 已经有实例在跑时
up :99 1600x900 pid=39251
already running :99 pid=39251

$ vdesk run "python3 /tmp/tktest.py"
launched on :99: python3 /tmp/tktest.py pid=149577

$ vdesk shot /tmp/vdesk-test.png
saved=/tmp/vdesk-test.png 1600x900

$ vdesk stop
stopped pid=39251
```

全新起一块屏时，第一行是 `started :99 <WxHxD> pid=… (no WM, 纯后台)`。

tkinter 窗口能正常渲染、能截到，**但确实没有标题栏**，中文字形显示成方块（见下节）。

## 7 · 已知缺口

1. **没装 CJK 字体**。截图里中文是方块或缺字（实测「中文测试方块」显示成「中文▯▯▯方▯」）。**注入本身是对的**——字进去了，只是渲染不出来。装 `fonts-noto-cjk` 就能好，但要 sudo 密码。
2. **没有窗口管理器**。窗口没有标题栏、边框、最小化/最大化；新窗口常落在 `(0,0)` 互相压住；弹窗不会自动居中；没有 Alt+Tab。
3. **`run` 吞输出**。stdout/stderr 都指向 `DEVNULL`，程序报错你看不见。**一律自己重定向**：`vdesk run "cmd > /tmp/x.log 2>&1"`。
4. **全局单例**。pidfile 只有 `/tmp/vdesk-99.pid`，所有会话共用一块 `:99`。`vdesk stop` 会把别人正在用的屏一起杀掉——**多会话并行时先 `status`，别随手 stop**。
5. **`stop` 不杀应用**。`run` 起的程序是独立进程组，Xvfb 死了它们还在，之后会报 `cannot open display`。收工前自己 `pkill -f <你的程序>`。
6. **没有音频、没有 GPU**。Xvfb 不出声，3D/WebGL 走软件渲染或者直接失败。要测这些，别指望这块屏。
7. **没有剪贴板管理器**。X11 选区要有客户端持有，纯 `Ctrl+C` 之后没人接，粘贴可能拿不到。

## 8 · 依赖

```bash
which Xvfb                                  # /usr/bin/Xvfb
python3 -c "import Xlib, PIL; print('ok')"  # xlib + Pillow
```

缺了就装（要 sudo 密码，先问主人）：

```bash
sudo apt install -y xvfb python3-xlib python3-pil fonts-noto-cjk
```

## 9 · 排障

| 症状 | 原因 | 怎么办 |
|---|---|---|
| `status` 说 `down (ConnectionRefusedError)` | pidfile 在、进程死了 | `vdesk stop` 清掉残留，再 `start` |
| `Xvfb died: Server is already active for display 99` | 另一个 `:99` 占着 | `ps aux \| grep Xvfb` 看清是谁，别乱杀 |
| 截图全黑 | 程序没连上 `:99`，或者已经崩了 | `DISPLAY=:99 xdpyinfo` 探一下；看自己的日志 |
| `no keycode for 'xxx'` | keysym 名写错 | 用别名表：`enter esc tab space up down left right home end pageup pagedown` |
| `ModuleNotFoundError: Xlib` | 缺 python3-xlib | 装依赖 |
| 中文显示方块 | 没装 CJK 字体 | 装字体，或者**别靠截图验证中文** |

**中文验证的正确做法**：让程序把收到的字符串写进日志文件，读日志。截图看不出来。

## 10 · 和 `win` 的分工

| 我要做的事 | 用哪个 |
|---|---|
| 跑 Linux GUI / 无头浏览器 / 自动化测试 | `vdesk` |
| 点 Windows 上的程序 | `win` |
| 验证网页渲染 | 优先 `vdesk`；必须看真机效果才用 `win` |
| 批量、可重复、不需要人看 | `vdesk` |
| 需要主人接手、需要真实输入法 | `win` |

判据一句话：**能不碰真桌面就不碰。**
