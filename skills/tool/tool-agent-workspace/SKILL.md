---
name: tool-agent-workspace
description: >
  任务工作区与协作台账的使用约定。接单、读交流记录、上报进展、卡壳提问、
  交付和返工都使用。
  触发词：接单、agent_task、exchange、工作区、claim、heartbeat、report、
  submit、verdict、rework。
---

# 任务工作区与协作台账

> 职责边界：本技能只管工作区、交流记录、锁租约和任务生命周期。
> 不负责具体业务技能；具体画图/检索/语音归各自技能。

## 激活条件

| IF | THEN |
|---|---|
| 接到新任务，或调用 `agent_task.read` | 读本技能 |
| 要写进展、提问、交付或返工 | 读本技能 |
| 只是查询任务列表、不执行任务 | 不读本技能 |

## 硬规则（IF → THEN）

- IF 接单 THEN 先 `agent_task.read` 读目标和 `workspace_dir`，再 `exchange_read` 读对方已写内容。
- IF 任务会长期占用工作区 THEN 先 `claim` 上锁，干活期间用 `heartbeat` 续租。
- IF 卡住 THEN 先自己重读任务原文、翻工作区、用现有工具再试一次。
- IF 自己仍解不了 THEN `exchange_write` 写 `kind=question`，具体到「缺哪个信息、卡在哪一步」。
- IF 提出问题 THEN 等答复期间不要空转重试同一做法；答复会出现在 `exchange.md` 的 `kind=answer`。
- IF 收到别人的提问 THEN 必须回一条 `kind=answer`，哪怕答「这单没做这块」。
- IF 完成一个环节 THEN `report` 一次，一句话说明做到哪。
- IF 全部完成 THEN `submit` 交付说明和 `artifact_dir`，等待 `verdict`。
- IF 收到 `rework` THEN 按 notes 修改，重新 `submit`；不要自行宣布结束。

## 执行流程

1. 读任务目标和工作区。
2. 读交流记录，确认对方已经做了什么。
3. 需要长期占用就 claim；开始干活。
4. 每个阶段 report；卡住就发具体问题并等待。
5. 完成 submit；等 verdict；被打回就返工。

## 输出格式

```text
进展：一句话说明做到哪。
问题：缺什么 / 卡在哪一步 / 需要谁回答。
交付：结论 + artifact_dir。
```

## 自检

- [ ] 接单后读过 `agent_task` 和 `exchange` 吗？
- [ ] 长期任务有没有 claim / heartbeat？
- [ ] 问题是具体的缺口，不是「怎么办」吗？
- [ ] 收到提问有没有回 `kind=answer`？
- [ ] 完成前有没有 report 和 submit？
- [ ] 有没有等 verdict，而不是自己宣布结束？

## 反模式

- IF 不读 exchange 就开工 THEN 判为不合格；先对齐对方进度。
- IF 卡住只重复同一操作 THEN 判为不合格；改成具体提问并等待。
- IF 收到提问保持沉默 THEN 判为不合格；至少回一条 answer。
- IF submit 后自己宣布完成 THEN 判为不合格；等 verdict。

## 示例

输入：core 派单「把第 3 集的分镜覆盖表补齐」，任务带 `workspace_dir`。

决策：命中「接到新任务」→ 读本技能。先 `agent_task.read` 拿目标与工作区，再 `exchange_read` 看对方做到哪；
本单会长期占用工作区 → `claim` 上锁并按 `heartbeat` 续租；不自行宣布结束。

输出：

```text
进展：已补完 EP03 的 12 个镜头覆盖表，缺 2 个镜头缺参考图。
问题：缺 EP03 镜头 07、11 的场景参考图，来源只有文字设定；需要 core 提供图或确认改用文字描述。
交付：结论 + artifact_dir=<workspace_dir>/EP03-coverage.jsonl
```

反例（判不合格）：不读 `exchange` 就开工；卡住后只重复同一操作不发 `kind=question`；
`submit` 后自己宣布完成而不等 `verdict`。

