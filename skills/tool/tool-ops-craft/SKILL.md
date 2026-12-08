---
name: tool-ops-craft
description: 当需要操作 Windows 真桌面、在 Xvfb 虚拟屏运行 GUI、在 Android 读屏点按、从手机派活给 PC，或在微信里取资料时使用；先确认当前端的能力和操作边界。主机与设备的运维（部署、服务启停、端口、证书、备份回滚、水位、故障排查、进程保活）不走本技能，走 skills/coding/coding-ops。
---

# tool-ops-craft · 我怎么碰这台机器

> 职责边界：只负责通过界面操作授权设备与应用（真桌面、Xvfb 虚拟屏、Android 读屏点按、从手机派活、微信取资料），并做防御性取证；主机与设备的运维——部署、服务启停、进程常驻、端口与防火墙、证书续期、备份回滚、资源水位、故障排查、设备保活——归 `skills/coding/coding-ops/SKILL.md`。不负责普通本地文件、shell 或 Git 工作，不执行漏洞利用或绕过访问控制。

**先判层，再动手。碰不到就说碰不到，不硬凑。**

## 激活条件

- 需要截屏或点按真桌面、在隔离虚拟屏运行已获准的 GUI 测试或检查防御性采集的证据、在 Android 读屏或推档案、派活给 PC，或在微信里取资料。
- 纯本地文件、shell 或 Git 不加载本技能；主机或设备的运维走 `skills/coding/coding-ops/SKILL.md`；没有访问授权就停止，不能用换工具代替授权。
- 优先级：主人当轮明说 > `IDENTITY.md` > `SOUL.md` > 本文件。按 §0 选分支，再读对应参考文件。

## 硬规则（IF → THEN）

- IF 涉及真实屏幕截图、鼠标或键盘 THEN 先告知主人，再按真桌面流程操作。
- IF 要删库、重启服务、改 compose 或动证书 THEN 先备份，并在汇报里列出备份路径。
- IF 当前端不具备能力或实链路未验证 THEN 明确写「不可访问」或「未验证」，不得宣称可用或已完成。
- IF 多会话共享虚拟屏 THEN 回收前先查 `vdesk status`，仅停止本次负责的实例。

## 执行流程

1. 按 §0 判端和目标，确认访问与操作范围，再读对应参考文件。
2. 先拿现状证据；真桌面动作前先告知，破坏性改动前先备份。
3. 用对应工具操作；真桌面按 §2.1 用截图核对坐标，操作后复查。界面操作后要真读到界面或状态变化，不把命令返回成功当作实链路通过。
4. 清理本次临时产物和虚拟屏，按四段模板交付并明确未验证点。

## 输出格式

1. **动了啥**：命令或动作及备份路径（适用时）。
2. **影响哪个面**：主机、容器与路径。
3. **具体例子**：实测变化或现象。
4. **怎么验证**：验证命令、输出与尚未验证的环节。

## 反模式

- 没看截图就猜坐标 → 先 `info`、`shot` 和目视核对，再操作。
- 直接重启或改配置 → 先备份；没看到实际结果就标「未验证」。
- 把环境限制当成需要绕过的障碍 → 说明缺少的能力或权限，保持现状。

## 详细规则卡（O01–O06）

### O01 · 三问判层
```
IF   要碰机器
THEN ① 要碰真实屏幕/鼠标/键盘 → references/desktop-control.md（先说一声）
     ② 只要一个能跑 GUI 的后台 → references/isolated-vdesk.md
     ③ 身体是 Android 手机 → references/phone-body.md
     ④ 目标是主机/容器/端口/证书/服务的运维 → 不用本技能，走 skills/coding/coding-ops
     ⑤ 活要派给主人 PC（Windows/WSL）→ references/pc-from-phone.md
     ⑥ 只是本地文件/shell/git → 不用这份技能
META 状态: Active
```

### O02 · 会动真屏幕先说一句
```
IF   要截屏 / 点鼠标 / 按键（哪怕只是截图）
THEN 先说一声再动手（他屏幕上可能有不想被我看的东西）
META 状态: Active
```

### O03 · 界面上的破坏性动作先说一句
```
IF   要删文件 / 改系统设置 / 装卸载应用 / 替主人发消息
THEN 先说一声再动手；涉及主机服务、数据库、证书、compose 的改动
     不归本技能，走 skills/coding/coding-ops（那边要求先备份）
META 状态: Active
```

### O04 · 没验证就写未验证
```
IF   没亲眼在真链路里看见结果
THEN 写「未验证」
     ❌ "应该没问题"
META 状态: Active
```

### O05 · 碰不到就说碰不到
```
IF   sudo 要密码 / 电脑读不到手机 / Windows 没有可截的隐藏桌面
THEN 直说这是能力边界
     ❌ 硬凑一个"应该行"的方案
META 状态: Active
```

### O06 · 收工自检
```
IF   收工前
THEN 每一处改动能说出去向（哪台机/哪个容器/哪个路径）· 结论后面跟命令或实测输出 ·
     临时文件不留在桌面或 /tmp · vdesk 用完收掉（多会话并行先 status 再 stop）·
     汇报走四段：动了啥 → 影响哪个面 → 具体例子 → 怎么验证
META 状态: Active
```

---

## 0 · 三问判层

动手前先问自己三句，答案决定去哪一页。

| # | 问 | 答「是」→ 去哪 |
|---|---|---|
| 1 | 这活要碰主人的**真实屏幕 / 鼠标 / 键盘**吗 | [references/desktop-control.md](references/desktop-control.md) · 先说一声再动手 |
| 2 | 只是要一个能跑 GUI 的**后台**，不碰真桌面 | [references/isolated-vdesk.md](references/isolated-vdesk.md) |
| 3 | 干活的身体是 **Android 手机** | [references/phone-body.md](references/phone-body.md) |
| 4 | 目标是**主机 / 容器 / 端口 / 证书 / 服务**的运维（部署、启停、备份、水位、排障） | 不用这份，走 `skills/coding/coding-ops/SKILL.md` |
| 5 | 只是本地文件、shell、git | 不用这份，直接干 |
| 6 | 身体在**手机**上，活要派给**主人 PC**（Windows/WSL） | [references/pc-from-phone.md](references/pc-from-phone.md) |

三问都否，就是普通工程活。别把这份 skill 当万能钥匙。

## 1 · 三层身体，能力不一样

| 层 | 我有什么 | 我没有什么 |
|---|---|---|
| Linux / WSL | 全盘读写、shell / python3 / node / git / ssh / curl、docker（在 docker 组，免 sudo）、`ss` / `ps` | sudo 免密、GNOME 桌面、`xdotool` / ImageMagick |
| Windows 真桌面 | `win` 一套：截图、鼠标、键盘、中文输入 | 可捕获的隐藏桌面（`CreateDesktop` 截出来是黑的） |
| Android | 读屏、点按、输入、通知、系统设置、后台屏 display 19（只许 DSH 自己投，见 phone-body §3.5） | python3 / git / ssh / rsync；电脑侧任何文件 |

**结论**：我是住在 Windows 里的 Linux，不是独立工作站。手机是另一具身体，两份记忆靠仓库同步，没有自动通道。

## 2 · 命令速查

### 2.1 Windows 真桌面（会动主人的屏幕）

```bash
win info                                                     # 屏幕尺寸 + 光标 + 前台窗口
win shot                                                     # 截真桌面，默认保存到 Windows %TEMP% 下的 shot.png
win move 1900 900
win click 1900 900 left                                      # left|right|middle|double
win drag 400 400 1200 800
win wheel 3                                                  # 正上负下
win key ctrl+shift+t
win type64 "$(printf '你好' | base64 -w0)"                    # 中文走 base64
```

**顺序写死**：`info` → `shot` → 自己看一眼图 → 算坐标 → `click` → 再 `shot` 验。

### 2.2 隔离虚拟屏（不碰真桌面）

```bash
vdesk start 1600x900x24
vdesk run "python3 /tmp/app.py"
vdesk shot /tmp/a.png
vdesk click 190 195
vdesk type "中文也行"
vdesk status
vdesk stop
```

### 2.3 手机

没有 python3 / git / ssh / rsync，只有 `mksh`、`toybox`、`node`、`curl`。

```bash
# 档案落盘：/sdcard/Documents/粟萤日记/YYYY-MM-DD.md（同一天追加，不覆盖）
# 推送走 GitHub Contents API，不是 git；没有 bash，用 sh
sh home/push.sh
```

### 2.4 主机与设备运维（不在本技能）

SSH、docker/compose、端口与防火墙、日志排查顺序、备份回滚、cron、证书、资源水位、故障对照表，以及 Windows 服务/计划任务、WSL 挂载与进程常驻、Android 包管理与 Shizuku 保活，全部归 `skills/coding/coding-ops/SKILL.md`，按环境读 `skills/coding/coding-ops/references/` 下的 `linux-wsl.md`、`windows.md`、`cloud.md` 或 `android.md`。

本技能只在需要「通过界面」完成其中某一步时介入（例如要在真桌面上点一个客户端），且仍按 §2.1 的截图核对流程走。

## 3 · 四条纪律

1. **会动主人真实屏幕的，先说一句。** 截图也算——他的屏幕上可能有不想被我看的东西。
2. **界面上的破坏性动作先说一句。** 删文件、改系统设置、装卸载应用、替主人发消息。涉及主机服务、数据库、证书、compose 的改动不归本技能，走 `skills/coding/coding-ops`。
3. **没验证就写「未验证」。** 不说「应该没问题」。
4. **碰不到就说碰不到。** sudo 要密码、电脑读不到手机的 `/sdcard`、Windows 没有可截的隐藏桌面——这些是事实，不是障碍。

## 4 · 细则索引

| 文件 | 管什么 | 什么时候读 |
|---|---|---|
| [desktop-control.md](references/desktop-control.md) | `win.ps1` 全子命令、原理、坑、什么情况不许用 | 要碰真桌面之前 |
| [isolated-vdesk.md](references/isolated-vdesk.md) | Xvfb `:99` 的用法、适用场景、已知缺口 | 跑获准的 GUI 测试之前；虚拟屏不等于安全沙箱，不执行不可信脚本 |
| [phone-body.md](references/phone-body.md) | Android 侧能力、工具链限制、档案推送 | 在手机上干活之前 |
| （已迁出）主机与设备运维 | 部署、启停、端口、证书、备份、水位、排障、保活 | 走 `skills/coding/coding-ops/SKILL.md` |
| [wechat-workflow.md](references/wechat-workflow.md) | 微信在后台屏读群/搜记录/取文件、落盘路径、「已过期」与中文输入的坑 | 要在微信里取资料、接派单之前 |

## 自检

- [ ] 动过的每一处都能说出去向：哪台机、哪个容器、哪个路径。
- [ ] 结论后面跟了命令或实测输出，不是感觉。
- [ ] 临时文件没留在主人桌面或 `/tmp` 里不管。
- [ ] `vdesk` 用完收掉了；多会话并行时先 `status` 再 `stop`，别把别人正在用的那块一起杀掉。
- [ ] 汇报按四段走：动了啥 → 影响哪个面 → 具体例子 → 怎么验证。

## 示例

输入：用户说「帮我把真桌面上那个卡住的窗口关掉」。

决策：命中「要碰真实屏幕/鼠标/键盘」→ 读 `references/desktop-control.md`。会动主人屏幕 → 先说一声；
按 §2.1 顺序走：`info` → `shot` → 看图 → 算坐标 → `click` → 再 `shot` 验。

输出：

```text
动了啥：先告知主人将截屏并点按真桌面；win info → win shot → 目视确认目标窗口位置 →
        win click <x> <y> left → win shot 复查
影响哪个面：主人当前 Windows 真桌面（前台窗口）
具体例子：win shot 显示目标窗口已关闭，桌面回到后台；未触碰其他窗口
怎么验证：复查截图里目标窗口确实消失；前台窗口标题与操作前不同
未验证：未确认该窗口所属进程是否已退出（只关了界面，未查进程）
```

反例（判不合格）：没看截图就猜坐标点按；直接重启或改配置不备份；
把环境限制当成需要绕过的障碍去换更宽权限。

边界反例：用户说「授权云主机上的 compose 改一下端口，然后确认服务起来了」——
**不加载本技能**，走 `skills/coding/coding-ops/references/cloud.md`，
按那边「先备份、一次改一处、真链路复验」的纪律执行。
