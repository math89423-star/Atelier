# recovery · 仓库损坏诊断与恢复

本文件管：仓库报错或打不开时的只读诊断、现场保留、备份验证与恢复顺序。**动 `.git` 之前的盘点与备份**见 `worktree-branches.md`；**批量操作防炸**见 `batch-cross-repo.md`。

**核心一句：仓库坏了先别修，先看清楚；看清楚之前不要写、不要删、不要遍历全库。**

## 0 · 典型症状

| 报错 | 含义 |
|---|---|
| `fatal: could not parse HEAD` | `.git/HEAD` 指向的 commit 对象读不出来——对象缺失或损坏 |
| `error: object file .git/objects/xx/yyyy... is empty` | 对象文件存在但长度为 0，内容没落盘 |
| `fatal: bad object HEAD` | HEAD 指向的对象无法解析 |
| `fatal: loose object ... is corrupt` | 对象内容校验失败 |

**工作区通常是好的。** 坏掉的往往只是最后那一次提交新生成的对象，早先的历史与工作树文件都还在。

## 1 · 成因链（为什么会这样）

典型链条：

1. 大批量删除（`rm`）与拷贝（`rsync`）产生海量小文件 I/O
2. 紧接着 git 提交要**高并发**创建散列对象文件
3. 虚拟磁盘队列被打爆（WSL2 尤其明显；仓库在 `/mnt/c` 等 drvfs 路径时更糟）
4. 文件系统把新文件名（inode）建出来了，但内容没能 fsync 落盘 → **0 字节对象**
5. 新生成的 HEAD 指针恰好指向这个 0 字节 commit → 一读就报 `could not parse HEAD`

**关键判断**：这是 I/O 层故障，不是 git 用法错误。**在 I/O 恢复正常之前继续做 git 写操作或全库遍历，会扩大损坏并拖死宿主机。**

## 2 · 第一步：只读诊断（不写不删）

```bash
# 系统层：先确认 I/O 是否正常
uptime
dmesg | tail -50                  # 找 I/O 错误、进程启动超时
df -h / ; df -i /

# 仓库层：只读
git status                        # 工作区状态
git log --oneline -5              # 能读到哪一步
cat .git/HEAD                     # HEAD 指向哪个 ref
ls -l .git/refs/heads/            # 分支 ref 文件
find .git/objects -type f -size 0 | head -20    # 找出 0 字节对象
```

**只读命令不会让情况变坏。** 但下面第 3 节那些命令会。

## 3 · 禁忌：I/O 异常时绝对不要做

| 命令 | 为什么禁 |
|---|---|
| `git fsck --full` | 强行遍历整个仓库所有历史对象并做解压校验。在 I/O 已假死的机器上会把读写拉满，**把宿主机拖死** |
| 并发 `git clone` | 多个 clone 同时全量读盘，同样拉满 I/O |
| 反复重试 `git gc` / `git repack` | 全库重写，压力最大的操作之一 |
| `git checkout` / `reset` 试错 | 会写对象，可能把损坏扩大到更多 ref |

**正确做法**：先解决 I/O（等队列落定、迁到原生文件系统、确认磁盘健康），再考虑修复仓库。

## 4 · 保留现场：用 mv 不用 rm

需要把受损仓库挪开时：

```bash
mv <repo> <repo>.damaged-$(date +%Y%m%d-%H%M)
```

**绝不用 `rm -rf` 删受损仓库。** 里面可能有未推送的提交、reflog、stash——删了就没了。改名只是挪开，随时能回去看。

## 5 · 备份验证：bundle 是命根子

如果此前做过 `git bundle create`，恢复前先只读验证：

```bash
git bundle verify ~/backups/<name>.bundle
```

- 返回 `The bundle records a complete history` → 备份完整可用，**本地未推送的提交已安全**
- 报缺对象或不完整 → 这份备份不可依赖，需要另找来源

**只读、极快、不碰原仓库。** 这是所有恢复动作里性价比最高的一步，先做它。

## 6 · 恢复顺序

前提：已确认备份可用，或已确认远端有完整历史。

1. **验证备份**：`git bundle verify`，确认 complete history。
2. **保留现场**：`mv` 受损仓库改名，不删。
3. **确认 I/O 健康**：`dmesg`、`df`、负载正常；必要时把目标路径放到 WSL 原生文件系统。
4. **从健康来源重建**：优先 `git clone <远端>` 到新目录；只有 bundle 时 `git clone <bundle>`。
5. **抢救本地独有内容**：未推送提交从 bundle 恢复；未提交的工作区改动从 `.damaged` 目录里**手工拷回**（不要整目录覆盖）。
6. **每步停下汇报**，确认后再继续。

**不要一口气跑完 1–5。** 每步之间停下来看结果，比事后发现第 4 步选错了源要好得多。

## 7 · 各部分怎么救

| 要救什么 | 从哪救 | 注意 |
|---|---|---|
| 已推送的历史 | 远端 clone | 最简单，优先 |
| 未推送的本地提交 | bundle，或 `.damaged` 里的 `git log` + `git show` 导出 patch | bundle 验证通过才可信 |
| 未提交的工作区改动 | `.damaged` 目录里直接拷文件 | 逐文件确认，别整目录覆盖 |
| stash | `.damaged/.git/refs/stash` | 可能已随仓库损坏 |
| reflog | `.damaged/.git/logs/` | 抢救未推送提交的线索 |

工作区文件通常完好——**业务代码、配置、未跟踪数据一个字节都没丢**，坏的只是对象索引。

## 8 · 恢复自检

- [ ] 已跑只读诊断（`git status` / `git log` / `cat .git/HEAD` / 0 字节对象扫描 / `dmesg`）。
- [ ] I/O 异常期间**没有**跑 `git fsck --full`、并发 clone、`gc`/`repack`。
- [ ] 受损仓库用 `mv` 改名保留，未使用 `rm`。
- [ ] 有 bundle 时已 `git bundle verify` 并确认 complete history。
- [ ] 恢复前已确认 I/O 健康、目标路径在原生文件系统。
- [ ] 重建来源明确（远端 / bundle），未推送内容与工作区改动已逐项确认去向。
- [ ] 每步之间停下汇报，没有一口气跑完。

## 9 · 反模式

| 现象 | 判什么 | 替代 |
|---|---|---|
| 看到 `could not parse HEAD` 就直接 `rm -rf .git` | 破坏现场 | `mv` 改名，先诊断 |
| I/O 已卡死还跑 `git fsck --full` | 二次踩踏，拖死宿主机 | 先等 I/O 恢复 |
| 并发 clone 试图「抢救」 | 拉满 I/O | 单个 clone，先验证源 |
| 不验证 bundle 就直接用 | 可能用坏备份覆盖好状态 | `git bundle verify` |
| 一口气跑完全部恢复步骤 | 中途出错难定位 | 每步停下确认 |
| 整目录从受损仓库拷回工作区 | 可能覆盖新状态 | 逐文件确认 |
| 在 `/mnt/c` 上重建并继续高频操作 | 同类故障会复发 | 迁到 WSL 原生路径 |
| 恢复完不说未验证项 | 隐患未暴露 | 明确写出未覆盖环节 |
