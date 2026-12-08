---
name: creation-model-h3-image
description: MiniMax-H3-Image 提示词写法与参数，含 prompt 增强机制。当用户点名 MiniMax H3 Image、H3 图像、MiniMax 出图、MiniMax-H3-Image-Highspeed，或要写/改 H3 图像提示词、处理 1~16 张参考图的图片编辑、控制输出尺寸与面积档位、处理 revised_prompt 与内容安全失败时使用。画面语义与 8-block 结构归 creation-image-prompt；H3 视频归 creation-video-prompt。
---

# creation-model-h3-image · MiniMax H3 Image 写法与参数

> 职责边界：只负责 MiniMax-H3-Image 的提示词写法、prompt 增强机制、参数取值与参考图编辑。画面语义、8-block 顺序、双轨输出、Vague ban 归 `skills/creation/creation-image-prompt/SKILL.md`；人体完整性归 `skills/creation/creation-image-prompt/references/anatomy-integrity.md`；**H3 视频**（镜头、时间分块、`<Picture N>` 引用）归 `skills/creation/creation-video-prompt/SKILL.md`；通道与账单归 `skills/creation/creation-nai-tsubaki/SKILL.md`。

**这个引擎默认会改写你的提示词。** 不看 `revised_prompt` 就不知道模型实际用了什么。

## 激活条件

| IF（触发信号） | THEN（路由） |
|---|---|
| 用户点名 MiniMax H3 Image / H3 图像 / MiniMax 出图 | 用本技能的写法与参数表 |
| 要写或改 H3 图像提示词、审 H3 图像 prompt | 按「硬规则」写，交付前跑自检 |
| 要挂参考图做图片编辑 | 读「图片编辑」节；prompt 里用「图1」「图2」引用 |
| 要精确控制提示词不被改写 | 读「prompt 增强」节 |
| 要指定输出尺寸或面积档位 | 读「输出尺寸」节；两种方式不可混用 |
| 拿到结果里部分图片失败 | 读「部分失败」节，按 `error.code` 分类 |
| 用户要 H3 **视频**、镜头、时间分块 | 不用本技能，走 `skills/creation/creation-video-prompt/SKILL.md` |
| 用户点名 NovelAI V5 / Tsubaki.3 / Seedream / 本地 SDXL | 不用本技能，走对应模型技能 |
| 用户没点名引擎，只给画面需求 | 先走 `skills/creation/creation-image-brief/SKILL.md` 定 brief，再由 `creation-image-prompt` 选引擎 |

## 硬规则（IF → THEN）

### 模型与接口

- IF 文生图 THEN 调 `POST /v1/images/generations`，只传 `prompt`（不传 `images`）。
- IF 图片编辑 THEN 调 `POST /v1/images/edits`，传 `prompt` + `images`（1 ~ 16 张参考图）。
- IF 要更快出图 THEN 把 `model` 改成 `MiniMax-H3-Image-Highspeed`，参数与限制完全相同。
- IF 需要流式 THEN 设 `stream: true`，但 `response_format` 必须为 `url`（`b64_json` 不支持流式）。

### prompt 增强（这个引擎最关键的机制）

- IF 用文生图 THEN **默认开启 prompt 增强**：模型会扩写你的提示词，实际用词见响应里的 `data[].revised_prompt`。
- IF 要精确控制提示词 THEN 设 `disable_prompt_enhanced: true`，此时必须用 `size` 指定宽高或用 `aspect_ratio` 指定 `X:Y`，否则返回 400。
- IF 关闭增强 THEN 注意只读取约前 **4096 个 token**；prompt 上限 32000 字符，但关闭增强后超出部分不生效。
- IF 用图片编辑 THEN **prompt 增强始终开启，无法关闭**；要控制改写只能通过 `revised_prompt` 回环。
- IF 想微调增强结果 THEN 改 `data[].revised_prompt` 后作为**文生图新请求**的 `prompt`，并设 `disable_prompt_enhanced: true`。
- IF 只要增强结果不生成图 THEN 调 `H3-Image-Context-IR` 接口（仅支持 `MiniMax-H3-Image`）。
- IF 交付时说明提示词 THEN 必须同时给出 `revised_prompt`，否则无法复现。

### 提示词写法

- IF 写文生图提示词 THEN 用自然语言描述画面内容；该模型无 negative prompt，要排除内容靠正向描述与构图。
- IF 写图片编辑提示词 THEN 按「图1」「图2」顺序引用参考图，并写明保持不变的部分：`把图1里的猫换成图2里的柴犬，保持背景不变`。
- IF 试图设置 negative prompt、mask 或透明背景 THEN 判不支持：**三者均不在支持范围内**。

### 输出尺寸（二选一，不可混用）

- IF 用 `size` 传 `宽x高` THEN **不要再传** `aspect_ratio` 或 `area`，混用返回 400。
- IF 用宽高比 + 面积档位 THEN `size` 不传或传 `auto`，此时 `aspect_ratio` 与 `area` 可各自单独传。
- IF 设 `aspect_ratio` THEN 默认 `auto`（由 prompt 增强按内容决定）；也可指定 `X:Y`，X、Y 为 1 ~ 300 的整数，比例需在 `1:3 ~ 3:1`（含边界）。
- IF 设 `area` THEN 取 `1K` / `2K` / `4K`（**默认 `4K`**），目标面积分别为 1024×1024、2048×2048、4096×4096 像素；宽高由服务端按宽高比计算。
- IF 指定具体像素 THEN 面积需在 `655,360 ~ 20,000,000` 像素之间，宽高比在 `1:3 ~ 3:1` 之间；不满足返回 400，**不会自动缩放或取整**。

### 参考图（图片编辑）

- IF 传参考图 THEN `images[].image_url` 支持公网 URL、`mm_file://{file_id}`（需先用 `purpose=image_generation_input` 上传）或 `data:image/<格式>;base64,<数据>`。
- IF 用 OpenAI SDK 的 `images.edit` THEN 走 `multipart/form-data`，**上传顺序即 Picture 编号**，prompt 里按「图1」「图2」对应。
- IF 参考图超限 THEN 按下列限制核查：格式 JPG / JPEG / PNG / WEBP / HEIC / HEIF；单文件 ≤ 64 MiB；宽高 `[128, 8192]` px；长宽比（长边/短边）≤ 4:1；数量 1 ~ 16。
- IF 请求体过大 THEN 请求体总大小 ≤ 64 MiB（Base64 编码后约为原文件的 4/3），超限时改用公网 URL 或 `mm_file://`。

### 张数、格式与返回

- IF 设张数 THEN `n` 取 1 ~ 10，默认 1。
- IF 设输出格式 THEN `output_format` 取 `jpeg`（默认，也可写 `jpg`）、`png`、`webp`。
- IF 设返回方式 THEN `response_format` 取 `url`（默认，**链接有效期 24 小时**）或 `b64_json`（不支持流式，有总面积上限）。

### 部分失败处理

- IF 请求返回 200 THEN **不代表全部成功**：只要有一张成功即返回 200，失败项只返回 `error`，成功张数见 `usage.generated_images`。
- IF 某张失败 THEN 读 `data[].error.code`：`1027` = 内容安全检查未通过。
- IF 全部失败 THEN 按状态码分类：全部因内容安全失败返回 **422**；全部因余额不足返回 **402**；否则 **500**。
- IF 流式收到 `error` 事件 THEN 表示一张都没成功，**不计费**，`usage` 各项为 0。

## 各比例输出宽高（area 档位）

| 宽高比 | 2K | 4K |
|---|---|---|
| 1:1 | 2048x2048 | 4096x4096 |
| 4:3 / 3:4 | 2368x1760 / 1760x2368 | 4736x3552 / 3552x4736 |
| 16:9 / 9:16 | 2720x1536 / 1536x2720 | 5472x3072 / 3072x5472 |
| 3:1 / 1:3 | 3552x1184 / 1184x3552 | 7104x2368 / 2368x7104 |

例：`area: 2K` 搭配 `aspect_ratio: 16:9` 输出 2720 × 1536。

## 流式事件

前缀：文生图为 `image_generation`，图片编辑为 `image_edit`。用 `image_index` 区分是第几张。

| 事件 | 含义 |
|---|---|
| `<前缀>.partial_succeeded` | 单张成功 |
| `<前缀>.partial_failed` | 单张失败 |
| `<前缀>.completed` | 全部结束且至少一张成功，携带 `usage` |
| `error` | 一张都没成功，不计费 |

推送顺序为**完成顺序**，不是提交顺序。

## 不支持的能力

| 想做 | 状态 |
|---|---|
| 预览图 | 暂不支持 |
| 局部编辑（mask） | 暂不支持 |
| 透明背景 | 暂不支持（要透明底走 `creation-model-seedream` 的原生 RGBA） |
| negative prompt | 文档未提供该字段 |
| 图片编辑时关闭 prompt 增强 | 不可关闭 |

## 执行流程

1. **确认任务类型**：文生图 / 图片编辑 / 流式。按类型选接口与参数。
2. **决定 prompt 增强策略**：要精确控制就关增强（并补齐尺寸参数）；要省事就开增强但必须回读 `revised_prompt`。图片编辑无法关增强。
3. **写提示词**：文生图用自然语言；图片编辑按「图1」「图2」引用参考图并写明保持不变的部分。
4. **定尺寸**：二选一——`size` 宽高，或 `aspect_ratio` + `area`；核查面积与比例范围。
5. **定其余参数**：`n`、`output_format`、`response_format`、`stream`。
6. **处理结果**：逐项检查 `data[]`，成功项取 `url` 与 `revised_prompt`，失败项读 `error.code`；统计 `usage.generated_images`。
7. **交付**：给出 prompt、参数、`revised_prompt`、成功与失败明细；本技能参数取自官方文档，未经本机实测的项要标注。

## 输出格式

```text
【任务类型】<文生图 / 图片编辑 / 流式>
【模型】<MiniMax-H3-Image 或 MiniMax-H3-Image-Highspeed>
【prompt】<完整提示词；图片编辑时含「图1」「图2」引用>
【增强】<开启 / 关闭（disable_prompt_enhanced）；图片编辑恒为开启>
【参数】<size 或 aspect_ratio+area / n / output_format / response_format / stream>
【参考图】<每张图的作用与编号；无则写无>
【结果】<成功张数、失败项与 error.code、revised_prompt 摘要>
【未验证】<官方文档未覆盖或未经实测的项；无则写无>
```

## 自检

- [ ] 接口选对：文生图 `/v1/images/generations`，图片编辑 `/v1/images/edits`。
- [ ] 已明确 prompt 增强策略；关闭增强时已补 `size` 或 `aspect_ratio`，且知道只读前约 4096 token。
- [ ] 图片编辑的 prompt 里按「图1」「图2」引用参考图，并写明要保持不变的部分。
- [ ] 参考图数量 1 ~ 16，格式、单文件大小、宽高范围、长宽比均在限内，请求体 ≤ 64 MiB。
- [ ] 尺寸只用了两种方式之一，未同时传 `size` 宽高与 `aspect_ratio` / `area`。
- [ ] 面积在 `655,360 ~ 20,000,000` 像素、宽高比在 `1:3 ~ 3:1` 之内。
- [ ] 没有要求 negative prompt、mask、透明背景或预览图。
- [ ] 流式时 `response_format` 为 `url`。
- [ ] 结果处理读了 `data[]` 逐项与 `usage.generated_images`，没有把 200 当成全部成功。
- [ ] 交付里包含 `revised_prompt`；未验证项已标注。

## 反模式

- IF 写完 prompt 就不看 `revised_prompt` THEN 判不合格：无法知道模型实际用了什么，也无法复现。
- IF 图片编辑时想关 prompt 增强 THEN 判不可行：图片编辑始终开启。
- IF 关闭增强却不指定尺寸 THEN 判报错：返回 400。
- IF 关闭增强后把 32000 字符当上限 THEN 判不合格：只读前约 4096 token。
- IF `size` 传宽高的同时又传 `aspect_ratio` 或 `area` THEN 判报错：返回 400。
- IF 指定像素超出面积或比例范围 THEN 判报错：返回 400，不会自动缩放。
- IF 参考图超过 16 张或单文件超 64 MiB THEN 判超限：先压缩或改用 URL / `mm_file://`。
- IF 用 OpenAI SDK 上传后 prompt 里编号对不上 THEN 判不合格：上传顺序即 Picture 编号。
- IF 把请求返回 200 当成全部成功 THEN 判误判：必须逐项看 `data[]` 与 `usage.generated_images`。
- IF 想要透明底 THEN 判不支持：改走 `creation-model-seedream` 的原生 RGBA。
- IF 把 H3 视频的 `<Picture N>` 标签或时间分块写进图像 prompt THEN 判混用：视频归 `creation-video-prompt`。

## 示例

```text
[输入]
把图1里的猫换成图2里的柴犬，背景别动。

[决策]
图片编辑（2 张参考图）→ 读本技能。prompt 按「图1」「图2」引用并写明保持背景不变；
图片编辑的 prompt 增强不可关；尺寸用 `size: auto` 让模型按参考图定；交付要给 revised_prompt。

[输出]
【任务类型】图片编辑
【模型】MiniMax-H3-Image
【prompt】把图1里的猫换成图2里的柴犬，保持背景、构图、光线和画面风格不变。
【增强】开启（图片编辑不可关闭）
【参数】model: MiniMax-H3-Image
        size: auto
        n: 1
        output_format: jpeg
        response_format: url
        images: [{"image_url": "<猫图 URL>"}, {"image_url": "<柴犬图 URL>"}]
【参考图】图1 = 待替换的猫；图2 = 柴犬来源
【结果】待返回。返回后需核对 data[].revised_prompt 与 usage.generated_images；
        若某项报 error.code 1027 则为内容安全未通过
【未验证】参考图长宽比与像素需按限制先核查；本参数组合取自官方文档，未在本机跑过
```

反例（判不合格）：图片编辑时设 `disable_prompt_enhanced: true`（不可关）；
`size: "2720x1536"` 同时传 `aspect_ratio: "16:9"`（混用返回 400）；
传 17 张参考图；把 200 当成全部成功；交付不给 `revised_prompt`；
要透明底却用本模型。

## 依据

参数与机制取自 MiniMax 官方文档（2026-12 查阅）：

- 图片生成指南：`platform.minimax.cn/docs/guides/image-generation`
- 文生图接口：`platform.minimax.cn/docs/api-reference/image-generation-h3-generations`
- 图片编辑接口与流式事件：同站 API Reference

第三方博客对参数的描述（如 prompt 仅 1–5000 字符、使用 `resolution` 字段）与官方文档冲突——官方为 prompt ≤ 32000 字符、用 `area` 而非 `resolution`。以官方为准。
