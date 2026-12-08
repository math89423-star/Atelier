---
name: creation-model-seedream
description: Doubao-Seedream-5.5（火山引擎）提示词写法与参数。当用户点名 Seedream、Seedream 5.5、豆包生图、火山引擎出图，或要写/改 Seedream 提示词、处理参考图与图生图、做原生透明底 RGBA、图层拆分、多轮连续编辑时使用。画面语义与 8-block 结构归 creation-image-prompt；本技能只管这个引擎的写法与参数。
---

# creation-model-seedream · Seedream 5.5 写法与参数

> 职责边界：只负责 Doubao-Seedream-5.5 的提示词写法、参数取值、参考图与图层拆分机制。画面语义、8-block 顺序、双轨输出、Vague ban 归 `skills/creation/creation-image-prompt/SKILL.md`；人体完整性归 `skills/creation/creation-image-prompt/references/anatomy-integrity.md`；画质目标映射归 `skills/creation/creation-image-prompt/references/models/quality-profiles.md`；IP 换装防污染归 `skills/creation/creation-image-prompt/references/models/ip-anti-bleed.md`；通道与账单归 `skills/creation/creation-nai-tsubaki/SKILL.md`。

**这个引擎是自然语言轨，没有 negative prompt。** 写 tag 串或想靠反向提示词排除内容，在这里无效。

## 激活条件

| IF（触发信号） | THEN（路由） |
|---|---|
| 用户点名 Seedream / Seedream 5.5 / 豆包生图 / 火山引擎出图 | 用本技能的写法与参数表 |
| 要写或改 Seedream 提示词、审 Seedream prompt | 按「硬规则」写，交付前跑自检 |
| 要挂参考图、图生图、多图融合 | 读「参考图」节；多图必须明确每张图的作用 |
| 要透明底贴纸、图标、商品素材 | 读「原生 RGBA」节 |
| 要把一张图拆成可编辑图层 | 读「图层拆分」节 |
| 要对同一张图连续改多轮 | 读「多轮编辑」节 |
| 用户点名 NovelAI V5 / Tsubaki.3 / 本地 SDXL / MiniMax H3 Image | 不用本技能，走对应模型技能 |
| 用户没点名引擎，只给画面需求 | 先走 `skills/creation/creation-image-brief/SKILL.md` 定 brief，再由 `creation-image-prompt` 选引擎 |

## 硬规则（IF → THEN）

### 提示词写法

- IF 写文生图提示词 THEN 用**连贯自然语言**写「主体 + 行为 + 环境」，美学元素（风格、色彩、光影、构图）用自然语言或短语补充。
- IF 提示词写成逗号分隔的 tag 串 THEN 判不合格：Seedream 不吃 tag 串，改写成完整句子。
- IF 提示词中文超过 300 字或英文超过 600 词 THEN 精简：字数过多信息会分散，模型可能忽略细节只关注重点，导致画面缺失元素。
- IF 要生成画面内文字 THEN 把文字内容放进**双引号**：`生成一张海报，标题为 "Seedream 5.5"`。
- IF 有明确应用场景 THEN 在提示词里写明用途与类型：`用于 PPT 封面背景`、`手机壁纸`、`游戏公司 logo`。
- IF 用到摄影或美术专业词 THEN 用**词源语言**（英文）：写 `Macro lens shot`、`Grain`，不写「微距镜头」「颗粒感」。
- IF 要指定画风 THEN 用精准风格词或给风格参考图：`莫奈油画风格`、`儿童绘本`；不给风格时由项目默认画风决定。

### 编辑类提示词

- IF 写编辑/改图提示词 THEN 按公式写：**变化动作 + 变化对象 + 变化特征**。
  - 变化动作：移除 / 添加 / 替换 / 参考
  - 变化对象：主体 / 背景 / 光影 / 色彩
  - 变化特征：明亮 / 粗糙 / 雨天背景 等
  - 例：`将骑士的头盔变为金色`
- IF 希望除改动外其余不变 THEN 在提示词里**明确写出要保持的部分**：`让图中最高的那只熊猫穿上粉色的京剧服饰并戴上头饰，并保持动作不变。`
- IF 提示词里出现「它」「这个」等指代模糊的代词 THEN 改成具体对象描述。
- IF 挂多张参考图 THEN 明确指出每张图要参考什么：`将图1中的角色放入图2的背景中，参考图3的风格进行生成`。

### 参数

- IF 设置 `model` THEN 用 Model ID `doubao-seedream-5-5-261028`，或推理接入点 ID（`ep-...`）。
- IF 设置输出尺寸 THEN **二选一不可混用**：
  - 方式 1（推荐）：`size` 传档位 `1K` / `1.5K` / `2K`（默认 `2K`），同时在 prompt 里用自然语言描述宽高比或用途，由模型判断实际像素。
  - 方式 2：`size` 传 `宽x高`，总像素需在 `[1280x720 (921600), 2880x2880 (8294400)]`，宽高比在 `[1/16, 16]`，两者必须同时满足。`512x512` 无效（总像素低于下限）。
- IF 要透明底 THEN 设 `background: transparent`，且 `output_format` 必须为 `png`；`jpeg` + `transparent` 会报错。
- IF 不确定背景类型 THEN 用 `background: auto`（默认），由模型按提示词与输出格式判断。
- IF 要去掉右下角「AI 生成」水印 THEN 显式设 `watermark: false`（默认 `true`）。
- IF 用 `response_format: url` THEN 图片链接**生成后 24 小时失效**，必须及时下载或转存。
- IF 想控制提示词优化耗时 THEN 5.5 的 `optimize_prompt_options.mode` 只有 `standard`（默认）；`fast` 仅 5.0-pro 与 4.0 支持。
- IF 试图设置 negative prompt、seed 或 guidance_scale THEN 判无效：**5.5 没有这三个字段**。要排除内容只能靠正向描述（写「画面中没有 X」不如直接不写 X 并明确构图）。

### 参考图

- IF 挂参考图 THEN `image` 字段传 URL 或 Base64（`data:image/<格式>;base64,<数据>`），最多 **10 张**。
- IF 单张参考图限制 THEN 格式 jpeg / png / webp / bmp / tiff / gif / heic / heif；宽高比 `[1/16, 16]`；宽高长度 > 14 px；单张 ≤ 30MB；总像素 `[196, 6000×6000]`。
- IF 图生图要输出透明底 THEN 5.5 支持，且**输入参考图无需带透明通道**（5.0-pro / flash 仅支持 1 张带透明通道的 PNG）。

### 图层拆分

- IF 要做图层拆分 THEN 设 `layer_decomposition: true`，此时 `image` **必选且只能一张**（传多张报错），格式 png / jpeg，总像素 `[512×512, 6000×6000]`。
- IF 要控制拆分粒度 THEN 设 `layer_decomposition_options.max_images`，取值 `[2, 100]`，默认 `30`（即 1 底图 + 29 图层）。值越大拆分通常越细。
- IF 要文字图层的 OCR THEN 设 `layer_decomposition_options.text_recognition: true`；仅规整文字图层返回结果，艺术字、手写体不返回。
- IF 图层拆分场景 THEN 不传 `background`（传入报错）；`size` 只能用档位 `1K` / `1.5K` / `2K` / `auto`（默认 `auto`），不能传宽高像素。
- IF 任一图层生成失败 THEN 整体请求报错，**不支持部分成功**。

### 多轮编辑

- IF 要连续编辑同一张图 THEN 每轮把上一轮输出作为 `image` 输入，并**在提示词里明确本轮要改什么、要保持什么**。
- IF 做多轮编辑 THEN 优先用不带透明通道的 RGB 图，并在过程中设 `background: opaque`，一致性更好。

### 不支持的能力

- IF 想生成一组关联图 THEN 判不支持：5.5 **不支持组图**（`sequential_image_generation` 仅 4.0）。
- IF 想流式拿结果 THEN 判不支持：5.5 **不支持流式输出**（`stream` 仅 4.0）。
- IF 想用坐标或框选做交互编辑 THEN 判不支持：交互编辑是 5.0-pro / flash 的能力，5.5 能力表未列。

## 能力对照（5.5 / 5.0-pro / 5.0-flash）

| 能力 | 5.5 | 5.0-pro | 5.0-flash |
|---|---|---|---|
| Model ID | `doubao-seedream-5-5-261028` | `doubao-seedream-5-0-pro-260628` | `doubao-seedream-5-0-flash-260915` |
| 文生图 / 单图生图 | 支持 | 支持 | 支持 |
| 多参考图生图 | 最多 10 张 | 最多 10 张 | 最多 10 张 |
| 图层拆分 | 1 底图 + 最多 99 图层 | 1 底图 + 最多 16 图层 | 1 底图 + 最多 16 图层 |
| 原生 RGBA（文生图） | 支持 | 不支持 | 不支持 |
| 原生 RGBA（图生图） | 支持，输入图无需透明通道 | 支持，仅 1 张带透明通道 PNG | 同 pro |
| 最大输出图片数 | 支持，2–100 | 不支持 | 不支持 |
| 富文本 OCR | 支持 | 不支持 | 不支持 |
| 交互编辑 | 未列 | 支持 | 支持 |
| 提示词优化模式 | 仅 `standard` | `standard` / `fast` | 仅 `standard` |
| `output_format` 默认 | `png` | `jpeg` | `jpeg` |
| `background` 默认 | `auto` | `opaque` | `opaque` |

## 尺寸参考（方式 1 档位映射的常见像素）

| 宽高比 | 1K | 1.5K | 2K |
|---|---|---|---|
| 1:1 | 1024x1024 | 1536x1536 | 2048x2048 |
| 4:3 | 1152x864 | 1792x1344 | 2368x1776 |
| 3:4 | 864x1152 | 1344x1792 | 1776x2368 |
| 16:9 | 1424x800 | 2048x1152 | 2816x1584 |
| 9:16 | 800x1424 | 1152x2048 | 1584x2816 |
| 3:2 | 1248x832 | 1872x1248 | 2496x1664 |
| 2:3 | 832x1248 | 1248x1872 | 1664x2496 |
| 21:9 | 1568x672 | 2352x1008 | 3136x1344 |

16:9 比例下方式 2 最高可生成 3840 × 2160（4K UHD-1）。

## 限流与其他

- 限流：5.5 统一 **50 IPM**（2026-11-30 21:00 起开通的账户默认；此前开通的账户 2026-12-05 起统一调整）。
- `layer_decomposition_options.max_images` 与组图 `max_images` 都会**按值预扣 IPM**，实际生成不足时释放多扣额度。
- 提示词语言：中英文 + 俄、阿、菲、泰、土、韩、马、西、葡、印尼、法、德、越、日（5.5 额外支持）。
- `safety_identifier`：终端用户唯一标识，英文字符串 ≤ 64 字符，推荐用用户名或 ID 哈希后传入。

## 执行流程

1. **确认任务类型**：文生图 / 单图生图 / 多参考图 / 图层拆分 / 多轮编辑 / 透明底。按类型选参数。
2. **确认引擎版本**：5.5 与 5.0-pro / flash 的能力不同（RGBA、图层数、交互编辑）。不确定时按 5.5 写并注明。
3. **写提示词**：按「硬规则」的写法要求——自然语言、主体+行为+环境、文字加双引号、编辑用三段公式、多图明确各自作用。
4. **定参数**：尺寸二选一、background、output_format、watermark、response_format；图层拆分另定 `max_images` 与 `text_recognition`。
5. **自检**：重点核 negative/seed/guidance 是否被误写、尺寸是否混用、透明底与 jpeg 是否冲突。
6. **交付**：给出 prompt 全文、参数 JSON 与未验证项；本技能的参数来自官方文档，未经本机实测的项要标注。

## 输出格式

```text
【任务类型】<文生图 / 单图生图 / 多参考图 / 图层拆分 / 多轮编辑 / 透明底>
【引擎】<Model ID 或接入点 ID；版本差异要点>
【prompt】<完整提示词；文字内容带双引号>
【参数】<model / size / output_format / background / watermark / response_format / 图层拆分选项>
【参考图】<每张图的作用与引用编号；无则写无>
【未验证】<官方文档未覆盖或未经实测的项；无则写无>
```

## 自检

- [ ] 提示词是连贯自然语言，不是逗号分隔的 tag 串。
- [ ] 中文 ≤ 300 字 / 英文 ≤ 600 词。
- [ ] 画面内文字已加双引号。
- [ ] 编辑类提示词符合「变化动作 + 变化对象 + 变化特征」，并写明要保持不变的部分。
- [ ] 多参考图时每张图的作用已写明（用「图1」「图2」引用）。
- [ ] 没有写 negative prompt、seed、guidance_scale——这三个字段 5.5 不存在。
- [ ] 尺寸只用了方式 1 或方式 2 之一，未混用；方式 2 的总像素与宽高比都在范围内。
- [ ] 透明底时 `output_format` 为 `png`，未与 `jpeg` 冲突。
- [ ] 图层拆分时 `image` 只传一张、未传 `background`、`size` 用档位。
- [ ] 没有要求组图、流式或交互编辑（5.5 不支持）。
- [ ] 六个交付字段齐全；官方文档未覆盖的项已标注未验证。

## 反模式

- IF 用逗号分隔的 tag 串写 Seedream 提示词 THEN 判不合格：改写成完整自然语言句子。
- IF 提示词写「不要有 X」指望排除 X THEN 判无效：没有 negative prompt，靠构图与正向描述规避。
- IF 中文提示词堆到五六百字 THEN 判不合格：信息会分散，模型忽略细节。
- IF 画面文字不加引号 THEN 判不合格：文字渲染准确度下降。
- IF 编辑提示词只说「让它穿上粉色衣服」 THEN 判不合格：指代模糊，且没写要保持不变的部分。
- IF 多张参考图不说明各自作用 THEN 判不合格：模型无法判断该参考谁。
- IF `size` 同时传档位和宽高像素 THEN 判不合格：两种方式不可混用。
- IF `output_format: jpeg` 配 `background: transparent` THEN 判报错：透明底必须 png。
- IF 图层拆分传多张图或传 `background` THEN 判报错。
- IF 把 5.0-pro 的交互编辑或 4.0 的组图能力写进 5.5 方案 THEN 判不合格：查能力对照表。

## 示例

```text
[输入]
给这张角色立绘加一副太阳镜，其他都不要变。

[决策]
单图生图 + 编辑类提示词 → 读本技能。按编辑公式写「变化动作 + 变化对象 + 变化特征」，
并明确写出要保持不变的部分；不写 negative prompt；尺寸用方式 1 档位。

[输出]
【任务类型】单图生图（编辑）
【引擎】doubao-seedream-5-5-261028
【prompt】给图中的人物添加一副黑色太阳镜，镜片有轻微反光。保持人物身份、面部特征、
        视线方向、发型、服装、姿态、背景、构图和画面风格不变。
【参数】model: doubao-seedream-5-5-261028
        size: 2K
        output_format: png
        background: opaque
        watermark: false
        response_format: url
        image: <上一轮立绘 URL 或 Base64>
【参考图】图1 = 待编辑的角色立绘
【未验证】多轮编辑时每轮的一致性表现需实测；本参数组合取自官方文档，未在本机跑过
```

反例（判不合格）：写成 `1girl, sunglasses, black hair, standing, simple background` 的 tag 串；
加 `negative_prompt: "no hat"`；`size` 同时给 `2K` 和 `2048x2048`；
透明底配 `output_format: jpeg`；没说「保持发型服装背景不变」。

## 依据

参数与能力取自火山引擎官方文档（2026-12 查阅）：

- Doubao-Seedream-5.5 教程：`volcengine.cn/docs/ark/seedream-5-5`
- 图片生成 API 字段定义：`ark.volcengine.com/region:cn-beijing/docs/image-generation-api`
- Seedream 4.0-5.0 提示词指南：`volcengine.cn/docs/82379/1829186`
- 图片生成教程：`console.volcengine.com/ark/region:cn-beijing/docs/image-generation-tutorial`

第三方博客对参数的说法（如 prompt 长度、resolution 字段）与官方文档冲突时，以官方为准。
