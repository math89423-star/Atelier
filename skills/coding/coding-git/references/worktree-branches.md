# worktree-branches · worktree、私有分支与未推送提交的保护

本文件管：动 `.git`、删目录、批量改文件之前必须做的盘点与备份，以及 worktree 和本地私有分支的常见误操作。

**核心一句：仓库里最值钱的东西不是代码，是那些「只在本地、远端没有」的提交。代码丢了能重写，这部分丢了就没了。**

## 0 · 盘点命令（只读，先跑这五条）

```bash
git status --short                          # 工作区状态
git log --oneline origin/main..HEAD         # 未推送的提交（按实际远端分支改）
git worktree list                           # 挂了几个 worktree
git branch -vv                              # 本地分支与跟踪关系
git stash list                              # 有没有 stash
```

`git branch -vv` 里 `[origin/xxx: ahead N]` 表示有 N 个未推送提交；`[origin/xxx: gone]` 表示远端分支已不存在。

**这五条是只读的，跑它们不会让情况变坏。** 任何高危操作前都要先跑，并把结果写进汇报。

## 1 · 什么算「本地独有」

以下四类内容**远端没有**，一旦损坏或被覆盖就难以恢复：

| 类型 | 怎么发现 | 风险 |
|---|---|---|
| 未推送提交 | `git log --oneline origin/main..HEAD` 有输出 | 删仓库、改历史、强制覆盖都会丢 |
| 本地私有分支 | `git branch -vv` 里没有 `[origin/...]` 跟踪 | 远端完全没有副本 |
| worktree | `git worktree list` 有多行 | 额外工作目录共享同一个 `.git`，删主目录会连带出问题 |
| stash | `git stash list` 有输出 | 存在 `.git` 内，不在提交历史里 |

**动 `.git` 之前，这四类只要有一项非空，就必须先备份。**

## 2 · 备份方式

### 2.1 bundle（推荐，含全部 ref）

```bash
git bundle create ~/backups/<repo>-$(date +%Y%m%d-%H%M).bundle --all
git bundle verify ~/backups/<repo>-$(date +%Y%m%d-%H%M).bundle
```

- `--all` 包含所有分支、tag、HEAD
- **必须 verify**：只有返回 `The bundle records a complete history` 才算可用
- 备份路径放在仓库之外，避免被后续操作波及

### 2.2 完整 clone 到另一路径

```bash
git clone --mirror <repo> ~/backups/<repo>-mirror-$(date +%Y%m%d-%H%M)
git -C ~/backups/<repo>-mirror-$(date +%Y%m%d-%H%M) log --oneline -3   # 验证能读
```

`--mirror` 会复制所有 ref（含未推送分支）。clone 后要实际 `git log` 验证，不看退出码就当成功。

### 2.3 只保工作区改动

未提交的改动不在任何提交里，`bundle` 抓不到。处理方式：

```bash
git diff > ~/backups/<repo>-worktree-$(date +%Y%m%d-%H%M).patch   # 已跟踪文件的改动
git status --short                                                # 未跟踪文件单独拷
```

未跟踪文件（新建的、没 `git add` 的）要手工拷到仓库外。

## 3 · worktree 的坑

worktree 让一个仓库有多个工作目录，**共用同一个 `.git`**。

```bash
git worktree list
```

| 误操作 | 后果 |
|---|---|
| 直接 `rm -rf` 某个 worktree 目录 | `.git/worktrees/` 里残留元数据，`git worktree list` 一直报错 |
| 在主目录做 `git gc` / `repack` 时其他 worktree 正在写 | 可能损坏对象 |
| 删主仓库目录 | 所有 worktree 一起失效 |
| 对同一分支在两个 worktree 同时改 | git 会拒绝检出，但强制操作会导致混乱 |

正确移除：

```bash
git worktree remove <path>          # 干净时
git worktree prune                  # 清理已被手动删除的元数据
```

**有 worktree 的仓库属于高危结构，任何动 `.git` 的操作前必须先备份。**

## 4 · 本地私有分支

```bash
git branch -vv | grep -v '\[origin/'    # 没有远端跟踪的分支
```

私有分支远端没有副本。要保留它：

- 推到远端一个同名分支（`git push -u origin <branch>`）——但这会公开内容，需确认是否允许
- 或纳入 bundle 备份（`--all` 会包含）
- 或至少导出 patch：`git format-patch origin/main..<branch> -o ~/backups/`

**不要假设「远端有备份」。** 只有 `git branch -vv` 显示已跟踪且 ahead 为 0 的分支，才能依赖远端恢复。

## 5 · 高危操作前的判断表

| 计划操作 | 需要盘点 | 需要备份 |
|---|---|---|
| 日常 commit / push | 是（`git status`） | 否 |
| 切分支、合并 | 是 | 否（未推送提交会被带到新分支） |
| 删目录、批量改名 | 是 | 有未推送内容时需要 |
| 动 `.git`（改 remote、删 ref、gc、repack） | 是 | **必须** |
| `reset --hard` / `clean -fd` / `branch -D` | 是 | **必须** |
| `push --force` | 是 | **必须** |
| 跨库批量同步 | 是（逐库） | 每个有未推送内容的库都要 |

## 6 · 常见误操作

| 现象 | 后果 | 替代 |
|---|---|---|
| 不盘点直接 `git gc` | 未推送提交若已被误 reset 则不可恢复 | 先看 `log origin/main..HEAD` |
| 以为远端有备份就动 `.git` | 本地私有分支远端没有 | `git branch -vv` 逐条确认 |
| 有 worktree 时删主目录 | 全部 worktree 失效 | 先 `git worktree list`，逐个处理 |
| `rm -rf` 手动删 worktree 目录 | 元数据残留 | `git worktree remove` |
| 备份后不验证 | 可能备份本身不完整 | `git bundle verify` 或 clone 后 `git log` |
| 备份放在仓库目录内 | 后续操作可能连带删除 | 放 `~/backups/` 等仓库外路径 |
| 只备份提交不备份未提交改动 | 工作区改动丢失 | `git diff > patch` + 手工拷未跟踪文件 |
| 批量同步时覆盖有未推送提交的库 | 本地提交被抹掉 | 先备份，单库试运行 |

## 7 · 自检

- [ ] 已跑五条只读盘点命令，结果写进汇报。
- [ ] 未推送提交、私有分支、worktree、stash 的数量都已记录。
- [ ] 四类本地独有内容任一非空时，已做备份且已验证可用。
- [ ] 备份放在仓库之外。
- [ ] 未提交的工作区改动与未跟踪文件已单独处理。
- [ ] 有 worktree 时，动 `.git` 前已确认各 worktree 状态。
- [ ] 汇报里写明了「远端可恢复」这一依据的判断过程，不是默认假设。
