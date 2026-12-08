---
name: coding-git
description: 安全地操作 Git 仓库——提交、推送、分支与 worktree、高危操作前的只读盘点与备份、跨库批量写操作的熔断，以及仓库损坏（could not parse HEAD、object file is empty）的诊断与恢复。当用户说「提交」「推送」「整理仓库」「同步到其他项目」「批量改名」「仓库坏了」「git 报错」「恢复」或要求对多个仓库做写操作时使用。
---

# coding-git · 仓库操作与仓库安全

> 职责边界：负责版本控制动作与仓库自身的安全——提交、推送、分支、worktree、动 `.git` 前的前置盘点与备份、跨库批量写操作的熔断、仓库损坏的诊断与恢复。**改代码内容**归 `skills/coding/coding-core/SKILL.md`；**只读审查 diff/PR** 归 `skills/coding/coding-review/SKILL.md`；**主机与服务运维**（含仓库所在文件系统的磁盘与 I/O 健康）归 `skills/coding/coding-ops/SKILL.md`；**会花钱或不可逆的外部操作**归 `skills/tool/tool-ops-paid/SKILL.md`。

**动仓库之前先问三句：这次要写什么？写在哪？坏了怎么退？答不上来就别动手。**

## 激活条件

| IF（触发信号） | THEN（路由） |
|---|---|
| 提交、推送、拉取、切分支、建 tag、解决冲突 | 用本文件的日常纪律，不读附件 |
| 要删目录、批量改名、批量移动文件、动 `.git`、改 remote | 先走「高危前置盘点」，再按需读 [references/worktree-branches.md](references/worktree-branches.md) |
| 要对两个以上仓库做写操作，或写批处理脚本 | 读 [references/batch-cross-repo.md](references/batch-cross-repo.md)；不满足熔断条件就不执行 |
| 报 `could not parse HEAD`、`object file ... is empty`、`fatal: bad object`、仓库打不开 | 读 [references/recovery.md](references/recovery.md)；先只读诊断，不写不删 |
| 仓库所在磁盘疑似 I/O 阻塞（命令无响应、进程启动超时、`dmesg` 有 I/O 报错） | 停止一切 git 写操作与 `fsck`，转 `skills/coding/coding-ops/SKILL.md` 查 `references/linux-wsl.md` 的磁盘与 I/O |
| 用户只要求审查 diff / PR | 不用本技能，走 `skills/coding/coding-review/SKILL.md` |
| 用户只要求改代码，不涉及提交 | 走 `skills/coding/coding-core/SKILL.md` |
| 用户要求「整理目录」「改个名」「同步一下」 | **不得自行扩大为跨库写链路**；先确认范围，按「范围授权」规则办 |

## 硬规则（IF → THEN）

### 范围与授权

- IF 用户的请求是整理、改名、同步这类**范围模糊**的词 THEN 先用只读命令盘出实际影响面（哪些仓库、哪些路径、哪些文件），把范围写出来等确认；不把「改个名」执行成「跨库 rm → rsync → add → commit → push」。
- IF 计划的操作链路比用户描述的多出「删」「覆盖」「推送」中的任意一项 THEN 单独列出这一步并等确认，不夹带在原任务里执行。
- IF 用户明确说了操作范围 THEN 严格按该范围执行；发现范围不够时停下说明，不自行扩大。

### 高危前置盘点（动 `.git`、删目录、批量改文件之前）

- IF 要执行上述高危操作 THEN 先跑只读盘点并把结果写进汇报：`git status --short`、`git log --oneline origin/main..HEAD`（未推送提交）、`git worktree list`、`git branch -vv`（本地私有分支）、`git stash list`。
- IF 盘点发现**未推送提交、worktree、本地私有分支、stash** 中的任意一项 THEN 先做可验证备份（`git bundle create <file> --all` 或 clone 到另一路径），并用 `git bundle verify` 或在新 clone 里 `git log` 确认备份可用，之后才允许动 `.git`。
- IF 备份未验证可解开 THEN 视为没有备份，不得继续。
- IF 远端有完整备份且本地无未推送内容 THEN 仍需在汇报里写明「远端可恢复」这一依据，不省略这一步判断。

### 批处理熔断

- IF 要对多个仓库做写操作 THEN 先在**一个**仓库完整跑通并停下汇报，等确认后再继续其余仓库；不一次跑完三个。
- IF 写批处理脚本 THEN 开头加 `set -euo pipefail`；任一步非零退出即中止，不允许「报错也往下跑」。
- IF 脚本含 `rm`、`rsync --delete`、`git add -A`、`git clean` THEN 先用只读方式列出将被删除或覆盖的完整路径清单，交给用户确认后再执行。
- IF 脚本既改文件又推送 THEN 拆成两步：改动落地并确认后，再单独执行推送。
- IF 批量操作中任一仓库出现异常 THEN 立即停止全部后续仓库，先诊断这一个，不继续踩踏。

### 不可逆操作

- IF 要 `push --force`、`reset --hard`、`clean -fd`、`branch -D`、`filter-branch` / `filter-repo` THEN 单独说明影响范围与可恢复性，等明确确认。
- IF 要改 remote 地址或删除远端分支 THEN 先确认新地址可达、旧分支已不需要。

### I/O 与环境

- IF 仓库位于 `/mnt/c` 等 drvfs 路径 THEN 高频 git 操作前先迁移到 WSL 原生文件系统（`~/` 下），跨系统大量小文件读写易丢写；迁移前先确认无未推送内容。
- IF 刚做完海量小文件的删除或拷贝 THEN 不要立刻触发 git 高并发写对象；先确认 I/O 队列已落定（看系统负载与 `dmesg`）。
- IF 出现命令无响应、进程启动超时、`dmesg` 有 I/O 报错 THEN 停止 git 写操作；**禁止**在此状态下跑 `git fsck --full`、并发 `git clone` 或任何全库遍历。

### 损坏与恢复

- IF 报 `could not parse HEAD` 或 `object file ... is empty` THEN 先只读诊断（`git status`、`git log`、看 `.git/HEAD` 与对象文件大小），不写不删。
- IF 需要保留现场 THEN 用 `mv` 把受损目录改名，不使用 `rm`。
- IF 有 bundle 备份 THEN 先 `git bundle verify <file>`；只有返回 complete history 才认定备份可用。
- IF 恢复过程涉及多个步骤 THEN 每步停下等确认，不一口气跑完。

### 汇报

- IF 交付 THEN 写清：动了哪些仓库与路径、备份在哪、推送结果、未验证项、回滚方式。
- IF 有未推送提交或私有分支被触及 THEN 明确写出它们的去向与恢复方式。

## 执行流程

1. **判范围**：确认本次要写什么、写在哪几个仓库；范围模糊就先用只读命令盘出影响面并等确认。
2. **只读盘点**：`git status --short`、`git log --oneline origin/main..HEAD`、`git worktree list`、`git branch -vv`、`git stash list`。记录未推送提交、worktree、私有分支。
3. **备份**：盘点发现未推送内容或要动 `.git` 时，先 `git bundle create` 并 `git bundle verify` 验证；备份路径写进汇报。
4. **试运行**：多仓库操作先在一个仓库完整执行并停下汇报；单仓库操作先在小范围验证命令正确。
5. **执行**：一次只动一处；批处理带 `set -euo pipefail`；删除/覆盖前已列清单并获确认；改动与推送分两步。
6. **复验**：`git status` 确认工作区状态符合预期、`git log --oneline -1` 确认提交生成、推送后比对本地与远端 commit hash。
7. **交付**：按输出格式汇报，含备份路径、未验证项与回滚方式。

## 输出格式

```text
【范围】<本次触及的仓库与路径；范围依据（用户原话 / 只读盘点结果）>
【盘点】<未推送提交数 / worktree / 私有分支 / stash；无则写无>
【备份】<备份方式与路径 + 验证结果；不需要则写不需要及理由>
【动了啥】<命令或动作；删除/覆盖的路径清单>
【验证】<git status / git log / 远端 hash 比对的实际输出>
【未验证】<未覆盖的环节及原因；无则写无>
【回滚】<如何退回改动前状态>
```

## 自检

- [ ] 操作范围与用户授权一致；没有把整理/改名扩大成跨库 rm→rsync→add→commit→push。
- [ ] 高危操作前已跑只读盘点，未推送提交、worktree、私有分支、stash 都已记录。
- [ ] 存在未推送内容或动了 `.git` 时，备份已做且 `git bundle verify` 通过。
- [ ] 多仓库操作先在一个仓库试运行并停下汇报；批处理脚本带 `set -euo pipefail`。
- [ ] `rm` / `rsync --delete` / `git add -A` / `git clean` 的目标清单已列出并获确认。
- [ ] 改动与推送分成两步；不可逆操作单独确认过。
- [ ] 仓库不在 drvfs 路径，或已说明风险；I/O 异常时没有跑 `fsck --full` 与并发 clone。
- [ ] 七个交付字段齐全；备份路径、验证输出与回滚方式真实可执行。

## 反模式

- IF 把「改个名」执行成跨三个仓库的 rm → rsync → add → commit → push THEN 判越权：范围扩大必须单独确认。
- IF 第一个仓库报错还继续跑下一个 THEN 判不合格：失败即停，先诊断。
- IF 仓库有未推送的本地私有分支或 worktree，却直接动 `.git` THEN 判高危：先备份并验证。
- IF 在 I/O 已阻塞的机器上跑 `git fsck --full` 或并发 `git clone` THEN 判二次踩踏：会把宿主机拖死。
- IF 用 `rm` 清理受损仓库目录 THEN 判破坏现场：用 `mv` 改名保留。
- IF 脚本没有 `set -euo pipefail` 就批量执行 THEN 判不合格：一步失败必须中止全链。
- IF 批量脚本里 `git add -A` 且没先看 diff THEN 判不合格：可能把无关文件、缓存、大文件一起提交。
- IF 恢复时一口气跑完全部步骤 THEN 判不合格：每步停下确认。
- IF 汇报里只说「已恢复」却没给备份路径与验证输出 THEN 判不合格。

## 示例

```text
[输入]
把 Agent-Skills 的技能目录整理一下，然后同步到另外两个项目里。

[决策]
「整理 + 同步」范围模糊且指向多仓库写操作 → 读 references/batch-cross-repo.md。
先用只读命令盘出实际影响面，不直接写脚本；同步涉及覆盖与推送，必须单独确认。

[输出]
【范围】待确认。已完成只读盘点，尚未执行任何写操作：
        - Agent-Skills：skills/ 下 56 个技能目录，无未推送提交（origin/main 与 HEAD 一致）
        - 另两个项目：<仓库名> 有 3 个未推送提交、1 个 worktree；<仓库名> 无未推送内容
        拟同步范围：skills/coding、skills/creation、skills/tool 三个目录
        风险：<仓库名> 的 worktree 与未推送提交会被覆盖操作波及
【盘点】Agent-Skills 无；<仓库名> 未推送 3 个提交、worktree 1 个、无 stash；<仓库名> 无
【备份】未执行——等待范围确认后再对 <仓库名> 做 git bundle create 并 verify
【动了啥】无。本轮只读。
【验证】git status --short / git log --oneline origin/main..HEAD / git worktree list 均已实跑
【未验证】未确认两个项目侧技能目录的现有差异（需逐目录 diff）
【回滚】无改动，无需回滚
等待：确认同步范围与是否允许覆盖后，再按「先单库试运行 → 确认 → 其余仓库」推进。
```

反例（判不合格）：自己写 `sync-3tier.sh` 跨三库执行 `rm` → `rsync` → `git add -A` → `commit` → `push`；
不盘点就动有 worktree 和未推送私有分支的仓库；第一个库报错后继续跑下一个；
I/O 已阻塞时跑 `git fsck --full` 把宿主机拖死。

## 参考文件

| 文件 | 管什么 | 什么时候读 |
|---|---|---|
| [batch-cross-repo.md](references/batch-cross-repo.md) | 跨库与批量写操作：熔断、试运行、删除清单、推送分离、脚本要点 | 要对两个以上仓库做写操作，或写批处理脚本 |
| [recovery.md](references/recovery.md) | 仓库损坏诊断与恢复：0 字节对象与 HEAD 解析失败的成因、只读诊断顺序、fsck 禁忌、bundle 验证、保留现场、抢救未推送提交 | 仓库报错或打不开 |
| [worktree-branches.md](references/worktree-branches.md) | worktree、本地私有分支、未推送提交的保护：盘点、备份、常见误操作 | 要动 `.git`、删目录、批量改文件 |
