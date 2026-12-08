---
name: creation-video-prompt
description: 视频提示词唯一入口，按目标引擎分写到 MiniMax H3 或 PixAI 视频；管引擎选型、参考图语义、时间分块、台词/SFX 与迭代纪律。当用户要写/改视频提示词、指定 H3 或 PixAI 视频模型、或从分镜进入视频生成时使用。
---

# Video Prompting（视频提示词入口）

> 职责边界：本文件只做**引擎选择、跨引擎通用纪律、交接与门禁**；H3 字段格式读 `references/h3/h3.md`，PixAI 型号/参考图/时间分块读 `references/pixai/pixai.md`。
> 机位、景别、运镜动因归 `creation-image-composition`（本文件只做执行句，不重定词表）；分镜拆解归 `creation/creation-story-short-drama/stages/storyboard`；成人向档位与体位/行为词表归 `creation-video-nsfw`；图像提示词归 `creation-image-prompt`。
> 两套视频提示词互不通用：交付前先确认目标引擎，不能把 H3 字段塞进 PixAI，也不能把 PixAI 的 `@image` 语法塞进 H3。
> 非 H3 / PixAI 的引擎（Seedance、Kling、Veo、Wan 等）只写跨引擎通用语义：主体、动作、镜头、光、时长、转场；各家私有字段与参数回外部适配器（如 `creation-story-drama`），本文件不伪造字段。
> 默认视觉：Atelier 主打二次元；视频画面风格默认来自 `anime-cel`，不自行改成写实/实拍，除非用户明确要求。

## 激活条件

| IF | THEN |
| --- | --- |
| 目标引擎是 MiniMax H3，或点名 T2VA/I2VA/FL2VA/L2VA/Ref2VA | 读 `references/h3/h3.md`，按其模式与字段写 |
| 目标引擎是 PixAI 视频 / PixAI I2V，或提到椿 / Tsubaki 视频 | 读 `references/pixai/pixai.md`，先确认型号再出稿 |
| 用户只说“写视频提示词”但没给引擎 | 先问引擎；若不能问，按交付侧默认（本项目分镜页默认 PixAI，H3 由显式 h3 选项进入），并在输出首行标假设 |
| 还在拆镜、定机位、排分镜 | 不用本文件，走 `creation/creation-story-short-drama/stages/storyboard` 或 `creation-image-composition` |
| 要写图像提示词 | 不用本文件，走 `creation-image-prompt` |
| 要写成人向水位/遮挡/行为词 | 转 `creation-video-nsfw`，本文件只接其结论 |
| 目标引擎是 Seedance / Kling / Veo / Wan 等非 H3/PixAI | 只写通用语义；私有字段回外部适配器，不伪造 |

## 硬规则（IF → THEN）

| IF | THEN |
| --- | --- |
| 出稿前 | 先定引擎与型号；引擎没定不写字段 |
| 未指定画风 | 默认 `anime-cel` 二次元；不自行改写实/实拍，除非用户明确要求 |
| 写 H3 | 字段名、段序、参考标签、时间写法逐字照 `references/h3/h3.md` |
| 写 PixAI | 型号五项分叉（参考图语义/时长/音频/运镜/预算）先核对，再写提示词 |
| 写非 H3/PixAI 引擎 | 只写通用六件（主体/动作/镜头/光/时长/转场）；私有字段名与参数不猜、不伪造，回外部适配器 |
| 参考图 | 先写“要保什么”，再按目标引擎的通道语义写；H3 用 `<Picture N>` 类标签，PixAI 用 Start Frame 或 `@imageN` |
| 时间 | H3 总时长与请求一致；PixAI 用 beat/framing 分块，不混用两套写法 |
| 台词 | 逐字照剧本，不用 AI 转写改语气；非拉丁台词保留原语言字符 |
| 一次迭代 | 只改一个变量（参考图/时长/动作/运镜/光之一） |
| 失败排查 | 先读生成结果差在哪，再改对应那一句；不靠堆词解决 |
| 交付 | 标清引擎、型号、时长、参考图槽位、音频开关；缺一项不算完成 |

## 按需知识

| 目标 | 先读 | 再读 |
| --- | --- | --- |
| MiniMax H3 全模式 | `references/h3/h3.md` | `references/h3/base-en.txt`（基础/关键帧）、`references/h3/ref-en.txt`（全参考） |
| PixAI 视频 | `references/pixai/pixai.md` | `references/pixai/model-lineup.md`、`references/pixai/v4-preview-field-guide.md` |
| PixAI OSS 五段/negative | `references/pixai/pixai.md` 的 OSS 增补 | `references/pixai/oss-5stage-and-negative.md` |
| 要确认 PixAI API 是否支持视频、图片 API 白名单与轮询限制 | `references/pixai/api-status.md` | 只读结论与限制；不把 API 能力当网页版能力 |
| 短剧分镜到视频 | `creation/creation-story-short-drama/stages/storyboard` | 本文件对应引擎分支 |

## 执行流程

1. 判引擎：H3 / PixAI；未定则问，不问就标默认假设。
2. 读对应分支：H3 读 `references/h3/h3.md`，PixAI 读 `references/pixai/pixai.md`。
3. 需要成人向视频分级时，先交由 `creation-video-nsfw` 判定；本文件只按其结论编译。
4. 定输入：起终帧/参考图/参考视频/音频/时长；写清每个槽位的语义。
5. 写时间线：按引擎规则分块或写对齐行；每拍只放一主体 + 一动作 + 一环境元素。
6. 写声音：台词逐字、SFX 用引擎支持的格式；无配乐显式写 `N/A` 或按型号关闭。
7. 过门禁：字段/型号/时长/参考标签/预算/失败模式逐项检查，再交付。

## 输出格式

```text
【引擎】H3 / PixAI｜型号
【输入】首帧/尾帧/参考图/参考视频/音频｜时长｜比例
【提示词】按目标引擎的字段或分块
【声音】台词原文 / SFX / 配乐
【风险】时长、动作预算、参考图冲突、失败模式
```

## 自检

- [ ] 引擎与型号已写明
- [ ] 未混用 H3 与 PixAI 的字段/语法
- [ ] 参考图槽位与语义已标清
- [ ] 时长、预算、音频开关与型号匹配
- [ ] 台词逐字、原语言字符
- [ ] 每拍元素不超载
- [ ] 一次只改一个变量
- [ ] 输出含引擎、型号、输入、提示词、声音、风险

## 反模式

- IF 没定引擎就写字段 THEN 判不合格。
- IF 把 H3 的 `integrated_multimodal_description` 塞进 PixAI THEN 判不合格。
- IF 把 PixAI 的 `@image1` 当 H3 参考标签 THEN 判不合格。
- IF 台词被转写、翻译或改语气 THEN 判不合格。
- IF 用抽象形容词（cinematic/beautiful/4K）代替物理细节 THEN 判不合格。
- IF 一次改两个以上变量 THEN 判不合格：无法归因。

## 示例

```text
[User Input]
PixAI 单镜 5 秒，9:16，二次元；成年女性站在雨夜便利店门口，抬伞，镜头轻推；无台词。

[Output]
【引擎】PixAI Video｜Tsubaki Video
【输入】Start Frame（首帧：便利店门口，透明伞收拢）｜5s｜9:16｜Add Audio: SE Only
【提示词】
[0-5s] A young adult woman stands under the convenience-store sign, rain streaking the glass. She raises the transparent umbrella slowly, water sliding from the opening fabric. The camera pushes in from medium to medium close-up; her eyes lift toward the doorway.
【声音】SFX: steady rain — door chime — water dripping from umbrella fabric
【风险】5s 只保留“抬伞 + 轻推”一个事件；不再加转身或对白
```

## 依据

- 技能文件结构遵循 `skills/README.md` 的《SKILL.md 文档规范》。
