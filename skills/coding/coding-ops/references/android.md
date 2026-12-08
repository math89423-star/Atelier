# android · Android 设备运维

本文件管：Android 设备上的包管理、组件启停、系统状态读取、后台屏、进程保活与无线调试。**在手机界面上读写点按**（读屏、输入、通知、微信取资料）归 `skills/tool/tool-ops-craft/references/phone-body.md`；从手机派活给 PC 见 `skills/tool/tool-ops-craft/references/pc-from-phone.md`。

**判据先行**：先确认手里的权限层级——普通 shell、Shizuku 借来的 shell、还是真 root。三者能做的事完全不同。

## 0 · 权限层级决定能力

| 层级 | 怎么来 | 能做什么 |
|---|---|---|
| 应用内 API | 设备上的运行时工具 | 读屏、点按、输入、通知、媒体、系统设置 |
| shell（uid 2000） | Shizuku 借来的系统权限 | `pm` / `am` / `dumpsys` / `cmd`，无需 root |
| root | 解 BL + 刷机 | 全部；**多数机型官方不解 BL，不是选项** |

`adb shell` 与 Shizuku 的 shell 都跑在 uid 2000。**借来的权限不是 root**，不要按 root 的能力预期去规划。

## 1 · 包与组件

```bash
pm list packages | grep -i <关键字>          # 装了哪些
pm list packages -3                          # 只看第三方
dumpsys package <包名> | head -60            # 版本、权限、安装位置
am start -n <包名>/<Activity>                # 起应用
am force-stop <包名>                         # 停应用
am start -a android.intent.action.VIEW -d <url>   # 打开链接
```

参数细节以 `cmd --help` / `dumpsys --help` / `am --help` 为准，**别凭记忆写死参数**。

## 2 · 系统状态取证

```bash
dumpsys activity activities | head -40       # 现在前台是谁
dumpsys display | grep -i virtual            # 有哪些虚拟屏
dumpsys deviceidle whitelist                 # 电池白名单（保活相关）
dumpsys battery                              # 电量与充电状态
cmd wifi status                              # Wi-Fi 状态
cmd notification list                        # 通知列表
settings get global <键>                     # 读系统设置
getprop | grep -i <关键字>                   # 机型与系统属性
```

排查「应用被杀 / 后台被限」时，`dumpsys deviceidle whitelist` 与电池优化设置是关键证据。

## 3 · 后台屏（虚拟 display）

把应用拉到虚拟屏上跑，**不占用户主屏**。等价于电脑侧的 `vdesk`。

**三条实测铁律**（细节与证据见 `phone-body.md` §3.5）：

1. **display id 每次都变，别写死。** 它是按需创建、闲置回收的，不是常驻。判据不是「dumpsys 里有没有那块屏」，而是「调不调得起来」。
2. **只有创建者进程能往那块屏投应用。** 从 shell 用 `am start --display <id>` 会报 `SecurityException`（`checkPermissions`）。必须由创建该屏的进程发起。
3. **它走 binder，不出网卡。** 断网不影响已建的后台屏；但**重启 Shizuku 那一步需要 Wi-Fi**（见 §4）。

副作用：应用搬到后台屏后**主屏上就看不见它了**。用户要用时告知一声。

## 4 · 进程保活与 Shizuku

Shizuku 是这具身体的能力底座。它死了，shell 层能力全部消失。

```bash
ps -A | grep shizuku_server                  # 活着吗
dumpsys deviceidle whitelist | grep -i shizuku   # 电池白名单有没有它
```

**存活规律**：父进程是 `1`（init 收养），脱离 App 生命周期，App 被杀它也活着。**会死只有三种**：重启手机、一键清理/省电收走进程、手动停。

**保活手段**：把 Shizuku 与宿主 App 加入电池优化白名单（`dumpsys deviceidle whitelist` 里能看到即生效）。

### 4.1 死结：无 Wi-Fi 起不来 Shizuku

系统层机制：没 Wi-Fi 时 `settings get global adb_wifi_enabled` 会自己变 0；手动 `settings put global adb_wifi_enabled 1` 后读回来还是 0（AdbDebuggingManager 盯着 Wi-Fi 状态，一断就归零）；同时 `/proc/net/tcp` 里没有 adbd 监听口。

**结论：无 Wi-Fi → 开不了无线调试 → 起不来 Shizuku。这条路堵死，别再试绕。**

判据是「**WLAN 已关联**」，不是「能上网」——热点只要连得上就够。

复活三路：

1. 另一台设备开热点（不需互联网，只要局域网）→ 无线调试 → 用 Shizuku 内置配对码
2. USB 线接电脑：`adb shell sh /sdcard/Android/data/moe.shizuku.privileged.api/start.sh`
3. 就近连任意能关联的 Wi-Fi

**除这三条之外唯一真正的解是别让它死。** 在外重启手机 = 当场救不回来；要重启就回家重启。复活卡应落在设备本地可读的位置。

### 4.2 试过但无效的绕法（别再试）

- `am start --display <id> --windowingMode 5`
- `settings put global force_resizable_activities 1`（改完仍报同样的 SecurityException，**记得改回 0**）

## 5 · 工具链边界

Android 侧只有四样：`mksh`（不是 bash）、`toybox`（精简 coreutils，参数可能少）、`node`、`curl`。

**没有**：`python3`、`git`、`ssh`、`rsync`、`jq`。

推论：

- 脚本一律 node 或 mksh，**别写 bash 专属语法**、别写 `.py`。
- 连不上任何服务器；Git 操作走 GitHub Contents API。
- JSON 用 node 解析。
- `sed -i`、`grep -P` 这类可能不存在，先小样本试。
- 写脚本前先 `command -v <工具>` 探一下，比写完再报错快。

## 6 · 常见故障对照

| 症状 | 先查 | 常见原因 | 处理 |
|---|---|---|---|
| shell 层命令全失效 | `ps -A \| grep shizuku_server` | Shizuku 死了 | 按 §4.1 三路复活；白名单已加则只剩重启手机 |
| 起不了 Shizuku | `cmd wifi status` | 无 Wi-Fi，无线调试起不来 | 连任意可关联的热点，或 USB 接电脑 |
| `am start --display` 报 SecurityException | 是否从 shell 发起 | 往别人的虚拟屏投应用无权限 | 由创建该屏的进程发起 |
| 后台屏不见了 | 能否重新调起来 | 按需创建、闲置回收 | 判据是「调不调得起来」，不是 dumpsys 里有没有 |
| 应用被杀、后台被限 | `dumpsys deviceidle whitelist` | 电池优化 | 加白名单 |
| 命令报参数错误 | `--help` | toybox 参数比 GNU 少 | 先小样本试，不凭记忆写死 |
| 脚本跑不了 | `command -v python3` | 设备上没有 python | 改 node 或 mksh |
| 「看起来成功」但界面没变 | 是否真读到界面 | `am start \| tail` 会截掉异常 | 判据只有一条：真读到界面 |

## 7 · 纪律

1. **先确认权限层级**，别按 root 的能力预期规划。
2. **危险动作先说一句**：删文件、改系统设置、装应用、替用户发消息。
3. **参数以 `--help` 为准**，不凭记忆写死；toybox 与 GNU 不同。
4. **display id 不写死**，每次查。
5. **「看起来成功」不算成功**，要真链路验证（读到界面 / 状态变化）。
6. **能力边界直说**：读不到就读不到，不编「上次你说过」。
