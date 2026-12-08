---
name: creation-model-tsubaki3
description: Tsubaki.3（PixAI）提示词写法与面板配置。当用户点名 Tsubaki.3、Tsubaki、椿、椿 3.0，或要写/改 Tsubaki 提示词、选 Standard/Flash 分支、配 Recipe 与调色盘、处理参考图双通道、图上文字、漫画面板、手部与双人防崩坏时使用。画面语义与 8-block 结构归 creation-image-prompt；通道与账单归 creation-nai-tsubaki。
---

# creation-model-tsubaki3 · Tsubaki.3 写法与面板配置

> 职责边界：只负责 Tsubaki.3 的提示词写法、面板配置单与家族专项防崩坏。画面语义、8-block 顺序、双轨输出、Vague ban 归 `skills/creation/creation-image-prompt/SKILL.md`；人体完整性通用部分归 `skills/creation/creation-image-prompt/references/anatomy-integrity.md`；画质目标映射归 `skills/creation/creation-image-prompt/references/models/quality-profiles.md`；IP 换装防污染归 `skills/creation/creation-image-prompt/references/models/ip-anti-bleed.md`；**通道、参数、账单预检与发图**归 `skills/creation/creation-nai-tsubaki/SKILL.md`；Tsubaki **视频**归 `skills/creation/creation-video-tsubaki/SKILL.md`。

**官方一句话：Describe It, Don't Tag It（描述它，不要给它堆 tag）。**

## 激活条件

| IF（触发信号） | THEN（路由） |
|---|---|
| 用户点名 Tsubaki.3 / Tsubaki / 椿 / 椿 3.0 | 用本技能的写法与配置单 |
| 要写或改 Tsubaki 提示词、审 Tsubaki prompt | 按「硬规则」写；细则读 `references/tsubaki3-handbook.md` |
| 要选分支、配 Recipe、调色盘、挂参考图 | 读手册 §0.1 与 §4 |
| 要写图上文字或漫画面板 | 读手册 §5、§6 |
| 出手部畸形、双人穿模、构图崩坏 | 读手册 §12 家族专项防崩坏 |
| 要出 Tsubaki **视频**、5/10/15 秒镜头 | 不用本技能，走 `skills/creation/creation-video-tsubaki/SKILL.md` |
| 要核对费用、额度、400/500 排查、发图到会话 | 不用本技能，走 `skills/creation/creation-nai-tsubaki/SKILL.md` |
| 用户点名 NovelAI V5 / Seedream / MiniMax H3 Image / 本地 SDXL | 不用本技能，走对应模型技能 |
| 用户没点名引擎，只给画面需求 | 先走 `skills/creation/creation-image-brief/SKILL.md` 定 brief，再由 `creation-image-prompt` 选引擎 |

## 硬规则（IF → THEN）

### 分支

- IF 用户没有指定分支 THEN 默认**全量版**（Pro 档起测），不是 Flash。
- IF 用户明确要 Flash / 快 / 草稿 THEN 输出里标 `branch=Flash`，并提示手、脚、双人接触风险更高。
- IF 重点图用 Flash 出稿 THEN 判不合格：回全量版重出，或只当草稿。
- IF 用户说「标准版」 THEN 按全量版处理——`Standard` 是项目内简称，PixAI 官方 UI 的档位是 `Flash / Pro / Ultra`，没有叫 `Standard` 的档。
- IF 要写参数 THEN 以官方 `Mode`（Flash / Pro / Ultra）与 `Resolution`（M / L / XL，最高 2048×2048）为主；**不要默认套 SDXL 的 `CFG 7` / `28 steps`**，当前面板是否暴露 Steps / CFG 以 UI 为准。

### 写法

- IF 写提示词 THEN 用自然语言描述，不要堆 tag（官方原文 "Describe It, Don't Tag It"）。
- IF 写画面描述 THEN 按**五槽顺序**写：角色 → 动作关系 → 机位 → 光源 → 风格部件；细则读手册 §2。
- IF 写风格 THEN 拆成部件写（形状、线条、上色、材质），**不要只给风格名**。
- IF 写光 THEN 写齐四件事：光源、方向、强度、落点。
- IF 写材质与写实度 THEN 可以一格一格拨，用具体词而不是笼统的「精致」。
- IF 要排除内容 THEN 优先用正向描述；负向短清单按需 3–6 个，不堆宽泛 negative。

### 配置单

- IF 选 Recipe THEN **只从收藏夹取**（上限 10），最多 2 条备选；不跨到热门、最近使用或全站泛选。收藏夹为空或都不匹配时 `recipes` 留空并说明，不拿热门榜单凑数。
- IF 涉及 LoRA THEN **不选、不猜权重、不写触发词**：配置单只记 `lora_policy: operator_managed` 和操作者已声明的信息。LoRA 由操作者自挂。
- IF 挂上 LoRA THEN 平台会自动把触发词追加到输入框末尾，粘贴前核对去重；若自挂 LoRA 把风格拉离 Recipe，**先降 LoRA 权重，不改 Recipe**。
- IF 配色调 THEN 把 brief 的主色、辅助色、点缀色映射到 Library 预设或 Custom 色板；自定义时交付 HEX、比例与落点。保留用户明确指定的发色服色，把可变色留给背景或反光。
- IF 开 Prompt Helper THEN 保留原稿，开启后到 View Task Details **回读实际改写稿**。
- IF 写负向词 THEN 分开列面板现值与本图建议追加项；保留项优先——如要保留颗粒就剔除压颗粒的负向词。

### 参考图

- IF 挂参考图 THEN 先分清**两个通道用途不同**（手册 §4），按用途选，不要混用。
- IF 参考图里有坏手 THEN 先修参考图：坏手会被带进成稿。

### 防崩坏（家族专项）

- IF 写手部 THEN 写清「哪只手、在哪、做什么、几个指头」，不写「手很好看」。
- IF 写双人 THEN 写身体账本（谁的手在哪、谁挡住谁），**不写「拥抱」**。
- IF 构图复杂 THEN 景别、机位、视线三者分离写，不混在一句里。

### 交稿

- IF 交稿 THEN 配置单逐项标明建议、已应用或待核对；分辨率、速度、点数、等待时间按当前面板记录，**未读取的值用 `null`，不填猜的数**。
- IF 用户只要 prompt THEN 直接给正文，不强塞配置单。

## 执行流程

1. **取 brief**：从 `creation-image-brief` 取画面、参考图账本、`must_keep`、`must_avoid`；给每个关键要求找一个主要控制来源。
2. **选分支**：全量版还是 Flash；重点图默认全量版。
3. **配 Recipe 与调色盘**：Recipe 只从收藏夹；LoRA 留 `operator_managed`；配色给 HEX + 比例 + 落点。
4. **定 Helper 与负向词**：按配方说明决定 Helper；负向词分开列现值与建议项。
5. **写正文**：按五槽顺序连成可粘贴的自然语言描述；图上文字按 content + position + job 三件写。
6. **防崩坏自查**：手部、双人、构图三处按家族专项规则核。
7. **交稿**：输出配置单或正文，标明待核对项；未读取的值用 `null`。

## 输出格式

```text
【分支】<Standard（全量版）/ Flash；官方 UI 档位对应>
【正文】<可粘贴的自然语言描述，按五槽顺序>
【配置单】<model / mode / recipes / lora_policy / references / palette / prompt_helper / 负向词>
【图上文字】<content + position + job；无则写无>
【待核对】<未在面板确认的项；未读取的值标 null>
```

## 自检

- [ ] 分支选对：重点图没有用 Flash 出稿；「标准版」按全量版处理。
- [ ] 正文是自然语言描述，不是 tag 堆叠。
- [ ] 五槽顺序齐全：角色、动作关系、机位、光源、风格部件。
- [ ] 风格拆成部件写，没有只给风格名。
- [ ] 光写齐四件事；材质用具体词。
- [ ] Recipe 只从收藏夹取，没有拿热门榜单凑数。
- [ ] LoRA 字段是 `operator_managed`，没有自拟触发词或权重。
- [ ] 配色给了 HEX、比例与落点。
- [ ] 开了 Prompt Helper 就回读实际改写稿。
- [ ] 负向词分开列了现值与建议项；保留项没有被误删。
- [ ] 手部写了「哪只手、在哪、做什么、几个指头」；双人写了身体账本。
- [ ] 五个交付字段齐全；未读取的值是 `null` 不是猜的数。

## 反模式

- IF 提示词写成 tag 堆叠 THEN 判不合格：官方要求描述而非堆 tag。
- IF 重点图用 Flash 出稿 THEN 判不合格：回全量版。
- IF 只给风格名（如「赛璐璐」「厚涂」） THEN 判不合格：拆成形状、线条、上色、材质部件。
- IF 从热门或全站泛选 Recipe THEN 判不合格：只从收藏夹取。
- IF 自己给 LoRA 写触发词或权重 THEN 判越权：LoRA 由操作者自挂。
- IF 默认套 SDXL 的 `CFG 7` / `28 steps` THEN 判不合格：参数以 PixAI 面板为准。
- IF 手部只写「手很好看」 THEN 判不合格：写清哪只手、在哪、做什么、几个指头。
- IF 双人只写「拥抱」 THEN 判不合格：写身体账本。
- IF 配置单里填猜的点数或耗时 THEN 判不合格：未读取用 `null`。
- IF 开了 Prompt Helper 却不回读改写稿 THEN 判不合格：不知道模型实际用了什么。

## 示例

```text
[输入]
粉发角色在夜间旋转木马上回头看站台，要成品质量。

[决策]
点名 Tsubaki.3 + 要成品 → 读本技能。成品质量 → 全量版（Pro 起测），不用 Flash；
Recipe 从收藏夹取风格基调；LoRA 留 operator_managed；视线与光源写进正文；
按五槽顺序连成自然语言。

[输出]
【分支】Standard（全量版），对应官方 UI 的 Pro 档
【正文】粉色长发的少女侧身坐在夜间旋转木马上，上身微转，回头看向站台方向，
        视线越过肩头；双手扶住木马扶手。中景略仰，机位在木马侧前方。
        主光是顶棚灯泡的暖黄光，从上方打在肩头与发梢；环境是深蓝夜色，
        木马背面有青绿反光。彩色铅笔颗粒质感，线条干净，上色平涂带细颗粒。
【配置单】model: Tsubaki.3 / mode: Pro
        recipes: [{name: <收藏夹中取的风格向 Recipe>, source: favorites, status: candidate}]
        lora_policy: operator_managed / loras: []
        palette: {mode: Custom, colors: [{hex: '#18354B', ratio: 60, placement: 夜间站台},
                  {hex: '#408F91', ratio: 25, placement: 木马背面反光},
                  {hex: '#F4C784', ratio: 15, placement: 顶棚灯泡}]}
        prompt_helper: {enabled: false}
【图上文字】无
【待核对】Recipe 内部配置未在面板确认；分辨率、点数与耗时未读取（null）
```

反例（判不合格）：正文写成 `pink hair, carousel, night, looking back, masterpiece`；
用 Flash 出成品稿；从热门榜单选 Recipe；自己给 LoRA 写触发词 `lora:xxx:0.8`；
配色只写「蓝绿夜色」不给 HEX 与比例；手部写「手很好看」。

## 参考文件

| 文件 | 管什么 | 什么时候读 |
|---|---|---|
| [tsubaki3-handbook.md](references/tsubaki3-handbook.md) | 家族分支、五槽写法、参考图双通道、图上文字三件、漫画面板、风格/光/材质/空间、八条自检、§12 家族专项防崩坏、质量词 | 写具体提示词、配面板、处理手部与双人问题 |
