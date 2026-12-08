---
name: creation-model-novelai-v5
description: NovelAI V5 提示词写法、参数与参考图通道。当用户点名 NovelAI、NovelAI V5、NAI v5、V5，或要写/改 V5 提示词、选 Full/Curated 分支、配质量词与 Undesired Content、写 Character Prompts 多角色、调权重与 Guidance/Seed/Steps、用 Precise Reference 锁角色/画风/服装、判断 IP 角色该用 tag 还是参考图时使用。画面语义与 8-block 结构归 creation-image-prompt；通道与账单归 creation-nai-tsubaki。
---

# creation-model-novelai-v5 · NovelAI V5 写法与参数

> 职责边界：只负责 NovelAI V5 的提示词写法、参数取值、参考图通道与 IP 角色取舍。画面语义、8-block 顺序、双轨输出、Vague ban 归 `skills/creation/creation-image-prompt/SKILL.md`；人体完整性归 `skills/creation/creation-image-prompt/references/anatomy-integrity.md`；画质目标映射归 `skills/creation/creation-image-prompt/references/models/quality-profiles.md`；IP 换装防污染归 `skills/creation/creation-image-prompt/references/models/ip-anti-bleed.md`；角色身份与 `canonical_tag` 归 `skills/creation/creation-character-identity/SKILL.md`；**通道、费用、额度与发图**归 `skills/creation/creation-nai-tsubaki/SKILL.md`。

**这个引擎是混合型输入：命名项用 tag，关系项必须用句子。** 这是它与 Tsubaki（纯自然语言）和 SDXL（纯 tag）最大的差别。

## 激活条件

| IF（触发信号） | THEN（路由） |
|---|---|
| 用户点名 NovelAI / NovelAI V5 / NAI / V5 | 用本技能的写法与参数表 |
| 要写或改 V5 提示词、审 V5 prompt | 按「硬规则」写；细则读 `references/novelai-v5-handbook.md` |
| 要锁角色、锁画风、只换衣服 | 读 `references/novelai-v5-reference.md` §1 四种 PR 类型与 §1.2 边界 |
| 判断 IP 角色该用 tag 还是参考图 | 读 `references/novelai-v5-reference.md` §1.1 |
| 要写多角色、精确权重、图上文字、透明背景 | 读手册 §4、§5 |
| 要配质量词或 Undesired Content | 读手册 §1、§2 |
| 要核对费用、Anlas 消耗、额度、发图到会话 | 不用本技能，走 `skills/creation/creation-nai-tsubaki/SKILL.md` |
| 用户点名 Tsubaki.3 / Seedream / MiniMax H3 Image / 本地 SDXL | 不用本技能，走对应模型技能 |
| 用户没点名引擎，只给画面需求 | 先走 `skills/creation/creation-image-brief/SKILL.md` 定 brief，再由 `creation-image-prompt` 选引擎 |

## 硬规则（IF → THEN）

### 分支

- IF 写 V5 提示词 THEN 先分 **Full / Curated** 分支（手册 §0.1），参数表按分支取（§0.2）。
- IF 要用参考图（Precise Reference）THEN **不能用 Full Medium**：网页会切 High Effort，SDK 会报错；要参考图就用 High。

### 写法

- IF 写命名项（角色名、服装、发型、瞳色）THEN 用 tag。
- IF 写关系项（主体在画面哪侧、留白在哪、手往哪举、道具在谁手上、谁挡住谁）THEN **必须用句子**——这类关系 tag 表达不了。细则读手册 §4.5。
- IF 写多角色 THEN 用 Character Prompts（手册 §4），不把多个角色塞进一条主提示词。
- IF 要强调或压低某项 THEN 用权重语法（手册 §5.1）；不靠堆叠同义词。
- IF 要控制生成随机性 THEN 调 Guidance / Seed / Steps（手册 §5.2）；不要照搬 SDXL 的 CFG 7 / 28 steps。

### 质量词与负向

- IF 配质量词 THEN 用 V5 的 `Add Quality Tags` 档位（Off / Light / Standard）加 `high complexity`，不手抄 SDXL 的 `masterpiece, best quality` 当质量开关。画质目标到档位的映射读 `skills/creation/creation-image-prompt/references/models/quality-profiles.md`。
- IF 写负向内容 THEN 用 V5 的 **Undesired Content（UC）**（手册 §2），不写 SDXL 式的自由 negative 串。
- IF 要图上文字或透明背景 THEN 按手册 §5.4、§5.5 的专门写法，不靠自然语言碰运气。

### 参考图（Precise Reference）

- IF 要锁角色 THEN 用 **Character Reference**（Strength 0–5；`Prefer same outfit` 默认**关**）。
- IF 要锁画风 THEN 用 **Style Reference**（Strength 0–5，通常推高）。
- IF 要同时锁角色与画风 THEN 用 **Character & Style**（`Prefer same outfit` 默认**开**）。
- IF 只要换衣服或复制穿搭 THEN 用 **Outfit Reference**（仅 V5 有；只锁衣服，不锁脸、体型、发型）。
- IF 换装 THEN 起点是**关掉** `Prefer same outfit`——Character Reference 默认关、Character & Style 默认开，这是官方默认不是推荐值。
- IF 同时用 Character Reference + Outfit Reference THEN 角色参考关 `Prefer`，让 Outfit 提供新衣服；不要让两个参考各带一套衣服。
- IF 角色还原不够像 THEN 先加 Strength（常用 3–4），**不要先堆 tag**。
- IF 写 V5 流程 THEN 不写 `Fidelity`（那是 V4.5 的）、不写 Vibe Transfer（V5 没有入口）、不写 PR Inpainting（官方只支持 V4.5）。
- IF 挂多张同类参考 THEN 注意会互相拉扯：多张 Character Reference 会**混合成一个角色，不能分角**；多角色 IP 不要用多张 Character Reference 硬拼。

### IP 角色取舍

- IF `creation-character-identity` 有 `canonical_tag`、`known`、`recognizable` THEN 首选 tag + 外观描述：不加 PR 费用，适合远景、群像、风格图。
- IF `likeness_fidelity=high` THEN tag + Character Reference（Strength 3–4）：tag 保语义，参考保脸。
- IF `likeness_fidelity=exact` THEN Character Reference 为主、tag 补充：只靠 tag 不能承诺「这张脸」。
- IF 是新角色 / 冷门 IP / 模型不认识 THEN 用 Character Reference：tag 可能不存在或覆盖不足。
- IF 参考图脏、多视图、画风很重 THEN 先修参考图，或降 Strength、只用 tag：参考会带进脏细节、构图和姿势。
- IF 没有确认的 tag THEN 不写，**不拼「看起来像」的 tag**；`canonical_tag` 只从 `creation-character-identity` 取。
- IF 需要 `high` / `exact` THEN 必须挂参考；`recognizable` 可只靠 tag，但要接受远景或小图的脸漂移。

### 成本

- IF 挂参考图 THEN 每张参考图、每张输出图各加 **5 Anlas**；Opus 免费档也会被这笔费用打破，批量更贵。费用核对归 `creation-nai-tsubaki`。

### 交稿

- IF 交稿 THEN 按手册 §7 的输出契约给；参数与 PR 设置逐项写清，未在面板确认的标待核对。
- IF 用户只要 prompt THEN 直接给正文。

## 执行流程

1. **取 brief**：从 `creation-image-brief` 取画面、`must_keep`、`must_avoid`、`quality_target`、`likeness_fidelity`；角色身份从 `creation-character-identity` 取 `canonical_tag` 与 `known` 状态。
2. **选分支**：Full / Curated；要参考图则排除 Full Medium。
3. **定参考图策略**：按 IP 角色取舍表决定 tag、Character / Style / Character & Style / Outfit Reference；换装先关 `Prefer same outfit`。
4. **配质量与负向**：按 `quality_target` 映射到 Quality Tags 档位；UC 按手册 §2 写。
5. **写提示词**：命名项用 tag，关系项用句子；多角色用 Character Prompts；权重按需加。
6. **定参数**：Guidance / Seed / Steps / 图像比例 / 图上文字 / 透明背景按手册 §5。
7. **自检**：重点核关系项是否误写成 tag、换装是否关了 `Prefer`、有没有写 V5 不存在的字段。
8. **交稿**：按输出契约给，标明待核对项。

## 输出格式

```text
【分支】<Full / Curated；若用 PR 则注明不能是 Full Medium>
【主提示词】<tag 部分 + 关系句部分>
【Character Prompts】<多角色时的逐角色块；无则写无>
【质量与负向】<Quality Tags 档位 / complexity / UC 内容>
【参考图】<PR 类型 / Strength / Prefer same outfit 开关 / 每张图的作用；无则写无>
【参数】<Guidance / Seed / Steps / 比例 / 图上文字 / 透明背景>
【待核对】<未在面板确认的项；无则写无>
```

## 自检

- [ ] 分支已选定；用 PR 时不是 Full Medium。
- [ ] 命名项用 tag、关系项用句子——空间关系没有误写成 tag。
- [ ] 多角色用了 Character Prompts，没有塞进一条主提示词。
- [ ] 质量词用 V5 的 Quality Tags 档位 + complexity，没有照抄 SDXL 质量串。
- [ ] 负向用 UC，没有写 SDXL 式自由 negative。
- [ ] PR 类型选对；换装时 `Prefer same outfit` 已关。
- [ ] 同时用 Character + Outfit Reference 时，角色参考已关 `Prefer`。
- [ ] 没有写 `Fidelity`、Vibe Transfer、PR Inpainting——这三个 V5 不支持。
- [ ] IP 角色的 tag 来自 `creation-character-identity` 的确认值，没有自拼。
- [ ] 挂参考图时已提示每张 +5 Anlas 的成本。
- [ ] 六个交付字段齐全；待核对项已标注。

## 反模式

- IF 把空间关系写成 tag（如 `hand_on_left, character_right_side`） THEN 判不合格：关系项必须用句子。
- IF 多角色全塞进一条主提示词 THEN 判不合格：用 Character Prompts。
- IF 照抄 SDXL 的 `masterpiece, best quality` 当质量开关 THEN 判不合格：用 V5 的 Quality Tags 档位。
- IF 写 SDXL 式自由 negative 串 THEN 判不合格：用 UC。
- IF 换装时开着 `Prefer same outfit` THEN 判不合格：参考人物的衣服会被带过来。
- IF 想锁脸却挂 Outfit Reference THEN 判不合格：Outfit 只锁衣服，不锁脸、体型、发型。
- IF 角色不像就堆 tag THEN 判不合格：先加 Strength。
- IF 用多张 Character Reference 拼多角色 THEN 判不合格：会混合成一个角色，不能分角。
- IF 在 V5 流程里写 `Fidelity` 或 Vibe Transfer THEN 判不合格：V5 没有。
- IF 用 Full Medium 还挂参考图 THEN 判报错：网页切 High Effort，SDK 报错。
- IF 自拼「看起来像」的 IP tag THEN 判不合格：只用 `creation-character-identity` 的确认值。
- IF 挂参考图不提成本 THEN 判遗漏：每张 +5 Anlas。

## 示例

```text
[输入]
画一个已确认的 IP 角色立绘，要「这张脸」级别的还原，新服装。

[决策]
点名 V5 + likeness_fidelity=exact → 读本技能。exact 必须挂参考；换装 → Character Reference
并关掉 Prefer same outfit；角色 tag 从 creation-character-identity 取确认值；
关系项用句子；质量走 Quality Tags 档位。

[输出]
【分支】Full（用 PR，不能是 Full Medium）
【主提示词】<canonical_tag>, <发型 tag>, <瞳色 tag>, <新服装 tag>,
        standing, upper body. 角色位于画面中央偏右，左侧留白给背景；
        右手抬至肩侧托住发梢，左手自然下垂；身体微侧，脸朝向镜头。
【Character Prompts】无（单角色）
【质量与负向】Quality Tags: Standard；complexity: high complexity；
        UC: 按手册 §2 的默认档，换装残留按需追加
【参考图】Character Reference，Strength 4，Prefer same outfit: 关
        图1 = 角色全身站姿、中性表情、简单背景的干净参考图
【参数】Guidance / Steps 按 Full 分支默认；比例 2:3；无图上文字；非透明背景
【待核对】Strength 4 的实际还原度需面板实测；每张参考图与输出图各 +5 Anlas
```

反例（判不合格）：把「右手抬至肩侧」写成 `right_hand_raised`；
换装时开着 `Prefer same outfit`；想锁脸却挂 Outfit Reference；
用 `masterpiece, best quality, 1girl` 当质量开关；写 `Fidelity: 0.8`；
自拼未确认的 IP tag。

### 权重、UC 与风格串（实测）

- IF 出 T0 成品 THEN `ucPreset=1`（Light）；Heavy 会压掉 `painterly` / `bloom` / `light rays` 这类特效，画面被洗平。只有画面确实脏了才降到 0。
- IF 写风格 THEN 风格串放最前，紧跟 `year 2025` 当年代锚；自动附加的质量桶往后靠，手写质量词不超过一条。
- IF 写画师串 THEN 3–4 人，权重 1.1–1.4（`1.3::artist: A::, artist: B, 0.7::artist: C::`），全小写，`::` 必须闭合；同时写负权重 `-5::artist collaboration::` 防多人分裂。
- IF 想更精细 THEN 靠负权重与阴影词，不靠形容词：`-2.5::flat color::`、`depthness`。加十个「精细」不如挖掉一个「平涂」。
- IF 写关系、朝向、视线、动作次序 THEN 用从句写完整句子；单词 tag 只负责名词与风格。这个模型是 DiT，会读句式；反过来把整串都写成 tag，结构就丢。
- IF 觉得糊 THEN 先调参数再改词：Prompt Guidance 5–6、Rescale、steps 都影响锐度；锐度有一半在参数上，不在词里。

## 参考文件

| 文件 | 管什么 | 什么时候读 |
|---|---|---|
| [novelai-v5-handbook.md](references/novelai-v5-handbook.md) | 分支与参数表、质量词、UC、风格层、Character Prompts、混合写法、权重与参数、组合配方、输出契约、自检 | 写具体提示词、配参数 |
| [novelai-v5-reference.md](references/novelai-v5-reference.md) | Precise Reference 四类型、IP 角色 tag 与参考取舍、Character/Outfit/`Prefer same outfit` 边界、默认服装抑制、Effort 与 Opus 计费 | 要挂参考图、锁角色或换装、判断成本 |
| [nai-vocabulary.md](references/nai-vocabulary.md) | 质量/审美/复杂度/年代/透明词的正确写法，按族分类，不列具体角色 | 拼尾部质量词、判复杂度档、写年代锚 |

## 依据

手册内容源自 NovelAI 官方文档与项目内实测记录，来源与 TODO 见两份 reference 内的「依据」与「TODO」章节。
