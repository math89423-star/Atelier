---
name: creation-image-consistency
description: 同一角色跨图一致性 canonical，覆盖角色三视图、表情表、换装变体、多角度/多光位、漫画页与透明立绘的角色锁定。当用户要同一角色多张图、角色卡、三视图、表情包、换装套图，或抱怨“每张脸都不一样”时使用。
---

# Character Consistency（跨图一致性）

> 职责边界：本文件管**同一角色的跨图身份锁定、参考包、生成顺序与验收**。主体类型/年龄/体型归 `creation/creation-character-identity`；脸/发/性格归 `creation-character-design`；角色专属皮肤概念归 `creation/creation-character-skin`；服装变体归 `creation-character-costume`；单图 prompt 归 `creation-image-prompt`；后期修补归 `creation/creation-image-editing`。
> 剧集级资产/分集连续性仍以 `creation/creation-story-short-drama/stages/assets` 为准；本文件服务单图、立绘、套图、封面、漫画页等非剧集场景。
> 默认画风：Atelier 主打二次元；套图 style card 默认 `anime-cel`，只有用户明确换风格或单品类例外才切换。

## 激活条件

| IF | THEN |
|---|---|
| 用户要同一角色多张图 / 套图 / 三视图 / 表情表 | 读本文件 |
| 用户要换装但脸不变 / 多角度 / 多光位 | 读本文件，先建 master |
| 用户说“同一张脸”“角色一致性”“别每张都换人” | 读本文件 |
| 用户要做漫画页/跨页角色一致 | 本文件 + `creation-image-manga` |
| 用户要做透明立绘套图 | 本文件 + `creation-image-standee` |
| 用户只做单张图 | 不用本文件，走 `creation-image-prompt` |
| 用户只改一张图的脸 | 先读本文件，再走 `creation-image-editing` |

## 硬规则（IF → THEN）

| IF | THEN |
|---|---|
| 开套图 | 先出 1 张 neutral master：正面、平光、纯背景、完整头部与身体 |
| 未指定画风 | style card 默认 `anime-cel`；不因换角度/换场景把套图改写实 |
| 写 identity | 只引用 `creation-character-identity` 的 identity block；不在本文件另造年龄/性别/体型 |
| 定锚点 | 3-5 个：脸型/眼型眼色/发轮廓/体型比例/标志配饰；超过 5 个会互相打架 |
| 建参考包 | 至少四件：正面 master / 侧面 / 背面 / 表情；换装另加 outfit sheet |
| 参考图角色 | 一张图只承担一个角色；多角色多图，不混成一张 |
| 生成顺序 | master → 角度 → 表情 → 换装 → 场景；不先做场景再回头补脸 |
| 一次变量 | 一次只改角度/光/表情/服装之一；不改两个以上 |
| 跨图复用 | 同一 identity block + 同一 style card + 同一引擎/模型；换引擎要重验脸 |
| 脸漂移 | 先局部重绘脸/眼/发际线；大面积漂移回 master 重出 |
| 身体漂移 | 体型/比例错回 `creation-character-identity`；手/脚/肢体错回 `anatomy-integrity` |
| 服装漂移 | 回 `creation-character-costume` 锁 outfit 状态；同一件衣物只允许一个状态 |
| 多页漫画 | 每页写 `same character as Panel 1`，整页共享参考图；跨页挂上一页整页图 |
| 引擎参考 | NovelAI Precise Reference / Tsubaki reference slot / 本地 SDXL IP-Adapter；写法回 `production-models` 对应家族，本文件不重定 |
| 验收 | 100% 放大逐项对比；不以“感觉像”通过 |

## 执行流程

1. 取 identity block 与 style card。
2. 出 neutral master；用户确认脸/发/体型/主色。
3. 建参考包：正/侧/背/表情；需要换装加 outfit sheet。
4. 排生成矩阵：角度 → 光位 → 表情 → 换装 → 场景。
5. 每轮只改一个变量，保留 seed/参考图/引擎记录。
6. 逐张过一致性清单；漂移先局部修，修不好回 master。
7. 交付 `consistency_pack`。

## 一致性清单

| 项 | 通过条件 |
|---|---|
| 脸型 | 下颌/颧骨/脸长与 master 同 |
| 眼睛 | 眼型、眼色、瞳孔/高光位置同 |
| 发型 | 轮廓、刘海分缝、发长、发饰位置同 |
| 体型 | 肩宽/胯宽/四肢长度/身高比例同 |
| 标志 | 脸标/配饰/纹样位置同 |
| 服装 | 同一件衣物只有一个状态；左右不对称点名 |
| 风格 | 线宽/阴影级数/材质与 style card 同 |
| 光影 | 光位变了但材质反应逻辑不变 |

## 输出格式

```text
【Consistency Pack】
identity_block: <引用 creation-character-identity>
style_card: <默认 anime-cel；明确换风格时才引用 creation-image-style>
master: <正面 neutral 图>
refs: <正面/侧面/背面/表情/outfit>
matrix: <角度 × 光位 × 表情 × 换装 × 场景>
engine: <模型 + 参考通道 + seed>
pass: <通过项>
fail: <漂移项 + 修法>
```

## 自检

- [ ] master 已确认后才扩图
- [ ] 未指定画风时 style card 仍是 `anime-cel`
- [ ] 锚点 3-5 个
- [ ] 参考包四件齐全
- [ ] 每轮只改一个变量
- [ ] 脸/眼/发/体型/标志五项逐张对比
- [ ] 换装没有衣物状态冲突
- [ ] 跨页/套图共用同一参考包
- [ ] 漂移先局部修，没有直接整图重抽

## 反模式

- IF 没 master 就直接出十张 THEN 判不合格：先定 master。
- IF 用户没指定画风，套图却从 anime-cel 变成厚涂/写实 THEN 判不合格：锁回默认。
- IF 每张图重写 identity block THEN 判不合格：引用同一份。
- IF 一次改角度+光+服装 THEN 判不合格：无法归因。
- IF 多角色共用一张参考图 THEN 判不合格：一人一张。
- IF 脸漂移却整图重抽 THEN 判不合格：先局部修脸。
- IF 换装后旧衣残留 THEN 判不合格：回 `creation-image-editing` 的换装/局部重绘流程。
- IF 用“感觉像”代替逐项对比 THEN 判不合格：按清单过。

## 示例

```text
[User Input]
给这个银发红瞳角色出三视图，再换一套黑西装；脸不能变。

[Output]
【Consistency Pack】
identity_block: 引用 creation-character-identity（成年女性 / 银发 / 红瞳 / 窄肩长腿）
style_card: anime-cel；线宽与两级阴影锁定
master: 正面、平光、纯灰底、完整头部与身体
refs: 正面 master / 侧面 / 背面 / 平静表情 / 黑西装 outfit sheet
matrix: 正面 → 3/4 → 侧面 → 背面；每组只改角度，再单独做换装
engine: Tsubaki.3 reference slot + 固定 seed；换引擎重验脸
pass: 脸型 / 眼型瞳色 / 发际线 / 体型比例 / 左耳银坠
fail: 侧面下颌偏长 → 局部重绘下颌；不整图重抽
```

## 依据

- 技能文件结构遵循 `skills/README.md` 的《SKILL.md 文档规范》。
