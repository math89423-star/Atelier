# Tsubaki.3（PixAI）出稿手册

> 来源：官方博客 `blog.pixai.art/en/tsubaki-3-prompt-guide/`+ 文档 `docs.pixai.art/docs/models/tsubaki3`。
> 一句话：**描述它，不要给它堆 tag**（官方原文 "Describe It, Don't Tag It"）。
>
> 职责边界：把已完成的画面 brief 转成 PixAI 面板配置单和可粘贴的 Tsubaki.3 自然语言提示词。先按 §0.1 选 Recipe、LoRA、调色盘和参考图，再按 §2 写五槽描述。
>
> 本文件里的 `8-block` 指 `creation-image-prompt/SKILL.md` 的八段顺序：`subject → appearance → outfit → pose-expression → scene → camera → light-color → quality`；Tsubaki 五槽是家族内翻译，不另造第二套通用顺序。

## 0 家族分支（Standard / Flash）

> 命名边界：PixAI 官方 UI 的 Tsubaki.3 生成模式写作 **`Flash / Pro / Ultra`**；本文的 `Standard` 是项目内简称，指“全量 Tsubaki.3（通常按 Pro / Ultra 档）”，不是官方 UI 里一个叫 `Standard` 的档位。用户说“标准版”时按全量版处理；说 `Flash` 时按蒸馏版处理。

| 分支 | 官方对应 | 用途 | 判据 | 注意 |
|---|---|---|---|---|
| Tsubaki.3 Standard | `Tsubaki.3` 全量版；UI 的 `Pro` / `Ultra` 档 | 重点图、手/脚/双人接触、复杂构图、最终交付 | 质量优先 | 默认优先；出图前先出 2–4 张挑选 |
| Tsubaki.3 Flash | `Tsubaki.3 Flash` 蒸馏版；UI 的 `Flash` 档 | 草稿、构图试错、批量发散、速度优先 | 速度 / 成本优先 | 手、脚、双人接触风险更高；不作为最终稿默认 |

- IF 用户没有指定分支 THEN 默认全量版（Pro 档起测），不是 Flash。
- IF 用户明确要 Flash / 快 / 草稿 THEN 在输出里标 `branch=Flash`，并提示手、脚、双人接触风险。
- IF 重点图用 Flash 出稿 THEN 判不合格：回全量版重出，或只当草稿。
- 官方只确认 Flash 是**蒸馏版、用更少步数**；没有公开逐项 step / CFG / 价格表。第三方 2026-10 实测（Flash 约 800 credits/张、Tsubaki.3 约 4400 credits/张；中位耗时约 54s vs 140s）只作选档参考，实际以 PixAI UI 当前显示为准。
- 官方参数入口以 `Mode`（Flash / Pro / Ultra）与 `Resolution`（M / L / XL，最高 2048×2048）为主；不要默认套 SDXL 的 `CFG 7` / `28 steps`，当前面板是否暴露 Steps / CFG 以 UI 为准。

> TODO: 官方逐项参数差异、价格 / 额度、参考图数量上限、Flash 质量差异仍需 UI 实测；未确认前不写成官方结论。

### 0.1 从 brief 选配置

1. 从 `creation-image-brief` 取画面、参考图账本、`must_keep` 和 `must_avoid`。给每个关键要求找一个主要控制来源。例如画风交给收藏夹 Recipe，角色身份由操作者自挂的 LoRA 承担，蓝绿夜色交给调色盘，人物看向谁交给正文。已知底图编辑时，从 `change_set` / `keep_set` 写修改句，参考通道按 §4 选。
2. **选 Recipe：只从收藏夹取。** 收藏夹是风格向库存，只用它定风格基调，不用它承担姿势、构图或剧情。把 brief 的 `style`、`quality_target`、`render_facts` 和它比，从 `收藏夹` 标签页（上限 10）挑最接近的一条，最多 2 条备选。不跨到热门、最近使用或全站去泛选；收藏夹为空或都不匹配时，`recipes` 留空并说明，不拿热门榜单凑数。有缩略图或示例就据画面判断，没有就标 `candidate` 并写明待核对项；应用过并在面板确认后再记 `applied`。
3. **LoRA：不选，由操作者自挂。** 本文件不推荐、不猜权重、不代替操作者决定 LoRA。配置单只记 `lora_policy: operator_managed` 和操作者已声明的信息，不写自拟的触发词或权重。挂上后平台会自动把触发词追加到输入框末尾，粘贴前核对去重；若自挂的 LoRA 把风格拉离 Recipe，先降 LoRA 权重，不改 Recipe。[LoRA 基础](https://docs.pixai.art/docs/lora/lora-usage)
4. **配色。** 将 brief 的主色、辅助色和点缀色映射到 Library 预设或 Custom 色板。自定义时交付 HEX 与比例，用正文指明颜色的落点。保留用户明确指定的发色和服色，把可变色留给背景或反光。例稿中的比例是设计建议。[官方调色盘指南](https://blog.pixai.art/en/tsubaki-3-color-palette-guide/)
5. **定 Helper 与负向词。** 配方有说明时依说明。需要检查原句效果时关 Helper，需要平台扩写或翻译时可开。保留原稿，开启后到 View Task Details 回读实际改写稿。负向词分开列面板现值与本图建议追加项，保留项优先，如要保留颗粒就剔除压颗粒的负向词。Recipe 对正向、负向、调色盘或 LoRA 的覆盖顺序待面板核对。[Prompt Helper](https://docs.pixai.art/docs/tools/panel-tools) · [负向提示词](https://docs.pixai.art/docs/models/model-params)
6. **交稿。** 按 §2 把选定的角色、动作关系、机位和光源连成可粘贴的描述。输出下列配置单，逐项标明建议、已应用或待核对。分辨率、生成速度、点数与等待时间按当前面板记录，未读取的值用 `null`。用户只要 prompt 时直接给正文。

### 0.2 配置单示例

需求是粉发角色在夜间旋转木马上回头看站台。下例从收藏夹取一条风格向 Recipe 定基调，配色交给调色盘，视线与光源写进正文，LoRA 留空由操作者自挂。

```yaml
model: Tsubaki.3
mode: Pro
recipes:
  - name: Colored Pencil Grain
    source: favorites
    purpose: 风格基调：彩色铅笔颗粒
    status: candidate
    pending: 未核对内部配置，应用前后对比面板
lora_policy: operator_managed
loras: []  # 由操作者自行挂载
references: []
palette:
  mode: Custom
  colors:
    - {hex: '#18354B', ratio: 60, placement: 夜间站台}
    - {hex: '#408F91', ratio: 25, placement: 木马背面的反光}
    - {hex: '#F4C784', ratio: 15, placement: 顶棚灯泡}
prompt_helper:
  enabled: false
  reason: 需要看清 Recipe 与提示词各自起作用的部分
  rewritten_prompt: null
raw_prompt: >-
  A pink-haired rider turns on a white carousel horse and looks back toward the empty platform.
  Frame her from the waist up, with the dark blue platform visible past her shoulder.
  Amber canopy bulbs light her cheek; teal reflections follow the curve of the horse's back.
  Rendered with visible colored-pencil grain and hatched shading.
negative:
  panel_current: null
  suggested_additions: [crowd]  # 站台需要空无一人
settings: {resolution: null, batch: 1, speed: null, credits: null, estimated_wait: null}
```

操作者挂了 LoRA 时，只在配置单里记其声明的名称与用途，权重和触发词以面板为准；不确定的字段写 `null`，不代填。

## 1 核心：像给插画师下 brief 一样写

- 你给插画师下 brief 不会扔一堆词，而是说：**里面是谁、在做什么、从哪个角度看、光是什么样、要什么风格**。
- 真正在起作用的是**连接词**：`her back mostly turned to the camera as she looks back over her shoulder`（身体与头朝不同方向）、
  `a lit shop sign directly behind her throws a warm orange rim light along`（光来自哪个物体、落在哪里）。
- **介词与动词比形容词值钱**：画面成立靠"谁在谁后面、什么照亮什么、谁看着谁"。

## 2 五槽描述顺序（照填不会漏）

| 槽 | 回答 | 示例片段 |
|---|---|---|
| Subject 主体 | 谁 | `A black-haired girl in a white collared shirt and navy cardigan` |
| Details 细节 | 穿什么/在做什么/什么表情 | `stands on a rooftop at night in light rain, looking back over her shoulder` |
| Framing & Camera 构图机位 | 什么角度/多近 | `medium shot from slightly below, shallow depth of field` |
| Light 光 | 从哪来/什么氛围 | `a lit shop sign behind her throws a warm orange rim light` |
| Style 风格 | 插画/漫画/动画静帧/写实 | `anime illustration, crisp clean linework` |

- **IP 角色写两段式**：`Cyrene from Honkai: Star Rail, with long pink hair fading to lilac at the tips` —— 角色名与作品名必须同句出现；只写角色名模型不知道是谁，只写作品名等于没定角色。Tsubaki.3 不认 booru tag，正文里不要塞 `cyrene_(honkai:_star_rail)`，也不要写 `adult` / `mature` 这类年龄 tag，成年性由角色本身与外貌描述承载。

**中间两槽（机位、光）是大多数人跳过的**，也正是"完成品"与"草图"的差别。
短提示词也行：只想要氛围时三句话足够——**想更具体就写得更具体，每多一句就从模型手里拿回一个决定权**。

## 3 语言

- **可以直接用中文/日文/韩文写**，不用先翻英文；同样的描述写成三种语言，风格会不同，但**写进去的要素都能过**。
- **例外**：专有名词与技术词留英文更可靠——`bokeh`、`rim light`、`wide-angle` 这类映射更准；IP 的角色名与作品名保留官方英文原名，不音译（`Cyrene from Honkai: Star Rail`，不写 `Xilian from Bengtie`）。

## 4 参考图（两个通道，用途不同）

| 你想保留什么 | 用哪个通道 |
|---|---|
| 构图/姿势/摆放（内容整体换掉） | **Base image**（右侧槽）——把角色也一起换掉，只借姿势/摆放/氛围；喂它**姿势清晰 + 背景干净**的图 |
| 只改一个指定部分（其余不动） | **提示词框里的 reference slot**——"改一处，留其余" |
| 角色外观搬到新场景 | **提示词框里的 reference slot** |

- 调用写法：`@image1` 指代参考图；`Put the character from @image1 in a rainy convenience store parking lot at night. Keep the character's appearance exactly as in the reference.`
- **改一处要写"保留什么"**：`Change her hair color from black to pale silver, keeping her hairstyle, expression, outfit, and the background unchanged.`
- **点名具体物件，不要用类别词**：`the navy ribbon bow at her collar` 能保住那个蝴蝶结；`her accessories` 太笼统，什么都护不住。
- 场景描述很细时，加一句兜底：`The character's appearance must be determined entirely by the reference image. Do not redesign the hair, outfit, or facial features.`
- 一张参考图还能出：三视图（`Generate a three-view sheet of the @image1 character: front view, side profile, and full back view.`）、表情表、手办、贴纸组。
- 官方示例以**一张主参考图**为主；UI 若允许多张，每张参考图独立写“借什么 / 不借什么”，不要把多张角色参考混成一个角色。参考图数量上限未在官方原文确认，默认按一张主参考图写。

## 5 图上文字（content + position + job 三件）

- 关键是**"这份文字在版面上干什么"**：headline / subhead / label / panel number / dialogue。定了职责，字号、位置、字性格一起落位。
- **点名字体形态**：`in Japanese hiragana` / `in printed English capitals` / `in Simplified Chinese` —— 字更干净。
- 多段文字：**先声明每段文字，再描述画面**：
  ```text
  headline text: "STRIDE", vertical tag text: 「一歩」, caption text: "NO.01"
  ```
- 文字当主角时给它地盘：`The character's name written in extremely large, bold, thick block letters, occupying the upper half of the cover, the character illustration overlapping the lower edge of the lettering.`
- 层级用尺寸+位置一起拆（报头在上、副题紧跟、期号小角落，可直接给比例）。
- **标注要带指向**：`Small label text "hood lining" with a thin leader line pointing to the inside of the hood` —— 有 `pointing to` 才出引线。
- 图里有 UI/图标/按钮时，结尾加 `no text` 让这些区域保持干净。

## 5.5 商用工作流五段（海报 / 封图 / 整页漫画）

单图插画用 §2 五槽；做海报、封图、整页漫画这类要重排版与多角色的稿，用官方另一套五段：

```text
① Style and effects      画风 / 光感 / 对比 / 机位 / 光圈 / 虚化
② Content summary        一句话说清画面在发生什么
③ Character description  每人外貌 + 姿态 + 位置（多角色必须逐个点名分配）
④ Text design            图上文字
⑤ Layout description     版式
```

- 画面有两个以上角色时，每人一段，位置与朝向写死；它不像 NovelAI 会自己分槽。
- 五段与 §2 五槽不混用：单图插画用五槽，要排版的用五段。
- 来源：`docs.pixai.art/docs/models/tsubaki3-workflow`。

## 6 漫画面板格式

```text
Panel 1: a girl looks out a classroom window at the rain, speech bubble text "It's raining again."
Panel 2: close-up of her hand tapping a pen on the desk.
Panel 3: she stands under the school entrance roof, the empty schoolyard behind her.
Panel 4: a boy holds an umbrella out to her from off-panel, small speech bubble text "Share?"
```

- **一格一段、面板号开头**：编号把内容绑到位置，写几格出几格（4/6/9 格同法）；黑白就说 `black-and-white manga page`。
- 对话框还能指定三件事：形状（regular round / jagged burst / empty）、**尾巴指向谁**、内容（`text "..."` 精确引号）。

## 7 风格：拆成部件写（不要风格名）

四个角度：**线条**（有无描边/粗细/均匀或有压感）、**上色**（平涂/渐变/可见笔触）、**配色**（饱和/低饱和/限定色）、**表面**（纸纹/颗粒/干净无噪）。

```text
A girl standing by a window. Soft graded washes with visible paper grain, thin uneven ink outlines that break in places, muted low-saturation palette, white paper showing through in the highlights.
```

整句里**没有一个风格名**，但出来就是水彩——因为它写的是水彩的**物理证据**。
不必四角全填：挑该风格"不能没有"的一两角写透（水彩=纸纹+洇；赛璐璐=硬边阴影+有限层次；复古印刷=网点+套印偏移）。

**保留角色换风格**：走 reference slot + 点名保留项——
`Keep the character in @image1 exactly as she is — her face, hairstyle, and outfit — and redraw the whole image in a soft watercolor picture-book style with visible paper texture.`
跨度越大越要写"部件的构成方式"；长跳时再补一句"不要什么"（复古印刷加 `no smooth gradients`）。

## 8 光（四件事）

**方向 / 颜色 / 软硬 / 来自什么物体**——最后一件事最值钱：`Warm light` 不如 `the warm light from the shop sign behind her`。
光源一点名，模型就知道入射角、扩散范围、边缘软硬，还会把光源画进画面。

同主体同构图，只换光就换情绪（三组对照可直接抄）：

```text
Harsh midday sun from directly overhead through a skylight, short hard-edged shadows pooling at her feet, high contrast, bleached highlights.
Low golden sunlight raking in from the far end of the corridor behind her, a long shadow stretching toward the camera, warm rim light along her hair and arm, dust floating in the air.
A single fluorescent tube overhead is the only light source, a small pool of cold white light around her, the rest of the corridor falling into deep darkness.
```

再看**摄影方式**当光写：`direct flash` / `studio soft box` / `available light` / `security camera` —— 换一个词，整张图的"被拍摄感"就变。

## 9 材质与写实度：可以一格一格拨

- 写实度是**连续标尺**（扁平 2D ↔ 半写实 ↔ 照片级），**同一张图里允许不同元素处在不同档**：
  `A flat-shaded 2D anime character composited into a photorealistic photograph of a convenience store at night.`
  （角色层 `flat-shaded, flat colors, clean cel shading`；环境层 `photorealistic photograph`；中间用 `composited into` 连接。）
- **材质写物理特征**：问自己"这东西摆在桌上，哪几个特征一眼就看出它是什么材质"，然后写那几个。
  - PVC 手办：`glossy painted plastic surface with smooth highlights, visible seam lines`（**合模线**是关键）
  - 像素画：`visible pixel grid, dithering, hard-edged pixels, limited color palette`
  - 陶瓷=釉面反光+细开片；毛毡=纤维+毛边；刺绣=走针方向+底布；金属=镜面反射+倒角
- **让可信的环境替主体背书**：放进真实展示环境（`studio product photography, soft box lighting, seamless white backdrop`），物体就更像实物。

## 10 空间与构图

- **有"多少"就给数**：`More than 80% of the image is pure black negative space. The character is rendered small and positioned at the bottom center.`
  数字不必精确（`roughly 65%`、`about a third` 都行）——**重要的是给模型一个对齐物**。
- **位置用关系写**，不用绝对坐标：`the left panel positioned slightly lower and level, the right panel slightly higher and tilted`。
- **两个主体就写"谁看着谁"**：`the first standing at the foot of the bed seen from behind, the second lying on the bed seen from a high angle. The standing one looks down toward the lying one.`
  （位置 + 各自视角 + 视线关系三件，最后一件才把两人放进同一张画。）
- **透视可以点名**：`Ultra-wide / high angle / fisheye / isometric`；注意透视词会把画面推向摄影端。
- 对照：这些摄影与影调词（焦段、光圈、影调分析）在 prose 轨有效，在 tag 轨（NovelAI / SDXL）无锚无效，换词口径见 `novelai-v5.md`。

## 11 交稿前八条自检（官方 checklist）

1. 是不是写成了连贯的描述句？
2. 五槽里的**机位**与**光**填了没？
3. 有参考图的话，放对通道了吗？
4. 图上文字：内容、位置、职责三件齐了吗？
5. 风格拆成部件了吗？
6. 光：方向、颜色、软硬、来源四件齐了吗？
7. 材质与写实度是否**逐元素**指定？
8. 每处"多少"有没有给数字？

> 官方提示：所有示例都是在 **Prompt Helper 关闭**下生成的——想看清"提示词本身做了什么"，就关掉 Helper 测。

## 12 防崩坏与防畸形（Tsubaki.3 专项）

> 通用人体账本、风险矩阵与修复分级见 `skills/creation/creation-image-prompt/references/anatomy-integrity.md`；本节只写 Tsubaki.3 的写法差异。

### 12.1 正向描述 > 宽泛 negative

- Tsubaki.3 是 DiT 自然语言模型，**一句具体的手部/肢体描述，比一长串 `bad anatomy` 更有效**。
- 官方指南的示例全部是“描述画面”，不是“堆负面词”；negative 字段可以用，但只做短清单，不做主防线。
- **单主体先锁场景**：`one person in one continuous scene`；负向只加 `duplicate characters, inset portraits, panels, collage`。实测中宽泛 negative 对“多出人物”经常不够，正向写“只有一个人、一个连续场景”更稳。
- **Prompt Helper**：测提示词本身时关掉；正式出稿可开，但不要用 Helper 替代人体结构描述。

### 12.2 手部：写“哪只手、在哪、做什么、几个指头”

差：

```text
beautiful hands, perfect anatomy, detailed fingers
```

好：

```text
Her right hand rests flat on the wooden table, palm down, one thumb and four relaxed fingers visible; her left hand is hidden in her coat pocket.
```

- 两只手都入画时，**左右各写一句**；只写 `hands` 模型会自由分配。
- 手在持物时，先写道具形状，再写拇指/食指/其余手指的分工；不要只写 `holding a cup`。
- 手不是叙事重点时，直接藏：`hands in pockets` / `arms behind back` / `holding a book` / `hands out of frame`；藏了就不要写手指细节。
- 手部特写单独出图：`a close-up of one right hand, palm down, one thumb and four relaxed fingers, wrist connected to forearm`。

### 12.3 构图：景别 / 机位 / 视线三分离

官方构图实测的三条硬规则：

- **Framing**：`full body` = 头顶到鞋底都入画，不等于人物变小；要人物变小再加 `small in the frame` 和周围留白。
- **Angle**：`from above` 是镜头高，不是人物低头；`from below` 是镜头低，不是人物抬头。
- **Gaze**：`looking up/down` 是人物自己看哪；和机位分开写。
- **半身**：不要只写 `waist-up`；写下缘的身体地标，例如 `bottom edge exactly at her waistline, where the dress gathers`。官方实测只写 `waist-up` 仍会画到膝盖/大腿。
- **全身**：`from the top of her hair to the soles of her shoes, small margin above and below`；不写 `full body` + `wide shot` 同用。
- **特写**：`head, neck, and shoulders, bottom edge at her upper chest, top of hair inside the frame`。
- **单人图**：`one person in one continuous scene, no duplicate, no inset portrait, no panels, no collage`。

### 12.4 双人：写身体账本，不写“拥抱”

```text
Two people in one continuous scene. A stands on the image-left, facing right; B stands on the image-right, facing left. A's right hand rests on B's left shoulder; that is the only contact point. Four arms, four legs, two heads total. No other contact.
```

- 一个接触点；拥抱只写手臂绕肩/绕腰，不同时写腿、头发、衣服全缠。
- 前后站位比拥抱/背负稳；必须拥抱时先降成半身或剪影。
- 多角色参考图会互相融合，不等于多个角色；一个角色一张参考图。

### 12.5 参考图：别把坏手带进来

- Base image 借姿势/摆放/氛围，喂**姿势清晰、背景干净**的图；角色外观走 reference slot。
- 不要拿一张已经坏手/坏腿的生成图当姿势参考；错误会跟着姿势一起进来。
- 参考图只借你点名的东西：`keep the pose and framing, do not copy the hands or the background`。

### 12.6 负向短清单（按需，3-6 个）

```text
low quality, blurry, deformed anatomy, extra limbs, bad proportions, bad hands, missing fingers, extra digits, fewer digits, cropped
```

- 不要把所有词都倒进去；只留本镜真实风险。
- 手不在画面就不加手部词；手**故意**被遮住（插兜/背后）也不要加“手出画/手被裁”这类词，否则会把构图往回拉。
- 需要手完整入画时，负向才要防“手被藏/被裁”，而不是防“手存在”：`gloves, sleeves covering hands, hands out of frame, cropped hands`。

### 12.7 修复：Hand Fix / Repaint

- 只有手坏、其余都好：mask 整只手 + 手腕 + 一点周边空白，给手指重画空间。
- Repaint prompt 只写目标手：`a natural open hand reaching toward a falling leaf, palm facing the leaf, one thumb and four relaxed slightly spread fingers`。
- denoise：微调 0.4-0.6；大改 0.7-0.8；PixAI Repaint 默认 0.75 可作起点。
- 连续两次修不好：换手势/换视角/换构图，不继续加 negative。
- 多手/多腿/躯干拧断属于拓扑错误，直接重出，不整图 inpaint。

### 12.8 模型选择

- 手、脚、双人接触是重点时，优先 **Tsubaki.3 全量版**；社区实测反馈 Tsubaki.3 Flash 更容易出现不自然的手和多条手臂。
- 重点图先出 2-4 张挑选；不要用一张图赌全部。


### 13.1 质量词

- Tsubaki.3 是自然语言模型，没有 SD 的 `masterpiece` / `best quality` 质量词表；质量写在**画面证据**里，例如 `clean crisp linework`、`flat cel shading`、`two-tone shadows`、`crisp edges`、`detailed fabric folds`、`simple uncluttered background`。
- 按镜头需要挑 1–3 个，不要把所有“高质量”词堆上去；空泛的 `8K` / `ultra detailed` / `masterpiece` 会挤占五槽预算，也不保证细节落在该落的地方。
- 具体 `quality_target` 映射归 `quality-profiles.md`；本文件只给自然语言写法，不重新定义画质目标。
- 设定图 / 三视图 / 表情表的质量靠“页面上必须有什么”的清单写法，不靠堆 quality tag；见 §5 的图上文字与 §10 的空间写法。


- 不用 tag、谐音、缩写或黑话绕过平台限制；平台不允许的内容不写。

> 来源补充：`https://docs.pixai.art/docs/models/other-models`、`https://blog.pixai.art/en/tsubaki-3-prompt-guide/`、`https://blog.pixai.art/zh/ai-art-composition-beyond-prompts-zh/`、`https://ainformation.jp/article/16028`、`https://dev.to/abiramivina/fix-ai-hands-in-ai-art-what-worked-what-didnt-and-what-it-cost-2ogi`、`https://im2.papanda.jp/pixai-tsubaki-3%E3%81%A3%E3%81%A6/`。
