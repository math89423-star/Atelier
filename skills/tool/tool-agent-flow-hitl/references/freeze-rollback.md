# 冻结点与返工回退（freeze-rollback）

本文件给 `tool/tool-agent-flow-hitl` 提供冻结点定义、冻结与解除规则、返工回退路由。
只管「什么不再重问、不满意退到哪」，不管各阶段的领域内容。

## 1 冻结点定义

冻结 = 用户已确认、后续不再重问、且下游不得静默改动的事实。

| 冻结点 | 冻结内容 | 归谁产出 | 冻结后谁不得改 |
|---|---|---|---|
| 身份块 | 性别、年龄段、体型、物种、气质定位、canonical 身份锚 | `creation/creation-character-identity` | 一切下游技能 |
| 脸部与发型 | 脸型、五官锚、发型、瞳色 | `creation/creation-character-design` | 服装、皮肤、构图、提示词技能 |
| 风格 | 画风卡、配色基调、材质倾向、细节密度 | `creation/creation-image-style` / `creation-image-art` | 提示词、构图、后期技能 |
| 服装与皮肤 | 款式、配色、配饰、衣物状态 | `creation/creation-character-costume` / `character-skin` | 构图、提示词技能 |
| 场景设定 | 地点、道具、空间布局、Scene Bible | `creation/creation-image-environment` | 角色、构图技能 |
| 剧本 | 定稿场景、对白、连续性钩子 | `creation/creation-story-short-drama` 的 write 阶段 | assets、storyboard、review |
| 视觉设定 | 角色/场景/道具的视觉定稿 | assets 阶段 | storyboard、review |
| 关键帧 | 冻结关键帧的可见内容 | storyboard 阶段 | 视频提示词、下游生产 |
| 项目方向 | 主视觉、画册方向、campaign 基调 | `creation/creation-image-art` | 单图提示词技能 |
| 文档结构 | 章节划分、交付骨架 | `tool/tool-research-delivery` / `tool-writing-academic` | 排版阶段 |

冻结不覆盖「次要视觉细节」：那些属可自主档，不进冻结。

## 2 冻结规则

| IF | THEN |
|---|---|
| 用户确认了某个冻结点的取值 | 记为冻结，写进决策账本，后续不再重问 |
| 下游技能发现冻结内容与自己的产出冲突 | 报告冲突并停；不在下游改上游事实 |
| 下游技能为让产出更协调而微调冻结内容 | 禁止；微调也是改动 |
| 需要改动冻结内容 | 走解除流程，说明改动项、原因、作废范围 |
| 解除获确认 | 更新账本，标明冻结已解除及新取值；通知受影响下游 |
| 解除未获确认 | 维持现状继续；不反复追问同一解除 |

## 3 解除冻结流程

```text
【需解除冻结】
冻结项：<项>（当前 <取值> → 拟改 <取值>）
原因：<为什么现在要改>
作废范围：<哪些下游产物不再有效>
可保留：<哪些不受影响>
确认后才执行；不确认则维持现状。
```

解除后的处理：

1. 更新决策账本：冻结项由「已确认 <旧值>」改为「已解除 → 已确认 <新值>」。
2. 列出作废的下游产物，不自动删除，由用户决定重做还是保留。
3. 退回 owner 技能重新产出，不在下游修补。

## 4 返工回退路由

用户表示不满意时，先定位 owner，再决定退到哪一步；不在下游反复重试。

| 不满意的表现 | 定位 owner | 退回位置 | 下游作废范围 |
|---|---|---|---|
| 脸不对、发型不对、气质不对 | `creation/creation-character-design` | 脸部与发型定稿 | 该角色全部图、提示词、关键帧 |
| 性别/年龄/体型/物种不对 | `creation/creation-character-identity` | 身份块 | 该角色全部下游产物 |
| 画风不对、色调不对、质感不对 | `creation/creation-image-style` | 风格卡 | 该风格下全部图与提示词 |
| 衣服不对、配饰不对 | `creation/creation-character-costume` / `character-skin` | 服装/皮肤定稿 | 该角色全部图 |
| 场景不对、道具缺失 | `creation/creation-image-environment` | 场景设定 | 该场景全部图 |
| 构图不对、机位不对、裁切不对 | `creation/creation-image-composition` | 机位与景别 | 该图全部版本 |
| 画面结构错（手、脚、双人接触） | `creation/creation-image-prompt/references/anatomy-integrity.md` | 结构修正 | 该图全部版本 |
| 跨图不一致、身份漂移 | `creation/creation-image-consistency` | 一致性方案 | 该套图全部版本 |
| 提示词没实现已确认的画面 | 对应 `creation/creation-model-<名>` | 模型语法层 | 该图全部版本 |
| 剧本节奏不对、对白不对 | write 阶段 | 剧本定稿 | assets、storyboard 全部 |
| 视觉设定与剧本不符 | assets 阶段 | 视觉设定 | storyboard、关键帧 |
| 分镜不可拍、镜头职责重叠 | storyboard 阶段 | 分镜 | 关键帧、下游视频 |
| 文档结构不对、论证不对 | `tool/tool-research-delivery` / `tool-writing-academic` | 结构与论证 | 排版稿 |
| 代码实现与方案不符 | `coding/coding-core` | 实现 | 后续审查结论 |
| 方案本身选错 | `coding/coding-craft` | 方案取舍 | 全部实现 |
| 部署结果不对、服务异常 | `coding/coding-ops` | 部署与配置 | 后续验证结论 |

## 5 回退规则

| IF | THEN |
|---|---|
| 用户表示不满意 | 先定位 owner，不直接重抽卡 |
| 定位到上游 owner | 退回上游重新产出，说明下游作废范围 |
| 定位到多个 owner | 按依赖顺序从最上游退；一次只退一层，说明剩余层 |
| 定位不确定 | 停下问用户「是身份、画风、构图还是提示词的问题」 |
| 上游已冻结且问题在下游 | 不解除上游；只在下游修 |
| 问题确实在上游 | 走解除冻结流程，不偷偷改 |
| 同一层已返工两次仍不满意 | 停下重新提案方向，不第三次重试同一路径 |

## 6 返工输出

```text
【问题定位】<owner 技能> —— <具体哪一项>
【作废范围】<哪些下游产物不再有效>
【退回重做】<从哪个阶段重新产出>
【仍冻结】<不受影响的上游事实>
【不再重试】<已试过且无效的做法，避免下一轮重复>
```

「不再重试」是返工段必填项：同一路径重试两次即停止，改为换方向提案。

## 7 常见错误

| 错误 | 正确做法 |
|---|---|
| 用户说脸不对就重抽 10 张 | 定位 design owner，退回脸部定稿 |
| 下游为对齐构图而改角色身份 | 报告冲突并停 |
| 冻结后仍反复问同一个已确认项 | 读决策账本，不再重问 |
| 解除冻结后不说明作废范围 | 解除必须列作废范围 |
| 返工三次仍在同一层试 | 两次后停下换方向提案 |
| 把「风格不对」当提示词问题 | 风格归 style owner，不是模型语法问题 |
| 批量返工时只重做其中一张 | 定位 owner 后判断是否整套作废 |
