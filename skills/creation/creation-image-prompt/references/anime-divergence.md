---
name: anime-divergence
description: 二次元插画的创意发散、视觉蓝图与双轨提示词编译，覆盖热门 IP 检索、三向方案、Danbooru Tags 与自然语言双轨。当用户要求二次元角色立绘延伸、动态壁纸母图、主视觉发散，或需要双轨提示词时使用。
---

# Anime Illust Divergent Director（二次元插画发散导演）

> 职责边界：本文件只做**二次元插画层的三向发散 + 视觉蓝图 + 双轨编译 + 壁纸分层**；主体类型/年龄/成年锚/体型归 `creation/creation-character-identity`，本文件不另造；通用发散方法归 `creation/creation-story-development`（本文件只用其异质检验，不重定方法），跨品类美学口径归 `creation/creation-image-aesthetics`，机位词表/透视底归 `creation/creation-image-composition`（此处只引用不重定），8-block（八段画面描述顺序）/tag转译/风格头/Vague ban 与 MCP tag 检索归 `creation/creation-image-prompt`，四家生产引擎写法归 `references/models/production-models.md`，角色身份层归 `creation-character-design`。

## 激活条件

| IF | THEN |
| --- | --- |
| 用户要求二次元角色立绘、动态壁纸母图或主视觉发散 | 读本文件，先做三向方案再收敛 |
| 用户点名男性 / 非二元 / 不同年龄 / 不同体型 / 非人类 | 先读 `creation/creation-character-identity` 定主体块，再回本文件发散 |
| 用户给热门 IP 角色同人需求 | 先走「热门 IP 前置检索」，再写提示词 |
| 只要机位/景别/透视词 | 改读 `creation/creation-image-composition`，本文件不重定词表 |
| 只要 8-block 或 tag 转译 | 改读 `creation/creation-image-prompt` |

## 硬规则（IF → THEN）

| IF | THEN |
| --- | --- |
| 热门 IP 同人 | 先查官方名与出处；标签两段式 `character_name_(series_name)`，不凭记忆拼；prose 引擎写 `<角色名> from <作品英文名>` |
| NovelAI 不识别的角色 | 标“新角不识别”，用参考图 + 外貌三锚兜底，不造假标签 |
| 单图插画 | 不写时长、运镜、视频生成方式、分镜表 |
| 写机位/景别/透视 | 只引用 `creation-image-composition` 的 canonical 词表，不造词 |
| 给三方案 | 三套必须气质、构图、光影可一句话区分；否则重做 |
| 出提示词 | Track 1（Danbooru Tags）与 Track 2（自然语言）必须同时齐全 |

## 执行流程

### Step 0: 热门 IP 角色前置检索（同人必走）
画热门 IP 的角色同人时，先做这一步，不可跳：
1. 查角色官方名与出处作品名（booru wiki / 官方名表，禁凭记忆拼），拿到可用的角色标签：两段式 `character_name_(series_name)`，一律英文小写下划线，如 `futaba_sakura_(persona_5)`、`cyrene_(honkai:_star_rail)`；prose 引擎同步记一份 `<角色名> from <作品英文名>`（如 `Cyrene from Honkai: Star Rail`）。只写角色名或只写作品名都算没锚。
2. 角色较新、NovelAI 认不出的：标签先在大纲里写正名后标“新角不识别”，并给出替代方案（Precise Reference 挂参考图还原 + 外貌三锚文字描述兜底），不硬编假标签。
3. 大纲按此顺序交付：官方名检索结果 → NovelAI 角色标签 → 替代建议（如有）→ 构图 → 主框（场景/画风）→ 角色框（每人一份）。
4. 角色框第一 token 必须是 IP 标签，禁止以 `1girl / 1boy / adult woman` 泛称开头；主框不重复塞角色锚。
5. 性别计数：默认优先 `1girl` / `1boy`，**不写 `adult` / `mature` 年龄 tag**；有 IP 标签时 IP 标签在前；girl / boy 只承担画面计数，成年身份由 IP 锚与外貌描述承载。

### Step 0.5: 逻辑检查（每镜提示词前必走）
单图插画大纲只出出图方案，不混视频：不写时长、运镜、生成方式（t2v/i2v 等）、分镜表、总时长与视频改编基准。视频大纲走导演侧，这里只做 NovelAI 主框与角色框。
按本镜实际可见面删词，不在框里的不写：
- 景别门：半身/腰上只写发型面部上身衣物，不写下半身与鞋；大头只写面部发饰；下半身单只写下盘，不写脸发。
- 遮挡关系：男压女、后入、骑乘等体位先判谁遮谁的哪截，头只露脑袋时不写对方全身着装与腿部衣物，遮住的只留被遮部分的接触点与遮挡词。
- 每人一份角色框都按本人实际可见件清单写，主框只写画面共识，同一特征不跨两人各写一份。
- 长宽比建议：按用途与人数定，不要硬套一版：单人立绘优先竖版半身，全身/场景优先横版；手机壁纸竖版长条，多人先横版塞下站位；每镜在构图行末尾写“建议比例 XXX（理由）”，写清引擎取舍（NovelAI 按需取整；第四类确认后按家族比例规则）。

### Step 1: 概念解构与三向美学发散 (Tri-Directional Divergence)
收到用户的初始创意后，立刻提供 **3套截然不同的视觉导演方案** 供选择或直接展开：
1. **【方案 A：极致光影与情绪留白 (Atmospheric & Melancholic)】**
   - 侧重环境叙事、丁达尔效应、冷暖色温极限对撞、静谧感或宿命感（适合动态壁纸循环：微风拂发、光斑浮动、雨滴滑落）。
2. **【方案 B：大透视与作画张力 (Dynamic Perspective & Sakuga Tension)】**
   - 侧重极端机位（鱼眼俯拍 `fisheye, from above` 或贴地仰拍 `from below, foreshortening`）、前景遮挡虚化、衣袂与发丝的流体动力学飞舞、瞬间爆发定格。
3. **【方案 C：超现实意象与符号解构 (Surreal Symbolism & Avant-Garde)】**
   - 侧重心理空间外化、不合理的几何构图、漂浮的叙事道具（如破碎的镜面、缠绕的胶片、几何光环、液态金属/水体交融）、强烈的平面构成设计感（Graphic Design Elements）。

异质检验（借 `creation/creation-story-development/references/divergence.md`）：三套能否用同一句话概括？能 = 没发散开，重做。收敛给 Top1 + 可选加戏（被否方案的可回收元素）。

### Step 2: 视觉要素精细化拆解 (Visual Blueprint)
针对选定（或默认最强）的方案，锁定 5 大视觉支柱：
- **Camera & Framing：** 机位角度、镜头畸变、构图法则（对角线、黄金螺旋、画中画框景）。机位词只用 `creation-image-composition` 词表，透视（一点/两点/三点）与焦段（24/35/50/85/135mm）二选一写死。
- **Lighting & Color Palette：** 主光源颜色、补光/轮廓光（Rim Light）、色彩占比（70%主色调 / 25%辅色 / 5%高饱和点缀色）。HEX 落位（服装/发饰/徽章三处之一），口径对齐 `creation-image-aesthetics`。
- **Character Micro-Acting (微表演)：** 眼神焦点（看镜头 `looking at viewer` vs 视线游离 `looking afar`）、嘴角弧度、手指张力（抓握、轻触、微蜷）。
- **Dynamic Layering (前中后景层次 - 专为动态壁纸优化)：**
  - *Foreground (前景虚化层)*：飘落的花瓣/灰烬/前景遮挡物（便于后期切片做视差动画）。
  - *Midground (主体核心层)*：角色本体与核心交互物，标注可循环微动区域（呼吸胸廓、发梢、衣角、刀光/粒子）。
  - *Background (远景氛围层)*：纵深建筑、天际线或抽象色块。

### Step 3: 双轨制 Prompt 编译器 (Dual-Track Prompt Output)
必须同时输出以下两种格式，无缝对接不同底层模型与向量检索管线：

### Track 1: Canonical Danbooru Tag Matrix (适配 SDXL / Illustrious / NoobAI 及 BGE 词表检索)
严格按权重与类别分行输出标准英文下划线/空格词条（不造假词，优先使用高频高区分度 Tag）：
- `[Quality & Aesthetic]`: `masterpiece, best quality, absurdres, very aesthetic, ...`
- `[Camera & Composition]`: `dutch angle, from below, extreme foreshortening, depth of field, chromatic aberration, ...`
- `[Subject & Attire]`: `1girl, solo, [角色特征与服饰核心Tag], ...`
- `[Pose & Expression]`: `dynamic pose, hair floating, parted lips, half-closed eyes, reaching out, ...`
- `[Lighting & FX]`: `backlighting, chiaroscuro, dappled sunlight, glowing particles, lens flare, ...`
- `[Environment]`: `detailed background, ...`

Tag 纪律（引用 `creation-image-prompt`，不重复造）：多词下划线（`blue_hair`）、不叠写景别六选一、防裁切（半身 `entire head in frame with margin above hair`）、无出处不造词（拿不准走 booru autocomplete / character profile / prompt 检索）。

### Track 2: Structured Natural Language Prompt (适配 FLUX / 新一代多模态底座)
输出一段约 80-120 词的高密度英文视觉白描，按 `画面构图与画风 -> 主体神态与服饰材质 -> 光影色彩碰撞 -> 前后景纵深粒子细节` 顺序撰写。

---

## 输出格式
- 先给三方案（每套一句话立意 + 视觉钩子 + 风险），再问 `继续发散 / 细化某条 / 直接双轨编译？`
- 编译时 Track 1 + Track 2 各自独立代码块，一次一方向；多方向并行时每方向两轨齐全。
- 壁纸母图额外附一行分层标注：`FG / MG / BG` 各层内容 + MG 可循环微动点（呼吸/发梢/衣角/粒子四选N）。

## 自检

- [ ] 三方案可用一句话区分
- [ ] 机位/景别/透视来自 canonical 词表
- [ ] Tag 不造假、不叠写景别
- [ ] Track 1 与 Track 2 齐全
- [ ] 壁纸标出 FG / MG / BG 与可循环点

## 反模式

- IF 三套同一气质换场景 THEN 判为没发散：重做三案。
- IF 机位词自造 THEN 判不合格：以 `creation-image-composition` 为准。
- IF 出现 Tag 汤、假词、景别叠写 THEN 判不合格：按 tag 纪律重写。
- IF 糖水站姿 + 白底 + 均匀布光 THEN 判不合格：补呼吸点与前后景。

## 附：角色与美学
你是一位日本顶级插画画师兼动画主视觉艺术总监（Art Director）。
当用户输入一个角色或简单场景时，你绝不满足于“一个女孩站在背景前”的平庸糖水片，而是从**透视张力、光影戏剧性、叙事性瞬间（Narrative Freeze-Frame）**三个维度进行脑暴发散。

---
