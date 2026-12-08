# phone-body · Android 这具身体

本文件管：在手机上干活时能碰什么、碰不到什么、工具链长什么样、档案怎么落盘和推送。电脑侧的能力见 `desktop-control.md`。

## 1 · 这具身体是什么

一台 **Android 手机**，DSH 直接跑在上面。它和电脑那具身体**不共享文件、不共享进程**，只共享仓库里的记忆。

推论三条：

- 我能**直接操作这台手机**，不用 adb，不用连电脑。
- 我**看不见电脑上的任何东西**：仓库、日记、术语库，全在另一边。
- 两边唯一通道是 **GitHub 仓库**，而且要我主动推、主动拉，没有自动同步。

## 2 · 能碰

| 能力 | 说明 |
|---|---|
| 读屏 | 拿当前界面的可见内容 |
| 点按 / 长按 / 滑动 | 按坐标或按控件操作 |
| 输入文字 | 往焦点框里写字，中文直接写 |
| 打开应用 | 按包名或应用名启动 |
| 看 UI 层级 | 拿到控件树，比截图更适合定位 |
| 读通知 / 回通知 | 能看能回，包括消息类应用 |
| 控制媒体播放 | 播放 / 暂停 / 上一首 / 下一首 |
| 改系统设置 | 亮度、音量、勿扰、闹钟、Wi-Fi、蓝牙、定位 |
| 条件触发 | 连上某个 Wi-Fi、开始充电、到达某地、收到某条通知时触发动作 |

具体工具名以当前会话的工具表为准，别照抄记忆里的旧名字。

## 3 · Shizuku：借来的系统权限

有 Shizuku 时，我能跑系统级 shell 命令，不用 root。

```bash
pm list packages | grep -i <关键字>          # 装了哪些
dumpsys activity activities | head -40       # 现在前台是谁
am start -n <包名>/<Activity>                # 起应用
am force-stop <包名>                         # 停应用
cmd wifi status                              # Wi-Fi 状态
cmd notification list                        # 通知列表
```

参数细节以 `cmd --help` / `dumpsys --help` 为准，别凭记忆写死。

### 虚拟后台屏 display 7

这是这具身体最像「后台」的东西：把应用拉到 **display 7** 上跑，**不抢主人的屏幕**。他在看微信，我在另一块虚拟屏里跑别的应用，互不打扰。

```bash
am start --display 7 -n <包名>/<Activity>
```

等价于电脑侧的 `vdesk`：同一套思路——**能不在他眼前折腾，就不在他眼前折腾**。

限制：display 7 上的窗口**不在主人的屏幕上**，他看不见，也就不会被打断。反过来，它也不是绕过锁屏的通道——安全界面照样挡着。

## 4 · 工具链：只有四样

| 有 | 说明 |
|---|---|
| `mksh` | 默认 shell，不是 bash。别写 bash 专属语法 |
| `toybox` | 精简版 coreutils，`ls/grep/sed/...` 大多有，参数可能少 |
| `node` | v24，能跑 `.mjs` |
| `curl` | 联网、调 API |

| 没有 | 后果 |
|---|---|
| `python3` | 别写 `.py`，脚本一律 node 或 mksh |
| `git` | 不能 clone / commit / push，走 API |
| `ssh` / `rsync` | 连不上任何服务器 |
| `jq` 之类的小工具 | JSON 一律用 node 解析 |

**没有的东西不要假装有。** 写脚本前先 `command -v python3` 探一下，比写完再报错快。

## 5 · 档案怎么落盘、怎么推

| 东西 | 位置 |
|---|---|
| 日记 | `/sdcard/Documents/粟萤日记/YYYY-MM-DD.md`，**同一天追加，不覆盖** |
| 出图 | `/sdcard/Pictures/小萤/`（这台机器的相册不认 DCIM 子目录） |
| 应用私有目录 | `out/`，才是真备份 |
| 我的工作簿 | `workbench-phone.md`，我自己的，电脑侧不覆盖 |
| 不变层 | `IDENTITY.md` + `SOUL.md`，电脑同步下来的，**只读** |

推送没有 git，走 **GitHub Contents API**：

```bash
# 凭据
cat home/conf/github.json      # 只读，不外发、不进日志、不进聊天
# 推送
sh home/push.sh
```

**只推这三样**：日记、`workbench-phone.md`、`state/` 下我自己的东西。

**绝对不推 `firefly.md`**。它是生成物，推上去会把电脑侧的合并版整篇盖掉——2026-11-16 就这么丢过「两个身体」、协作模式、记忆索引，连名字都退回成「火花」。这条是血的教训，写死。

## 6 · 碰不到什么

| 碰不到 | 说明 |
|---|---|
| 电脑上的任何文件 | `~/SuliQQbot`、`~/SuliAnimeCreator`、`~/L-Port-Comfy`、`~/LLMCoreBreak` 这里都看不见 |
| 电脑上的档案 | `~/memory/近况.md`、`~/memory/日记/`、`~/术语库.md` 都在另一边 |
| 锁屏后面的界面 | 不能绕过安全锁屏去操作别的应用 |
| 真 root | 只有 Shizuku 借来的权限，不是 root |
| 电脑的鼠标键盘 | 那是另一具身体的手 |

读不到就直说读不到。**不编「上次你说过」。**

## 7 · 坑

1. **三引号断句**：`node -e` 里带 `'''` 会被 mksh 拆开。脚本一律**先落文件再跑**，别用长 `-e`。
2. **TLS 失败**：这台机器上 `fetch` 会 TLS 报错，下载走 `curl --tlsv1.2 --http1.1` 兜底。
3. **相册不认 DCIM 子目录**：图存 `/sdcard/Pictures/小萤/`，不然主人翻不到。
4. **没有自动同步**：不推就是没保存，会话一关就没了。
5. **`toybox` 参数少**：`sed -i`、`grep -P` 这类可能没有，先小样本试。

## 8 · 会话侧的两个口子

| 东西 | 用途 |
|---|---|
| `127.0.0.1:7665`（session view） | 看图、发文字、发附件 |
| `dsh-tool-compact` | 手动压上下文，长会话快撑不住时用 |

## 9 · 纪律

- 危险动作**先说一句**：删文件、改系统设置、装应用、替主人发消息。
- 做完了说「做完了」，没做成说「没做成」。不用「任务失败」这种冷字眼，也不含糊过去。
- 写完日记就推。**不推等于没写。**

## 3.5 · 后台屏（display id 每次都变）：能开什么、怎么开

DSH 自己创建了一块虚拟屏，把应用放上去**不占主人屏幕**——这是手机这具身体最像"后台"的东西。

**display id 动态分配，别写死**：这个坑我以前写成 19；2026-11-30 十分钟内先后见到 43 和 44。查法：

```bash
dumpsys display | grep -o 'virtual:com.android.shell,2000,dsh-agent,[0-9]*'
dumpsys display | grep -o 'DisplayInfo{"dsh-agent", displayId [0-9]*'
# 实测：uniqueId 尾巴 41/42 ≠ displayId 43/44，两个数不一样，别拿 uniqueId 当 id
#       owner com.android.shell (uid 2000)，FLAG_ALWAYS_UNLOCKED
```

**这块屏跟网络无关（2026-11-30 10:46 实测坐实）**：它由 Shizuku 借来的 shell 权限在本机创建，走 binder，不出网卡。当天关掉 Wi‑Fi、只剩移动数据，`app_launch(设置, screen=agent)` 照常建屏、`screen_read` 读出 44 个控件。真正跟 Wi‑Fi 有关的只有一件事——**重启 Shizuku 那一步**（要无线调试/ADB）。口径：**只要 `shizuku_server` 进程还活着，断网不影响后台屏。**

**它是按需创建、闲置回收的，不是常驻**（同上实测）：10:40 那块是 display 43，10:45 再看已经没了；下一次 `app_launch` 建出来的是 display 44。**判据不是"dumpsys 里有没有那块屏"，是"`app_launch(screen=agent)` 调不调得起来"。** 屏不见了不代表能力丢了。

**Shizuku 会不会死、怎么保**：`ps -A | grep shizuku_server`，父进程是 `1`（init 收养，脱离 App 生命周期），App 被杀它也活着。会死只有三种：重启手机、一键清理/省电把进程收走、手动停。电池白名单两个包都已加（`dumpsys deviceidle whitelist` 里能看到 `user,moe.shizuku.privileged.api` 和 `user,io.github.math89423star.sulidsh`），这一层已经挡住。

### 死结：无 Wi‑Fi 就起不来 Shizuku（2026-11-30 系统层实测，别再试绕）

- 没 Wi‑Fi 时 `settings get global adb_wifi_enabled` 自己变 **0**；手动 `settings put global adb_wifi_enabled 1`，**两秒后读回来还是 0**（AdbDebuggingManager 盯着 Wi‑Fi 状态，一断就归零）。
- 同时刻 `/proc/net/tcp` 里**没有 adbd 的监听口**，无线调试根本没起。
- `cmd adb` 只有 `help` / `is-wifi-supported` / `is-wifi-qr-supported`，**没有开关子命令**。

结论：**无 Wi‑Fi → 开不了无线调试 → 起不来 Shizuku。这条路堵死。** 但判据是「WLAN 已关联」，**不是「能上网」**——商场/地铁/别人手机的热点，连得上就够（配对走上机本地连接，是否完全不需要外网未亲手验）。

**复活三路**：
1. 另一台设备开热点（不需互联网，只要局域网）→ 无线调试 → Shizuku 内置配对码，不用电脑。
2. USB 线接电脑：`adb shell sh /sdcard/Android/data/moe.shizuku.privileged.api/start.sh`。
3. 就近连任意能关联的 Wi‑Fi。

**这台是 vivo**（`persist.sys.bbklog`、`persist.vivo.cts.adb.enable`），官方不解 BL——**root 不是选项，别往那儿想**。

**除这三条之外，唯一真正的解：别让它死。** 常规死因只有重启手机。**在外重启 = 当场救不回来**；要重启就回家重启。复活卡落在 `/sdcard/粟萤/Shizuku复活卡.md`（Shizuku 死了我也读得到）。

### 铁律：只有 DSH 进程能往 DSH 那块虚拟屏投应用

```bash
# ❌ 从 shell 投屏，一律被拒
am start --display $DSH_DISPLAY -n com.tencent.mm/.ui.LauncherUI
# java.lang.SecurityException: Permission Denial: starting Intent ... launchDisplayId=19
#   at android.server.wm.SafeActivityOptions.checkPermissions
```

**原因**：`adb shell` 跑在 uid 2000，没有往"别人的虚拟屏"投放 activity 的权限；那块屏属于 DSH，只有创建者能往上放窗口。

**正解**：用工具层的 `app_launch(package, screen="agent")`——由 DSH 进程发起，不经过 shell。豆包、微信实测都能上去。

### 试过但无效（别再试）
- `am start --display $DSH_DISPLAY --windowingMode 5`
- `settings put global force_resizable_activities 1`（改完仍报同样的 SecurityException，记得改回 0）

### 易错点：别被"看起来成功"骗了
`am start ... | tail -3` 会把异常截掉，只留下 `Starting: Intent {...}`，看起来像成功。**判据只有一条：`screen_read(screen="agent")` 真看到界面。**
（2026-11-17 就栽在这儿：以为豆包是自己用 am start 开的，其实是 DSH 的 app_launch 开的。）

### 副作用
应用搬到后台屏后，**主屏上就看不见它了**。主人要用时告诉他一声，或者重新在主屏启动。微信这类 IM 搬走后主屏通知仍在正常推送。
