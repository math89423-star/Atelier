---
name: creation-image-prompt
description: prompt 组装 canonical，把已完成的画面语义编译成可直出的英文提示词，覆盖 8-block、双轨输出、Vague ban、Scene Bible、云端大场面母版、模型路由与分流、人体完整性/防崩坏与二次元立绘发散；具体模型的写法与参数归各 creation-model-* 技能。Atelier 默认 anime-cel 二次元平涂；当用户提供结构化画面描述、要求 prompt 设计或评审、点名 STEP 2、选模型或要写 Tsubaki.3 / NovelAI V5 / 本地 SDXL / Seedream / MiniMax H3 Image 的提示词，或需要参考图感知的提示词结构时使用。口语化 idea 或缺少主体、动作、场景、光线的输入先走 creation/creation-image-brief。
---

# Illustration Prompt（prompt 组装 canonical）

> 职责边界：8-block、双轨输出、风格头、Vague ban、tag 转译、MCP prompt 检索以本文件为准。口语化需求的理解、默认补全、待定项和画面语义卡归 `creation/creation-image-brief`，本文件接收已完成画面语义并编译为目标引擎提示词。**Atelier 默认 `anime-cel` 二次元平涂**；未指定画风时直接按默认写，不改写实/厚涂，也不先反问。人体完整性、肢体归属、手/脚检查与防崩坏修复归 `references/anatomy-integrity.md`；机位/构图/透视词表归 `creation-image-composition`，只引用不重定；SVG 图层归 `creation-image-svg`；整页漫画版面归 `creation-image-manga`；Scene Bible 只写 prompt 措辞，空间覆盖表归 composition。项目方向/画风矩阵/跨图一致性/后期/透明立绘分别走 `creation-image-art` / `creation-image-style` / `creation-image-consistency` / `creation-image-editing` / `creation-image-standee`。五个模型技能与二次元发散是分支：见 `references/models/production-models.md` 与 `references/anime-divergence.md`。

## 激活条件

| IF | THEN |
| --- | --- |
| 用户提供口语化 idea、模糊中文创意，或缺少主体/动作/场景/光线 | 先走 `creation/creation-image-brief`，完成画面语义后再回本文件 |
| 用户提供结构化画面描述或 `creation-image-brief` 场景卡 | 按「8-block」编译出稿 |
| 用户说 STEP 2 | 按「8-block」出稿，并查 `creation-image-composition` |
| 任务是 prompt 设计、发散、评审 | 按本文件执行，不生成图片 |
| 用户还在 STEP 1（母题/身份/配色/选型） | 先走 `creation-character-design`，再回本文件 |
| 要定机位词、景别、透视 | 查 `creation-image-composition`，不在此重定 |
| 用户没指定画风 / 只要二次元 | 直接按 `anime-cel` 默认写，不读 `creation-image-style`、不反问 |
| 目标引擎是 Tsubaki.3 / NovelAI V5 / 本地 SDXL 系 / Seedream / MiniMax H3 Image | 读 `references/models/production-models.md` 选模型，再进对应 `skills/creation/creation-model-<名>/SKILL.md` |
| 要写某个模型的具体提示词、参数、参考图通道 | 不用本文件，直接进对应 `creation-model-*` 技能 |
| 画面出现可见人体、手、脚、双人接触、复杂姿势、低机位全身或动作镜 | 先读 `references/anatomy-integrity.md`，过「四个预算」与「风险矩阵」，再写 prompt |
| 要做二次元立绘、动态壁纸母图或主视觉发散 | 读 `references/anime-divergence.md`；基础 8-block 仍按本文件 |
| 用户要写整页漫画 | 走 `creation/creation-image-manga` |
| 用户要做项目级视觉方向 / 画风矩阵 / 跨图一致性 | 分别走 `creation/creation-image-art` / `creation/creation-image-style` / `creation/creation-image-consistency`；本文件只做单图 prompt |
| 用户要做生成后修图 / 透明立绘 | 走 `creation/creation-image-editing` / `creation/creation-image-standee`；本文件不写后期流程 |

## 硬规则（IF → THEN）

| IF | THEN |
| --- | --- |
| 写任何 prompt | 按八段顺序（`8-block`）：subject → appearance → outfit → pose-expression → scene → camera → light-color → quality |
| 写主体 | 从 `creation-character-identity` 取 `subject_tag`；成年角色单人优先 `1girl, solo` / `1boy, solo`，男女双人 `1girl, 1boy`（不用 solo）；其他主体按 tag，不固定 `1girl`；有 IP 角色时 IP 两段式 tag 放最前 |
| 写 IP 角色 | 一律两段式写全“作品＋角色”：tag 轨 `character_name_(series_name)`（如 `cyrene_(honkai:_star_rail)`），prose 轨 `<角色名> from <作品英文名>`（如 `Cyrene from Honkai: Star Rail`）；禁只写角色名、禁只写作品名、禁音译凑 tag |
| 未指定画风 | 默认 `anime-cel` 二次元平涂；风格头写 `anime, cel shading, clean lineart`，不自行改写实/厚涂，不先反问 |
| 用户明确换风格 | 只按 `creation-image-style` 的 1 主 + 最多 1 辅执行；不把主风格改成写实 |
| 写年龄感 | 用明确词，禁歧义词 |
| 写场景 | 只写 setting + 关键道具；STEP 3 细节不进 STEP 1；STEP 2 只写透视代理（粘土角 + 眼平线 + 接触阴影），不写材质/道具/光 |
| 给参考图 | 一行写清借什么（身份/服装/姿态）、不借什么（背景/构图） |
| 参考图冲突 | 明确指出，禁静默混合 |
| 图上文字 | 默认无字，用户明确要求才写 |
| 中文词或拼写没把握 | 先 `booru-pictag-get.autocomplete_tags` 转标准 tag，再用下划线形态构建 |
| 多词 tag | 用下划线（`blue_hair`）；booru 检索是 tag-AND，优先一个强 tag，不堆叠 |
| 写自然语言 prompt（仅自然语言轨） | 具体物理量 > 形容词；`f/1.8` 比「梦幻虚化」稳。tag 轨不写光圈与焦段 |
| 写浅景深（按轨分写） | 自然语言轨四件事写全：焦段 + 光圈 + 对焦点 + 主体背景距离；tag 轨只写 `depth of field` / `blurry background` / `bokeh` |
| 写相机块 | 四行贴末尾：`Camera / Focus / Distance / Composition` |
| 写光影 | 三要素一次写全：方向 + 光比 + 色温 |
| 主色偏暖 | 反射/阴影塞一抹反色 |
| 写质感词 | ≤3 个（`film grain / chromatic aberration / dust motes`），多了互相打架 |
| 写风格锚 | 最前；主体次之；机位与光在中后段；重要词不埋尾巴 |
| 留白 | 必须带位置：`negative space on the upper third for text` |
| 要器材感（仅自然语言轨） | 用具体器材字符串：`shot on Sony A7R V, 35mm f/1.4, Fujifilm Classic Negative film simulation`；tag 轨写不出来，写了等于无效词 |
| 写摄影/镜头/影调词 | 先分轨。自然语言轨（Tsubaki.3 / Seedream / 云端）吃 `35mm`、`f/1.8`、`backlighting`、`rim light`、影调分析；tag 轨（SDXL）只写 booru 有锚的等效词：`depth of field` / `blurry background` / `bokeh` / `backlighting` / `rim lighting` / `lens flare` / `light rays` / `matte` / `glossy`；NovelAI 是混合轨，句子可用但器材词同样无锚。禁照抄 `35mm`、`f/1.8`、`middle values`、`blown out`、`hard specular against ...`——无锚无效，堆多还会把画面推向半写实 |
| 写 NovelAI prompt | 混合型输入：命名项（角色名 / 服装 / 发型 / 瞳色）用 tag，关系项（主体在画面哪侧、留白在哪、手往哪举、道具在谁手上、谁挡住谁）必须用句子；结构细则读 `skills/creation/creation-model-novelai-v5/references/novelai-v5-handbook.md §4.5` |
| 写 negative | 每镜现配，只点名本镜真实风险；禁通用长单 |
| 正文已写明的风险 | 不重复进 negative（正负同词正文赢） |
| 目标模型无 negative 栏（按对应家族文档确认） | 不写 negative，不填“有框就填” |
| 写任何可见人体 | 先填 `anatomy-integrity` 五行账本：人数 / 左右肢体职责 / 手脚状态 / 重心与接触点 / 裁切边界 |
| 手或脚在画面内 | 写清数量、左右归属和指/趾状态；不写 `perfect anatomy` 这类空词代替结构 |
| 双人接触 | 写每人肢体归属 + 唯一主接触点；接触点超过一个先降级为前后站位或剪影 |
| 低机位 + 广角 + 全身 + 动作 | 四项不得同时拉满；先降一项，再谈透视张力 |
| 单图内写同一件衣物（袜 / 丝袜 / 手套 / 袖套 / 鞋） | 只许一个状态：穿着、脱下、半挂在某处，三选一；禁同时写「穿」与「裸」 |
| 写一只穿一只赤的不对称 | 点名左右脚/手，并各自给物理事实；禁只写 `one sock, the other bare` 就接复数 `bare soles` |
| 写贴身织物 | 给布料结构：罗纹 / 松紧口压痕 / 布边投影 / 脚跟补片 / 脚趾接缝 / 堆叠褶皱的边界；禁只给颜色与花纹 |
| 出稿前 | 过「避雷速查」与「自检」两节 |

## 八段画面描述顺序（项目内简称 `8-block`）

> 本文件是 `8-block` 的定义处：按 `subject → appearance → outfit → pose-expression → scene → camera → light-color → quality` 八段组织。各引擎家族文件只引用这个顺序，不另造第二套通用顺序；Tsubaki.3 的五槽、NovelAI 的混合轨（tag 锚命名项 + 句子写关系项）、SDXL 的 checkpoint 方言都是家族内翻译。

1. `subject`：谁 + 数量（从 `creation-character-identity` 取 `subject_tag`；成年角色单人优先 `1girl, solo` / `1boy, solo`，男女双人 `1girl, 1boy`；其他主体按 tag；**不写 `adult` / `mature` 年龄 tag**，也不写 `adult woman` / `mature female` 这类用性别名词撑身份的写法；成年身份靠外貌体型与设定承载）+ IP 两段式身份（`character_name_(series_name)` / `<角色名> from <作品英文名>`）+ 年龄感（靠外貌与设定，不用歧义词）。
2. `appearance`：发、眼、脸、体型、固定特征（ahoge、猫耳、配饰）。
3. `outfit`：上/下/袜/鞋 + 面料词。
4. `pose-expression`：姿态 + 视线 + 表情，三者互相一致。
5. `scene`：setting + 关键道具（STEP 3 细节不进）。
6. `camera`：景别、角度、镜头感（`close-up`、`3/4 view`、`low angle`）。
7. `light-color`：光源 + 2-3 主色 + 1 点缀色。
8. `quality`：**默认二次元**用 `score_9, score_8_up, source_anime, masterpiece, best quality`；只有用户明确要写实/厚涂时才用 `masterpiece, ultra detailed, 4k` + 镜头/胶片词，不两套混写。

## 参考图规则

| IF | THEN |
| --- | --- |
| 有参考图/角色 | 一行写「借：身份/服装/姿态；不借：背景/构图」 |
| 多张参考图互相冲突 | 指出冲突点，不做静默融合 |
| 用户没要求图上文字 | 默认无字 |

## MCP routing（只管 prompt tag 检索）

| IF | THEN |
| --- | --- |
| 中文词或拼写不确定 | `booru-pictag-get.autocomplete_tags` → 用 canonical `underscore_tags` 构建 |
| 问「角色 X 长什么样 / 有哪些服装变体」 | `booru-pictag-get.danbooru_get_character_profile`（traits + wiki + implications） |
| 要现成的 Pony/Illustrious 范例 prompt | `booru-pictag-get.search_prompts` 或 `civitai.search_images`（withMeta=true 给 prompt + negative + sampler + steps + CFG + seed） |
| 多词 tag | 用下划线；booru 是 tag-AND，优先一个强 tag |

## 部位构图（本地 Illustrious 实战）

| IF | THEN |
| --- | --- |
| 定构图 | 用景别 tag 裁框：`head-and-shoulders portrait`（大头）/ `waist-up portrait`（腰上）/ `lower body focus, thighs to shoes in frame`（下半身）/ `full body`（全身）/ `close-up` + 部位（瞳孔/手/鞋特写） |
| 画面不包含某部位 | 不写该部位 tag；下半身只写 `skirt hem visible at top of frame`，不写脸/发；上半身不写腿/鞋 |
| 防裁切（按景别选） | `entire head in frame with margin above hair` + negative `cropped head, cropped chin`；下半身 negative 加 `cropped feet`；转面加 `clean background no borders` 防胶片条伪影 |
| 材质要压住模型偏好 | 正负双压：正面 `matte, fully opaque, no sheen, no shine` + negative `glossy, sheen, shiny, oily highlights, skin visible through tights`，只压单边压不住 |
| 配分辨率 | 大头/腰上/下半身 `1024x1280` batch 2-4；全身转面 `1536x1024` batch 2 |
| 款式板/细节单 | 进 `breakdown/`，不进人物包 Master |

## 双轨输出（本项目标配）

| 轨道 | 形态 | 适用 |
| --- | --- | --- |
| 词表版 | tag 串联，短、硬、可扫 | 本地 Pony/Illustrious 草稿与 Anima 混写 |
| 自然语言版 | 成品段落，写清相机在哪、看到什么 | 云端 Grok/GPT 与写实系 |

- IF 双轨同时交付 THEN 两版信息量对等，不许一详一略；中英双版结构顺序一致。

## 高级写作技法（逐条过）

| IF | THEN |
| --- | --- |
| 想表达虚化/质感（仅自然语言轨） | 具体数字 > 形容词；浅景深写全焦段 + 光圈 + 对焦点 + 距离；tag 轨换 `depth of field` / `bokeh` |
| 写相机 | 末尾四行 `Camera / Focus / Distance / Composition` |
| 写光 | 方向 + 光比 + 色温写全 |
| 主色暖 | 反色塞进反射/阴影 |
| 用修饰词 | ≤3 个，多了互相打架 |
| 用 Vague 词 | 删，换具体物理量（对照表见下） |
| 定风格头 | 用设定级头，不用 `2D tv anime screencap` |
| 排词序 | 风格锚最前，主体次之，机位与光中后段 |
| 要留白 | 写位置 |
| 要器材感（仅自然语言轨） | 写具体机身/镜头/胶片模拟；tag 轨不写 |
| 抽检形容词 | 随机抽 3 个，形不成画面的删 |
| 核对主焦点 | 从成稿回读第一眼看谁、在做什么；无主次的装饰降为背景，不另造焦点 |
| 写服装与布景 | 只描述本景别可见的剪裁、层叠和材质；有空间层次时用可见遮挡和相对位置区分前、中、后景 |
| 写多光源 | 说明谁是主光、谁是环境光，反光来自哪个可见表面；核对阴影方向与主光位置一致 |

Vague ban 表（自然语言正文禁用）：`cinematic / epic / masterpiece / stunning / spectacular / perfect / premium / 4K / 8K / HD / high quality / texture-rich`。
- 替换示例：`史诗感`→`IMAX + 35mm f/4 + 低饱和灰蓝`；`精致`→`film grain + 金属拉丝 + 布面纹`。
- 豁免：Pony/Illustrious tag 串里的 `score_9, masterpiece, best quality` 是模型方言功能词，不在 ban 列。

风格头分级：`2D tv anime screencap` 声明低码流截帧，模型会往压缩画质走。漫剧统一用 `high-quality 2D anime illustration, anime key visual, official anime art, cel-shaded anime` + 平涂/两级阴影/干净线稿；质量尾只用具体词（`sharp lineart, highly detailed background, film grain`）。

## 避雷速查（出稿前 30 秒）

| IF | THEN |
| --- | --- |
| 机位词打架（`from above` + `eye-level`） | 删到只剩一个 |
| 景别冲突（`close-up` + `full body`） | 删到只剩一个 |
| 同义三连（high angle + from above + bird's eye） | 删到只剩一个 |
| 写 negative | 只点名本镜真实风险（`no plastic, no rubber soles, no wristwatch, no printed logos`）；禁通用长单，长单会稀释并召唤所禁之物 |
| 模型无 negative 栏 | 不写 negative |
| 构图词不带留白内容 | 补留白位置 |
| negative 与正向打架 | 删掉混进要的概念的负词 |
| 正向内部打架（`her bare soles` 与 `a sock bunched around her right ankle` 同时存在） | 模型不报错，会折中成「袜子画在皮肤上」；删到只剩一个衣物状态 |
| 贴身织物只有颜色没有结构 | 补布边投影 + 松紧口压痕 + 拼接缝；negative 加 `painted-on socks, body paint, tattoo` |
| 参考图上的花纹是角色标志（星纹 / 条纹 / 徽记） | 花纹优先落到皮肤上：明确花纹只属于还在身上的那件衣物，或把花纹转移到脱下的衣物道具上 |
| 垫图句不锁机位 | 补 `same camera angle and composition as the reference` |
| 双人 | 写左右与朝向，防越轴 |
| 远景却要求眼部细节 | 按景别分配描述预算 |
| `tilt` 当 `dutch` 用 | 改对词 |

## 自然语言描述法（云端成品段落）

四步公式：①机位（相机在哪、怎么转）→ ②主体（谁、在干嘛、朝哪）→ ③构图（怎么框、留白在哪）→ ④光/氛围一句收尾。

同一机位五种说法：直述式（`Shot from above at about thirty degrees`）/ 视角代入式（`We look down on her`）/ 相对描述式（`well above her eye level`）/ 情绪先行式（`a heavy, off-balance look-down`）/ 指令·垫图式（`same high angle ... identical to the reference`）。

| IF | THEN |
| --- | --- |
| 目标 Pony/Illustrious | tag 串联 |
| 目标 Anima | tag + NL 混写 |
| 目标云端 Grok/GPT/写实系 | 自然语言优先 |
| 本项目出稿 | 本地草稿用词表版，云端成品用自然语言版，中英双版对照验证 |
| 成品段落要活 | 动词换名词（`mid-stride` 而非 `standing`）+ 加残响层（`still swaying, steam rising`）+ 情绪写行为（`tearing up but smiling` > `sad`） |

## 场景 Bible 提示词写法

| IF | THEN |
| --- | --- |
| 写母版 prompt（空场景） | 风格锚 + 空间结构句（房间类型/开间/门窗位置机位系双述）+ 固定家具清单（≤5 件，逐件方位）+ 光源时间（方向+色温+时间点）+ 透视（灭点/眼位线可读）+ 质量尾 |
| 母版里出现人物词 | 判废（`1girl/boy/man` 一律不许） |
| 写机位派生 | 首句继承母版：`same chapel interior as the scene master, identical door window benches positions, keep layout fully consistent` + 本机位四要素一句 + 本镜可见物一句；其余不复述 |
| 派生改动超过一处 | 拆成两步，当作新机位 |
| 写人物入场 | 用锚点相对关系（`kneeling left of the altar, facing the statue on the image-right`），不写绝对坐标；比例双写（人物占比 + 人景比例） |
| 用 `between` | 禁用（双关）；改 `past` / `beyond` / `flanked by` 单义动词，位置纵向 + 横向 + 距离三重锁 |
| 人景同框 | 相对比例句是唯一标尺（`her kneeling height is one-third of the statue's visible height, the statue towers at least three times her size`）；绝对比例只作辅助，缺相对句判废 |
| 量真实身高 | 用同深度已知高度家具（凳/桌/门）当尺子，不用神像这类未知高度物；写法 `her kneeling height equals about 1.2 times the back height of the nearest bench at the same depth` |
| 母版验收 | 神像可见高 ÷ 同深度凳背高 × 0.9 米 = 真实高度；倍数与故事不符就重出母版，不带错进派生 |
| 机位间一致性 | 每张带 `same space as <cam-X>, shared layout, only framing differs` |
| 临场发明机位词 | 先补 Bible 机位图；一次派生只动 Frame，Blocking 一字不动 |

## 云端大场面 background-master

| IF | THEN |
| --- | --- |
| 云端出教堂/街景/大殿母版 | 按三家收敛顺序：`Goal/Canvas → Scene → Subject → Light/Camera → Finish → Constraints`，30-100 词，前半放最重要，虚词禁入 |
| 写母版五件 | 用途+画幅（`16:9 for establishing, leave empty space on X for text`）+ 空间结构 + 家具 ≤5 逐件方位 + 从近到远一句 + 光源时间 + 透视可读 |
| 母版出现人物词/氛围堆砌 | 判不合格 |
| 换背景/入人物 | 必带 `match perspective, shadow direction, color temperature` + `change only X, keep everything else identical`，每轮重复 preserve 清单 |
| 多图编号 | 写清：`Image 1: shape, Image 2: light only, do not copy objects from Image 2` |
| Mage Grok | 最多 3 张，无 seed，靠文字锁构图 |
| 验收 | 同深度家具量非常物（高 ÷ 凳背高 × 0.9 米），倍数不符重出 |

## 质量尾（引擎族）

> 详细质量 profile 见 `references/models/quality-profiles.md`；这里只留速查，不替代各家族文件。

| 引擎族 | 规则 |
| --- | --- |
| NovelAI V5 | 质量尾由 `Add Quality Tags` 档位决定：Standard = `very aesthetic, masterpiece, no text`；Light = `very aesthetic, amazing quality, no text`；复杂度另加 `high complexity`；保留 `depthness` / `location`；已追加的不重复；权重 `1.3::tag::`，无位置衰减 |
| PixAI Tsubaki.3 | 质量段写本镜可见的线条、上色和材质特征。按 `skills/creation/creation-model-tsubaki3/references/tsubaki3-handbook.md` §0.1 从收藏夹选风格 Recipe、配色板并定 Helper 状态；LoRA 由操作者自挂。 |
| 本地 SDXL 系 | 按 checkpoint 子家族取质量词；Pony/Illustrious/Anima 不互相硬套；TODO 补实测 profile |
| Seedream / MiniMax H3 Image | TODO：确认引擎族后补 |

## 按需知识（先读再写）

| IF 出现信号 | THEN 读 |
| --- | --- |
| 要选/写五个模型技能的提示词 | `references/models/production-models.md`；再按家族读 `skills/creation/creation-model-tsubaki3/references/tsubaki3-handbook.md`、`skills/creation/creation-model-novelai-v5/references/novelai-v5-handbook.md`、`skills/creation/creation-model-sdxl-local/references/sdxl-local-handbook.md`、`skills/creation/creation-model-seedream/SKILL.md`、`skills/creation/creation-model-h3-image/SKILL.md` |
| 要写 NovelAI V5 的 PR / IP 换装 / Effort / Opus 成本 | 读 `skills/creation/creation-model-novelai-v5/references/novelai-v5-reference.md` |
| 要定画质目标 / 引擎质量词 | `references/models/quality-profiles.md` |
| 要做 IP 角色换装防污染 | `references/models/ip-anti-bleed.md` |
| 要做二次元立绘、动态壁纸母图或主视觉发散 | `references/anime-divergence.md` |
| 要画可见人体、手、脚、双人接触、复杂姿势、低机位全身或动作镜 | `references/anatomy-integrity.md` |
| 要写整页漫画 | `creation/creation-image-manga` |
| 要定机位/景别/透视 | `creation-image-composition` |

## 执行流程

1. 读角色三锚、服装、参考图与用途，定机位/景别/构图。
2. 按 8-block 顺序组装：先主体与构图，再补光、材质、风格。
3. 需要 tag 检索时走 MCP；不跨库、不造词。
4. 双轨输出：Danbooru tag 矩阵 + 自然语言段。
5. 过「避雷速查」与 `## 自检` 后交付。

## 输出格式

每个方向先给交付块，再给 prompt 本体：

```text
【Prompt Pack】
engine: <Tsubaki.3 / NovelAI V5 / SDXL / Seedream / MiniMax H3 Image>
branch: <Standard / Flash / Full / Curated / 子家族>
quality_profile: <来自 quality-profiles.md>
reference_policy: <借什么 / 不借什么>
risk: <最可能崩坏的点>
```

- 每个方向一条结构化英文 prompt，独立代码块。
- 首行标 `Engine Family / Branch`（如 `Tsubaki.3 / Standard`、`NovelAI V5 / Full`、`SDXL / Illustrious`）。
- 画质目标与质量 profile 来自 `references/models/quality-profiles.md`，不即兴写质量词。
- IP 换装时标 `Anti-Bleed` 策略层级；无 IP 时省略。
- 可选给 kebab-case 文件名建议。
- Tsubaki.3 按 `skills/creation/creation-model-tsubaki3/references/tsubaki3-handbook.md` §0.2 交付配置单，`raw_prompt` 填五槽自然语言成稿。单独要求提示词时只交付成稿。

## 自检

- [ ] 8-block 顺序齐全
- [ ] 参考图借/不借已写明
- [ ] 机位/景别无打架
- [ ] 有可见人体时，五行人体账本齐全：人数 / 左右肢体 / 手脚状态 / 重心接触 / 裁切边界
- [ ] 手或脚在画面内时，数量、左右归属、指/趾状态已写清
- [ ] 双人接触只有一个主接触点，肢体归属能一句话说清
- [ ] 高风险镜头已降复杂度：未同时拉满低机位 + 广角 + 全身 + 动作
- [ ] 裁切未切头、下巴、腕、肘、膝、踝、脚
- [ ] 正向无内部矛盾：同一件衣物只有一个状态，左右不对称已点名
- [ ] 贴身织物已给布料结构（布边 + 压痕 + 接缝），不是只给颜色与花纹
- [ ] 体液 / 湿痕落点 ≤2 处，末梢有触物点，不悬空
- [ ] Vague 词零命中
- [ ] negative 短且只点名本镜风险
- [ ] 目标模型有/无 negative 栏已确认
- [ ] 双轨信息量对等
- [ ] 摄影/器材/影调词已按轨道改写：tag 轨没有照抄 `35mm` / `f/1.8` / `middle values` 一类无锚词
- [ ] 用户没指定画风时，风格头仍是 `anime-cel`（anime / cel shading / clean lineart）
- [ ] 主体 tag 来自 `creation-character-identity`，没有在男性/非二元/非人类等不适用的主体上写死 `1girl`
- [ ] 有 IP 角色时已写两段式（tag 轨 `character_name_(series_name)` / prose 轨 `<角色名> from <作品英文名>`），不是只有角色名或只有作品名
- [ ] 质量尾符合目标引擎，且没有把二次元与写实两套混写
- [ ] 引擎族与分支已确认：Tsubaki.3 Standard/Flash、NovelAI V5 Full/Curated、SDXL 子家族
- [ ] 质量 profile 来自对应家族，没有跨引擎复制质量词
- [ ] IP 换装已走 `ip-anti-bleed.md`，negative 没有压到新服装目标词
- [ ] 留白带位置

## 反模式

- IF 用户没指定画风，却把风格头写成 painterly / semi-real / 3D THEN 判不合格：回到 `anime-cel`。
- IF 男性/非二元/非人类/多人也一律写 `1girl, solo` THEN 判不合格：回 `creation-character-identity` 取 `subject_tag`。
- IF IP 角色只写角色名（`cyrene`）或只写作品名（`honkai star rail`）THEN 判不合格：补两段式；未验证来源就先标 `unresolved`。
- IF 写 `cinematic / masterpiece / 8k` 撑自然语言画面 THEN 判不合格：换具体物理量。
- IF 把自然语言轨的摄影从句照抄进 tag 轨 THEN 判不合格：换 booru 锚定等效词；无锚词无效，堆起来还会把画面推向半写实。
- IF negative 写成通用长单 THEN 判不合格：只留本镜真实风险。
- IF 只写 `perfect anatomy` / `beautiful hands` 而不写左右手、数量、动作、接触点 THEN 判不合格：补人体账本。
- IF 手在画面里却只写“手很好”而不写哪只手、在哪、做什么 THEN 判不合格：补手部职责。
- IF 双人拥抱/背负/叠坐不写唯一接触点 THEN 判不合格：先改前后站位或只留一个接触点。
- IF 低机位 + 广角 + 全身 + 动作四项拉满 THEN 判 P1：先降一项再重写。
- IF 参考图说「参考这张」不写借什么 THEN 判不合格：补借/不借。
- IF 一条画面里同一件衣物同时写了「穿」与「裸」 THEN 判不合格：模型会折中成皮肤图案，删到只剩一个状态。
- IF 贴身材质只写颜色与花纹 THEN 判不合格：补布边投影、松紧口压痕、拼接缝，并 negative `painted-on socks, body paint, tattoo`。
- IF 机位词自造 THEN 判不合格：查 `creation-image-composition`。
- IF 母版 prompt 里出现人物词 THEN 判废。
- IF 人景比例只写绝对值 THEN 判废：补相对比例句。
- IF 把 NovelAI / Tsubaki.3 / SDXL 的质量词跨家族硬套 THEN 判不合格：按 `quality-profiles.md` 取对应 profile。
- IF Tsubaki.3 Flash 直接当最终稿 THEN 判不合格：重点图回 Standard，Flash 只作草稿。
- IF IP 换装只写“角色名 + 新衣服”，不拆生物特征与默认服装 THEN 判不合格：走 `ip-anti-bleed.md`。
- IF 默认服装 negative 压到新服装目标词 THEN 判不合格：只压具体默认件，不用上位词。

## 本机口径（主人当面定，覆盖上文默认）

> 这一节是这台机器上的既定要求，不是建议。与上文默认冲突时，以本节为准。

### T0 商用级画质档（默认）

默认 T0：Pixiv 单图那档精度。T1（番剧平涂）只在明确要番剧截帧感时使用；两档风格词互斥，混写会被拽回 T1——「不够精细」的第一因通常是档位选错，不是细节写少了。

| IF | THEN |
| --- | --- |
| 出单图成品 | **T0**：风格头用官方可核词 `official art, game cg, painterly` + `high contrast` + `year 2025`，细节交给特效词与负权重，不靠形容词 |
| 要番剧截帧、漫剧分镜 | **T1**：`anime key visual, cel shaded anime` + 平涂／两级阴影／干净线稿；不得用于单图成品 |
| 写 T0 风格头 | 禁 `cel shading` / `flat colours` / `thick lineart` / `clean lineart` / `anime screencap` / `2D tv anime`——这些在语料里全是低精度触发器 |
| 写 T0 光影 | 只用实存特效词：`backlighting` / `sidelighting` / `light rays` / `sunbeam` / `spotlight` / `window light` / `bloom` / `lens flare` / `bokeh` / `depth of field` / `diffraction spikes`；阴影深度用 `depthness`（NovelAI V5 专有） |
| 写 T0 服装段 | 每件至少一个可画的物理事实：面料、褶的走向与压痕、金属件、缝线、纽扣、袖口卷起的厚度；只写款式名判不合格 |
| 判断「画面太素」 | 依次查三处：前景是否空、光是否有质感、背景是否只有一面墙；不靠加质量词解决 |

### 交付格式（F08）

```
IF   把提示词交给主人
THEN ✅ 整段放进 ``` 代码块（他那边能一键复制）
     ✅ 末尾只加一条「图像分辨率比例建议」：尺寸 + 比例 + 一句理由
     ❌ 不写机位／表情三块／不该出现那三行自检
```

### 四条实战铁律

1. **亮度抢焦。** 画面里最亮的东西一定抢焦点；主体要看向某处，那条路径上不能有更亮的物体。
2. **视线必须给落点。** `not looking at anything` 等于没写，默认值是看镜头；必须写"看哪里"并配负面 `looking at viewer, eye contact`。
3. **裁切边界用肯定句。** `legs not visible` 拦不住；改成 `the frame ends at her waist, nothing below her waist is shown`。
4. **名词要能画出形状。** `doorway` 会被画成窗；写成 `an open door with a white door frame, the corridor beyond it pitch dark` 才画对。

同源两条：情绪类图景别下限收到腰上；部位不许计数（用 `curled toes` 这类状态词）。
