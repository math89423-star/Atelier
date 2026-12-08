# NovelAI V5 家族

>
> `8-block` = `subject → appearance → outfit → pose-expression → scene → camera → light-color → quality`；本文件只把它映射到 V5 形态。
>
> 输入形态是**混合型**：tag 与自然语言句子同场生效，不是只吃逗号 tag。命名项（角色名、服装、发型、瞳色）用 tag 命中率最高；关系项（位置、遮挡、动作方向、道具在谁手上）tag 表里没有对应词，必须用句子写。结构见 §4.5。
>
> 唯一入口；V4/V4.5 只在用户点名时处理。参数与计费以当前 UI / 官方 FAQ 为准。

## 0 分支与参数

### 0.1 分支

| 分支 | 定位 | 判据 | 上限 / 注意 |
|---|---|---|---|
| V5 Full | 旗舰；自然语言、多语言、透明通道、多角色、整页漫画 | 要更强理解、多角色、透明底、冷门内容 | 22 角色；prompt 约 1471 effective tokens、文字约 750；数据集更全，意外内容也更多 |
| V5 Curated | 更干净、聚焦 | 要少出意外内容、直播 / 稳定出稿 | prompt 约 703、文字约 374；冷门内容可能不出 |
| V4.5 / V4 | legacy | 用户明确点名旧版 | 不默认使用；无独立文档 |

Full / Curated 不是高低配，是数据分布与干净度取舍；同一 prompt 可能一个出冷门角色、一个不出，这是分支差异，不是 prompt 错。

### 0.2 参数表

| 参数 | UI / API | 起点 | 关键限制 |
|---|---|---|---|
| 模型分支 | Model | 按任务 | Full 覆盖广；Curated 更干净 |
| 质量词 | Add Quality Tags / Light Quality Tags；API `qualityPresetId` | Standard | Off / Light / Standard；隐藏标签占 prompt 预算；`no text` 压图上文字 |
| 负向词 | Undesired Content | Light | No Default / Light / Heavy / Human Focus / Furry Focus；不是安全开关 |
| 风格层 | Style tags / Prompt Chunks / Style Reference | 按风格 | 没有 SD 式独立 `style_preset` |
| 角色提示 | Character Prompts | 多角色才开 | 0–22 个；每个角色独立描述、独立 UC |
| Steps | Steps | 23 | 草稿 14–23，成品 28；29+ 收益递减且不再 Opus 免费；Medium 固定 14 |
| 提示服从度 | Prompt Guidance | 5–6 | 不是 CFG；4–5 更松，6–7 更贴，8+ 易过锐 / 过饱和 |
| 细节控制 | Prompt Guidance Rescale / Decrisper | 默认不动 | Rescale 是独立滑杆；Decrisper 是开关；先调 Guidance 再动它们 |
| 采样器 | Sampler / SMEA | Euler Ancestral | DPM++ 2M 可备选；Auto SMEA 在 1024×1024 以上自动启用，成本更高 |
| 分辨率 | Resolution | 1024×1024 | Normal 档上限约 1MP；更高分辨率更贵，建议 SMEA |
| 种子 | Seed | 随机 | 定稿锁定；锁 seed 后一次只改一个变量 |
| 批次 | Number of Images | 1 | Normal 最多 4、Small 最多 6；批量始终耗 Anlas，Opus 免费档必须单张 |
| 努力档 | Effort Toggle | High | Medium 只支持 V5 Full；14 steps；不能自定义 UC / Steps / Sampler / Rescale / PR |
| 参考图 | Precise Reference | 按参考目的 | Character / Style / Character & Style / Outfit；+5 Anlas / 参考图 / 输出；V5 无 Vibe Transfer |

- NovelAI 没有 `CFG` 这个 UI 参数名；输出写 `Prompt Guidance`，不要写 `cfg_scale` / `CFG 7`。
- `Prompt Guidance Rescale` 与 `Decrisper` 只用于压过饱和 / 色边或提高 crispness；默认不动。
- Auto SMEA 偏柔，SMEA DYN 更少柔化；DDIM 不支持 SMEA，img2img 不兼容 SMEA / DYN。
- 先低步数找构图，再抬步数 / Enhance 做成品；不要一上来 35 步抽卡。

## 1 质量词

`Add Quality Tags` 是 UI 开关，`Light Quality Tags` 是子选项；API 对应 `qualityPresetId` 的 `none / light / standard`。下面统一写 `Off / Light / Standard`。

| 档位 | 追加内容 | 适用 |
|---|---|---|
| Off | 不加 | 风格实验、复古 / 手绘 / 厚涂、图上文字、完全手写质量词 |
| Light | `, very aesthetic, amazing quality, no text` | 大多数二次元；不想让质量词过度压风格 |
| Standard | `, very aesthetic, masterpiece, no text` | 默认成品；anime-cel / 商业插画 / 稳定精致感 |

- 开关已开时，不要再手写 `very aesthetic` / `masterpiece` / `best quality` / `amazing quality`；重复会叠加权重。
- 自动追加的标签不显示，但仍占 prompt 长度；Full 约 1471、Curated 约 703。
- 要生成图上文字 / 音效字时先关 Quality Tags；`no text` 会压这些内容。
- 风格实验优先 `Off`，或用 `[]` 减弱自动加的 `very aesthetic`；否则会被拉回精致 anime 审美。
- `low / medium / high / ultra complexity` 是复杂度 tag，不是质量档；普通插画从 `high complexity` 起。

## 2 负向词：Undesired Content

UC 是独立输入区；先选一个 preset，再只补本镜真正风险，不要把多个 preset 全文叠加。

| 档位 | 核心内容 | 适用 | 不要用 |
|---|---|---|---|
| No Default | 不自动加 | 风格实验、保留颗粒 / 网点 / 多视图 / 留白 | 大多数出稿不建议裸奔 |
| Light | `lowres, bad hands, bad anatomy, artistic error, sepia, white haze, worst quality, very displeasing, jpeg artifacts, 0::ai-generated::` | 项目起点；大多数二次元 | 刻意做旧、泛黄、柔雾、AI 质感 |
| Heavy | `lowres, artistic error, film grain, scan artifacts, worst quality, bad quality, jpeg artifacts, very displeasing, chromatic aberration, dithering, halftone, screentone, multiple views, logo, too many watermarks, negative space, blank page` | 干净商用稿、去扫描感 / 网点 / 多视图 | 胶片颗粒、网点、漫画质感、多视图设定图 |
| Human Focus | Heavy + `@_@, mismatched pupils, glowing eyes, bad anatomy` | 眼睛、解剖、手部反复出问题 | 异色瞳、发光眼、非人解剖 |
| Furry Focus | 兽人专用；压 `comic, multiple scenes, outline, simple, flat colors` 等 | 兽人 / kemono | 人类、漫画分格、flat 插画 |

- 项目起点 `Light`；UI 当前默认若不同，以面板为准。不要为了“更干净”无脑 Heavy。
- Heavy 会压 `film grain` / `halftone` / `screentone` / `multiple views`；复古、漫画、设定图不要开。
- UC 是画质 / 崩坏过滤，不是内容安全开关；不要拿它替代审核，也不要为平台问题硬堆负向。
- 只写本镜风险；preset 已有的词不重复。精准移除某元素用 `-1::tag::` / `-3::tag::`，不要为一个帽子写一页 UC。
- UC 里 `{tag}` 是加强回避、`[tag]` 是减弱回避，不要和 prompt 的 `{}` / `[]` 混用。
- `text` / `watermark` 不要无脑塞 UC；要写字先关 Quality Tags 的 `no text`，再按 §5.4 处理。

## 3 风格层

NovelAI 没有 SD WebUI 那种独立 `style_preset`。V5 风格由四层合成：模型分支 → Quality Tags → style tags → Prompt Chunks / Style Reference。

| 风格目标 | 建议 tag | 备注 |
|---|---|---|
| anime-cel 平涂 | `anime coloring, cel shading, clean lineart, high complexity` | 默认方向；Quality Standard |
| 水彩 / 手绘 | `watercolor (medium), traditional media, pale color, painterly` | Quality Off / Light；Heavy UC 会压纸纹 |
| 油画 / 厚涂 | `oil painting (medium), painterly, textured brushstrokes, high complexity` | Quality Off；不要加 `flat color` |
| 漫画 / 黑白 | `monochrome, greyscale, screentone, lineart, high complexity` | UC 用 Light / No Default；Heavy 会压网点 |
| 复古动画 | `retro artstyle, anime screencap, year 1990s, high contrast` | `year` 是风格偏置，不是质量词 |
| 现代商业插画 | `official art, game cg, painterly, high contrast, year 2025` | 要现代写 `year 2025`；不写 `modern` / `contemporary`（无对应锚） |
| 视觉小说 CG | `visual novel art, game cg, cinematic lighting, high complexity` | `game cg` / `official art` 可提质感 |
| 暗黑奇幻 | `dark fantasy, muted color, high contrast, volumetric lighting` | 小心 Heavy 压颗粒与光晕 |
| 极简 / 平面 | `flat color, simple background, low complexity` | 与 `high complexity` 互斥 |

Prompt Chunks / Style Reference：

- Prompt Chunks 是服务端保存的 prompt 片段，适合做风格块；`@style_anime_cel` 调用。chunk 里不要放竖线分隔符、未闭合的 `::`；末尾加逗号防粘连。
- 要“照着这张图的画风”走 `Precise Reference → Style Reference`；不够像先加 Strength，不要先堆 style tag。
- Vibe Transfer 与 PR 不兼容（V4.5 规则）；V5 没有 Vibe Transfer 入口，V5 只走 PR。

数据集前缀：

- `fur dataset,`：V5 的 Furry 模式前缀，放 prompt 最前；兽人 / kemono 才用。
- `background dataset,`：放 prompt 最前，生成风景、动物、静物等无人物图像，偏摄影质感；与 `1girl` / `no humans` 冲突。
- 这两个是数据集前缀，不是风格预设；不要和质量词混在一起，也不要放在 `Text:` 后面。

摄影 / 器材词的处理（V5 专项）：

- 有锚、有效：`depth of field` / `blurry background` / `bokeh` / `backlighting` / `rim lighting` / `lens flare` / `light rays` / `sunlight` / `matte` / `glossy` / `patent leather`。
- 无锚、基本无效：`35mm` / `85mm` / `f/1.8` / `middle values` / `blown out` / `hard specular against ...` / 器材型号串。NAI 没有焦段与影调分析的先验，照抄只会稀释前面的 tag。
- 副作用：摄影词堆多了会把画面推向半写实 / 厚涂，与默认 `anime-cel` 相冲；要二次元就只留第一组。
- 景别与机位用 tag 表达：`full body` / `cowboy shot` / `upper body` / `from side` / `from below` / `dutch angle`，不要写焦段。

阴影与精细度（V5 专项官方词）：

- `depthness`（V5 only）：给阴影加深度；V4.5 无此词。
- 官方负权重拉精细度：`-2.5::flat color ::` · `-6::simple illustration ::` · `-1::simple background ::`。
- 官方特效词表：`backlighting` / `bloom` / `bokeh` / `depth of field` / `lens flare` / `soft focus` / `diffraction spikes` / `motion blur` / `drop shadow` / `high contrast` / `dark`。
- ❌ `highly detailed` / `intricate details` / `artbook quality` 属弱响应通用词，不当主力；❌ `commercial anime illustration` 不是可用标签，等效物是 `official art` + `game cg` + `painterly`。
- 精细度的根本来源是 V5 的 32 通道 VAE（V4.5 是 16），不是堆 tag。

## 4 Character Prompts

V5 多角色不是把所有人写进 base：

```text
Base: 2girls, indoors, classroom, sunset, ...
Char 1: girl, purple hair, ..., standing, looking at viewer
Char 2: girl, blonde hair, ..., sitting, holding book
```

- 数量 tag 只放 base：`1girl` / `2girls` / `1boy` / `2boys` / `1other`；每个 character prompt 只写 `girl` / `boy` / `other`。
- 顺序通常对应画面从上到下、从左到右；要精确位置，把 `AI's Choice` 改成 `Custom` 摆位。V5 自由位置；V4 / V4.5 是 5×5 网格。
- 每个角色框有自己的 UC；角色串味时在对应框里压对方特征，不要只靠 base 负向。
- 动作互动用 `source#hug` / `target#hug` / `mutual#hug` 标主动 / 被动 / 互相；语法不保证百分百可靠，重要互动再用自然语言补一句。
- V5 上限 22 个角色；角色 prompt 也占 token，不要把每个角色写成小作文。
- 一旦存在 character prompt 框，竖线分隔写法会被禁用，不要混用。
- 多张 Character Reference 会混合成一个角色，不能给不同角色分角；分角色靠 Character Prompts。

## 4.5 混合写法（结构 > 单纯 tag）

V4.5 / V5 是混合型输入：tag 与自然语言句子同场生效。命名项用 tag 命中率最高；关系项（主体在画面哪一侧、留白在哪、手往哪举、道具在谁手里、谁挡住谁）tag 表里没有对应词，只堆 tag 等于没说，必须用句子写。V3 及以下对长句解析弱，句写法的收益只属于 V4.5 / V5。

| 写什么 | 用什么 | 例 |
|---|---|---|
| 角色名 / 作品 | tag | `phoebe (wuthering waves)` |
| 发型、瞳色、服装、饰品 | tag | `blonde very long hair, purple eyes, white sun hat` |
| 数量 | tag | `1girl, solo` / `1boy, solo`；不写 `adult` / `mature` 年龄 tag（成年身份靠外貌体型与设定承载） |
| 景别、机位 | tag | `upper body, from below, from side` |
| 主体在画面哪一侧、留白在哪 | 句子 | `The character stands on the right two thirds of the frame, and the left third is empty negative space.` |
| 手在做什么、道具在谁手里 | 句子 | `She raises one arm beside her head and holds a white ankle boot by its shaft at head height.` |
| 遮挡、穿插、谁在前谁在后 | 句子 | `Her raised forearm passes in front of the hat brim, not through it.` |
| 视线、头倾方向 | 句子 + tag | `her head tilts toward the right edge of the frame; looking at viewer` |
| 光、材质、风格、复杂度 | tag 为主，可补一句 | `rim light along her hair, soft backlight, high complexity` |

段落结构（段落之间空行，不要挤成一段）：

```text
[1 主体与身份 tag]
[2 一句或两句：构图 / 位置 / 动作 / 道具归属]
[3 神态：视线、头倾、眼睑、唇]
[4 光与质感 tag]
[5 风格与复杂度 tag]
Text: ...（只有图上要写字时才写，放最末）
```

- 句子写关系，tag 写名字：角色名不要塞进句子里（`a girl named Phoebe` 的命中率低于直接写 `phoebe (wuthering waves)`）。
- 一段只写一件事：构图一段、动作一段、神态一段。句子堆成一大段会稀释每一句的权重。
- 句子用现在时、主语明确（`She holds ...` / `The camera is ...`），不用从句套从句。
- 句子压不住参考图：要锁构图走 img2img 低强度重绘或 Precise Reference，不靠纯文本硬对抗。
- 留白要真的出现时，UC 不要开 Heavy——Heavy 自带 `negative space`，会把留白压掉。

## 5 权重与常用参数

### 5.1 权重与强调

- `{tag}` 每层约 ×1.05；`[tag]` 每层约 ÷1.05。叠两层比叠四层稳，四层以上容易压坏画面。
- 数值强调 `1.5::tag::` 必须用 `::` 闭合，否则权重会漏到后面的 tag。
- 负权重 `-1::tag::` / `-3::tag::` 用来精准移除默认服装、帽子、颜色倾向；比在 UC 写长串更干净。
- tag 顺序：主体、角色、构图放前；风格、光色、质量词放后。越靠前影响通常越大。
- 关系项不要用 tag 硬凑：`negative_space` / `arm_up` 单独写，等于没写位置和方向，必须补一句句子说明谁在画面哪侧、手往哪举。
- 不要用 SD 的 `(tag:1.2)` 语法；NovelAI 不按那个语义工作。
- prompt mixing `|`（`Prompt1|Prompt2 :0.3`）只对 V3 及以下有效；V4.5 / V5 不要用，写了不报错但不生效。

### 5.1.1 画师串（artist tag）

NovelAI 没有官方画师串语法专页；以下是社区原串 + 固定 seed 对照的实测口径，不是官方规则。

- 写法：`1.3::artist: kimishima ao::, artist: fuzichoco, 0.7::artist: kawacy::`；主导向给 1.1–1.4，只贡献技法的降到 0.5–0.8。
- 人数 3–4 人最稳；12–15 是极端。官方没有人数上限，也没有「超过 N 个互相抵消」的口径——别把社区说法当规则。
- 权重取 V4.5 的约一半；V5 的文本编码器对权重更敏感。
- 防分裂：`-5::artist collaboration::`，必要时再 `-1::multiple views::`。
- Danbooru 标签一律小写（V5 文本编码器大小写敏感）。
- 画师串放提示词最前（那里影响最大），同时关掉 Add Quality Tags 或给 `very aesthetic` 套 `[]`——质量桶会把画风洗回默认动画涂。
- ❌ `(name:1.2)` 是 SD 语法；❌ `artist:name::1.2::` 不成立。
- 数值强调 `1.5::tag::` 的 `::` 必须闭合，末尾空格一并带上；`artist:name::1.2::` 这种把数值写在闭合之后的写法不成立。

### 5.2 Guidance / Seed / Steps

- Guidance 4–5 更松、更绘画感；5–6 默认；6–7 更贴 tag、更锐；8+ 易过锐 / 过饱和 / 细节烧焦。
- 一次只调 `±0.2–0.5`；不要同时抬 Steps 和 Guidance。颜色过饱和 / 边缘发焦先降 Guidance，或开 Decrisper / Rescale。
- seed 固定不等于脸固定；跨图角色一致靠参考图 / 角色流程。
- 换分辨率、模型、sampler 后同一个 seed 不再是同一张图；复现记录要连分辨率 / sampler / steps / guidance 一起记。
- 批量出图每张有各自 seed；不要把 batch 里的一张当固定 seed 复用，除非记录了它的 seed。

### 5.3 图像比例

| 比例 | 推荐像素 | 用途 | 注意 |
|---|---|---|---|
| 1:1 | 1024×1024 | 头像、方图、商品图 | Opus 零 Anlas 最稳 |
| 2:3 | 832×1216（精确 832×1248） | 单人立绘、角色卡、手机壁纸 | 二次元最常用；留头脚空间 |
| 3:4 / 4:3 | 896×1152 / 1152×864（若 UI 提供） | 竖版卡片、横版插图 | 比 2:3 / 3:2 更方；主体别全塞中间 |
| 3:2 | 1216×832（精确 1248×832） | 横版场景、双人、环境叙事 | 横图容易空；用前景 / 背景层次补 |
| 16:9 | 1280×720 | 横版壁纸、视频封面 | 左右留安全区；文字不要贴边 |
| 9:16 | 720×1280 | 手机壁纸、竖屏封面 | 上下留安全区；人物别贴边 |
| 2:1 / 21:9 | 1536×768 / 1680×720 | 宽幅 banner、超宽场景 | 像素面积大，通常更贵；确认 UI 支持 |

- 比例是画布，不是构图；机位、景别、透视归 `creation-image-composition`。
- 超过 Normal 档更贵，且高分辨率建议 SMEA；不承诺 1024×1024 之外的比例也免费，以 UI 的 Anlas 提示为准。
- 先定比例，再写 `full body` / `cowboy shot` / `upper body`；竖图不要拉长人物，横图不要把东西全塞中间。

### 5.4 图上文字

文字渲染只在 V4 及以上可用；V5 Full / Curated 支持英日中及其他语言，V4 / V4.5 只支持英文。

```text
<base prompt 的其余内容>, text, english text
Text: 第一段文字

第二段文字
```

- `Text:` 必须放 base prompt 最末尾；后面不要再跟 tag、自然语言或质量词，否则可能被写进画面。
- 多段用空行分隔；输入框里用 `Shift+Enter` 换行，不要挤成一行。
- `text, english text` 是官方示例基础写法；中文 / 日文也先带 `text`，正文写原文。
- 文字放 base 最稳；放 character prompt 也能工作但可靠性低，重要文字优先 base。
- 短文字不出时先关 Quality Tags（带 `no text`）；长文字受影响较小，但也要检查。
- 长度上限含空格和换行：V5 Full 750、Curated 374、V4 / V4.5 118 字符；超长就拆图或删文案。
- V4 拼写不稳可全大写；V4.5 / V5 不需要。文案由 `creation-image-brief` 提供，本文件只负责编译。

### 5.5 透明背景

V5 原生支持 alpha transparency；常用写法 `transparent background`。这是输出能力，不是把背景画成白色。

- 主体要完整：`full body` / `standing` / 清楚轮廓；半身像也能透明，但边缘更容易缺。
- 不要加 `white background` / `simple background` / 地面阴影 / 环境雾；它们会把透明变成白底或灰底。
- 输出用 PNG（带 alpha）；JPEG 不支持透明，WebP 是否保留 alpha 以导出设置为准。
- 透明立绘不要用 Heavy UC 压 `negative space` / `blank page`；用 Light 或 No Default。
- 发丝、薄纱、半透明饰品容易出白边；先用纯色对比背景检查，再交付。

## 6 组合配方

| 目标 | 分支 | Quality | UC | Steps / Guidance | 其他 |
|---|---|---|---|---|---|
| 快速构图 | Full | Light | Light | 14–23 / 5 | Euler Ancestral；832×1216；单张；seed 随机 |
| 成品 anime-cel | Full / Curated | Standard | Light | 28 / 5.5 | Euler Ancestral；1024×1024 或 832×1216；锁 seed |
| 干净商用 | Curated | Standard | Heavy / Human Focus | 28 / 5.5 | 单张；需要纹理时把 Heavy 降回 Light |
| 风格实验 | Full | Off | No Default / Light | 23 / 5 | style tag 放最前；一次只改一个变量 |
| 多角色 | Full | Standard | Light | 28 / 5.5 | base 写数量；每人一个 Character Prompt；Custom 摆位 |
| IP 换装 | Full | Standard | Light | 28 / 5.5 | Character Reference；`Prefer` 关；默认服装抑制见 `novelai-v5-reference.md` §1.3 |
| 透明立绘 | Full | Standard | Light | 28 / 5.5 | `transparent background`；832×1216；单张 |
| 图上文字 | Full | Off | Light | 28 / 5.5 | 先关 `no text`；`text, english text`；`Text:` 最后 |
| 省 Opus 配额 | Full | Light | Light | 14 / 5 | Medium；1024×1024；单张；不用 PR |

### 6.1 三视图 / 设定图

```text
year 2026, by [画师名], character sheet, multiple views, front view, side view, back view,
concept art, white background, detailed material rendering
```

- `multiple views` 与 Heavy UC 冲突：Heavy 自带 `multiple views`，会把多视图压掉；设定图用 Light 或 No Default。
- `white background` 与 §5.5 透明背景互斥；要透明底就不要写白底。
- 复杂不规则分镜容易格子重叠、肢体跨框穿模；三视图比自由分镜稳。

### 6.2 漫画页 / 分镜

```text
manga page, 4koma, monochrome, screentone, speech bubble, multiple panels, traditional media
```

- 网点质感与手绘笔触好，4 格相对稳。
- Heavy UC 会压 `screentone` / `halftone`；漫画页用 Light 或 No Default。
- 复杂不规则分镜（斜格、跨格、破框）不稳；要严谨分镜走 `creation-image-manga` 或后期合成。

## 7 输出契约

```text
【Engine】NovelAI V5 / Full | Curated
【Prompt】base prompt + character prompts（数量 / 顺序 / 摆位）
【Quality】Add Quality Tags: Off | Light | Standard；是否重复手写
【Negative】Undesired Content: No Default | Light | Heavy | Human Focus | Furry Focus + 本镜风险
【Style】style tags / Prompt Chunks / Style Reference
【Background】正常 / `transparent background`（仅 V5）
【Text】Text: ... / 字符数 / Quality Tags 是否关闭（无文字写 none）
【Params】Steps / Prompt Guidance / Sampler / Resolution + Ratio / Seed / Batch / Effort
【Reference】Precise Reference 类型 + Strength + Prefer same outfit + 参考图数量
【Cost】是否落在 Opus 零 Anlas 条件；预计 Anlas 风险
```

## 8 自检

- [ ] 已判 Full / Curated，没有把 V4 / V4.5 规则套过来；token 预算没超。
- [ ] Quality 档明确，没有和手写质量词重复；要写字已处理 `no text`。
- [ ] UC 只选一个 preset；Heavy 没有误压颗粒 / 网点 / 多视图。
- [ ] 多角色：base 写数量，character prompt 不写数字；不超过 22；没有混用竖线。
- [ ] 涉及 PR / IP / Effort / Opus 时，已读 `novelai-v5-reference.md` 并按分册自检。
- [ ] 文字：`Text:` 在 base 最末尾；短文字关了 Quality Tags；长度没超 750 / 374。
- [ ] 透明：用了 `transparent background`；没有白底 / 地面阴影；UC 没开 Heavy 压留白。
- [ ] 参数写的是 Prompt Guidance，不是 CFG。
- [ ] 存在位置 / 遮挡 / 道具归属要求时，已用句子写清，而不是只堆 tag。
- [ ] 段落分层：身份 tag / 构图句 / 神态句 / 光与质感 / 风格，各成一段。

## 9 依据

- 模型 / 分支 / token：`https://docs.novelai.net/en/image/models/`
- Quality Tags：`https://docs.novelai.net/en/image/qualitytags/`
- Undesired Content：`https://docs.novelai.net/en/image/undesiredcontent/`
- 多角色：`https://docs.novelai.net/en/image/multiplecharacters`
- Steps & Prompt Guidance：`https://docs.novelai.net/en/image/stepsguidance/`
- Sampler：`https://docs.novelai.net/en/image/sampling`
- Prompt Chunks：`https://docs.novelai.net/en/image/promptchunks`
- 风格 tag：`https://docs.novelai.net/en/image/tutorial-artstyles`
- 文字渲染：`https://docs.novelai.net/en/image/textrendering`

## 10 TODO

内容层已完成；以下是需要账号实测 / UI 核对的项：

- [ ] Full / Curated 的 Standard vs Light vs Off 视觉对比。
- [ ] 风格 tag 组合实测（anime-cel、水彩、油画、漫画、复古、视觉小说 CG）。
- [ ] `quality-profiles.md` 的 V5 映射图对图验收。
- [ ] 文字渲染实测（位置、多语言、字号、换行、短文字关 Quality Tags）。
- [ ] IP / PR / 非 1024 计费实测见 `novelai-v5-reference.md §5`。