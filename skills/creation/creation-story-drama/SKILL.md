---
name: creation-story-drama
description: 外部 Atlas/Seedance 的短剧/漫剧导演适配器，借九宫格节拍、Scene Archetype 与 Seedance 镜头语言；外部执行侧合规只在本适配器内有效。当用户明确要走外部 GPT Image 2 + Seedance/Atlas 工作流时使用；Atelier 本仓的短剧/漫剧走 creation-story-short-drama。
---

# Drama Director（外部 Atlas/Seedance 适配器）

> 外部执行侧的平台限制（年龄词、真人脸、镜面/水面反射等）只在本文件内生效，不得回流成 Atelier 的创作规则。

## 激活条件

| IF | THEN |
| --- | --- |
| 用户明确要走外部 GPT Image 2 + Seedance / Atlas 工作流 | 读本文件，按外部适配器执行 |
| 用户在本仓做 Atelier 短剧/漫剧（默认） | 不用本文件，走 `creation-story-short-drama` |
| 用户要在本仓产出外部适配方案 | 只出 `image_prompt` / `motion_prompt` / 导演判断；不执行生成 |
| 用户要求实际生成九宫格或视频 | 说明生成在外部 Atlas 侧，本仓不跑脚本、不持 key |
| 用户要写单集剧本或分镜 | 不用本文件，走 `creation/creation-story-short-drama/stages/write` / `creation/creation-story-short-drama/stages/storyboard` |

## 硬规则（IF → THEN）

| IF | THEN |
| --- | --- |
| 在本仓 | 不调生成脚本、不轮询、不保存 API key；凡是 `<Atlas侧>/scripts/*` 的命令只作外部参考 |
| 写 `image_prompt` | 英文优先；必须写明 `3x3 comic book page with 9 panels` + `bold panel borders with gutters`（防画成单幅） |
| 写九宫格节拍 | 浓缩成 9 个关键瞬间，按左→右、上→下排列 |
| 写节拍句子 | 每格一句话讲清「谁在哪里做什么」 |
| 保一致性 | 明写 `Consistent character appearance across all panels` |
| 写外部执行侧 `image_prompt` 的年龄词 | 该外部平台不用 boy / girl / child / 少年 / 孩子；用 figure / character 等功能性描述。仅限外部适配器 |
| 写外部执行侧 `image_prompt` 的真人脸 | 该外部平台不用 real human face / 真人面部；用 photorealistic digital character / 超逼真数字人类。仅限外部适配器 |
| 写 Atelier 本仓方案 | 不套外部年龄词/真人脸/镜面限制；本仓口径回 `creation-character-identity` 与对应创作 skill |
| 写 `motion_prompt` | 描述**场景在真实世界发生的动作**，不是「镜头扫过漫画书」；九宫格是视觉 DNA + 分镜参考，不是被拍对象 |
| 九宫格确认前 | 不写 motion_prompt；先让用户确认 image_prompt |
| 写 motion_prompt 结构 | 三段连续散文，不加 Shot 标签：Style & Mood → Dynamic Description → Static Description；cut 之间用 `Hard cut to ...` |
| 写外部执行侧引擎约束 | 不描述关节力学（写招式名/意图）；不写破坏序列（写力量方向）；外部平台不写镜面/水面/玻璃反射；同一连续镜头不写「离场+再入场」；画外发生的事不引用。本仓创作不套这条 |
| 写微表情 | 用物理描述（下巴紧绷、鼻翼张开），不用情绪标签 |
| 追踪角色 | ≤3 个；每 cut 后重申「谁在哪、朝哪个方向」 |
| 每个 cut | 同时变两个维度：景别尺度 + 相机特性（相邻 cut 相机特性不重复） |
| 插入镜头 | 0.3-0.5s，因果动机明确，必须指明「谁的」身体部位 |
| 用词 | 现在时、主动语态；中文是原生导演手记，不是翻译 |
| 写对外文案 | 禁「真人/真实人脸/唯一/第一家/the only/first among」；允许「超逼真/数字人/虚拟角色」；不声称 Atlas 是唯一/第一家 |

## 外部工作流（仅参考，本项目不执行）

| 步骤 | 内容 |
| --- | --- |
| Step 1 接收素材 | 贴文字 / 给文件 / 给关键词；确认三件事：视觉风格（默认电影感漫画分镜）、画幅（默认 1:1 九宫格）、视频时长（默认 15s） |
| Step 2 构思九宫格 | 浓缩 9 个关键瞬间，写一个完整 image_prompt，先给用户过目 |
| Step 3 生成九宫格 | 外部 Atlas 侧脚本，产出 `image_url` |
| Step 4 写 motion_prompt + 生成视频 | 选 Archetype → 三段式 → 引擎约束 → 双重对比剪辑；外部脚本跑 15s |
| Step 5 汇总报告 | 报告含九宫格图、视频链接、制作方、风格、画幅 |

环境前置（外部执行侧）：`echo "${ATLASCLOUD_API_KEY:+OK}"`；无 OK 则提示用户到 https://atlascloud.ai 取 key。

## image_prompt 模板

```text
A 3x3 comic book page with 9 panels depicting [STORY_ONE_LINER].
Read order: left-to-right, top-to-bottom.

Panel 1 (top-left): [BEAT 1 — one sentence visual]
Panel 2 (top-center): [BEAT 2]
Panel 3 (top-right): [BEAT 3]
Panel 4 (middle-left): [BEAT 4]
Panel 5 (middle-center): [BEAT 5]
Panel 6 (middle-right): [BEAT 6]
Panel 7 (bottom-left): [BEAT 7]
Panel 8 (bottom-center): [BEAT 8]
Panel 9 (bottom-right): [BEAT 9 — climax or aftermath]

Style: [STYLE — e.g. cinematic comic panel, high contrast, dramatic lighting, film noir palette, bold black panel borders with thin white gutters].
Each panel is clearly separated with gutters. Consistent character appearance across all panels.
```

## Scene Archetype Router

| 类别 | 档位 | 镜头焦点 | 空间变化 |
| --- | --- | --- | --- |
| 动作 | Impact | 蓄势慢→撞击快→余波慢 | 接触点居中 |
| 动作 | Duel | 低拍优势方；优势交替，不超过一拍连续占优 | 双方互换位置 |
| 动作 | Pursuit | 距离拉近/拉开 | 路径宽窄变化 |
| 通用 | Journey | 跟拍、航拍、伴随移动 | 角色穿越空间 |
| 通用 | Atmosphere | 极少移动；缓慢推进或静止 | 几乎不变，微变化即戏 |
| 通用 | Reveal | 隐→显（开门、散雾、绕角） | 相机控制揭示时机 |
| 对话 | Confrontation | 紧 OTS，权力翻转时跨 180° 轴 | 两方互推 |
| 对话 | Interrogation | 仰拍提问方，沉默时推进特写 | 单向不对等 |
| 对话 | Negotiation | 对称构图、镜头尺寸匹配 | 双方都需要 |

短剧/漫剧最常用 Impact 与 Duel；默认从这两个里选。

## 双重对比剪辑

| 维度 | 可选值 |
| --- | --- |
| 景别尺度 | extreme wide → wide → medium → medium close-up → close-up → ECU |
| 相机特性 | handheld / static / stabilized tracking / crane / aerial |
| Insert 插入 | 0.3-0.5s，任意景别，因果动机明确，指明谁的身体部位 |

## motion_prompt 样例（Impact 档位）

```text
Style & Mood: Photorealistic cinematic realism, Netflix production quality. Midnight palette — cold blues in canal water, warm amber highlights from ship running lights and emergency flares. Anamorphic lens flare, high dynamic range retaining shadow detail.

Dynamic Description: Opens extreme wide aerial drone — the Panama Canal at midnight, 50 near-invisible nanofilaments stretched taut across the water, catching faint moonlight like guqin strings, the cruise ship Judgment Day advancing from frame right, lights blazing. Hard cut to wide static low-angle at the waterline — the bow touches the filament array, no visible resistance, the ship continues forward into frame. Hard cut to medium close-up handheld on the ship's mid-hull — HERO SHOT — the hull now visibly sliced into 45 horizontal layers, each displaced a few dozen centimeters, still holding the ship's silhouette mid-collapse. Extreme close-up insert, locked-off — one filament stretched taut catches a pinpoint of moonlight, a thin line of emergency flare light strobing beside it. Hard cut to wide stabilized tracking alongside the hull — the 45 layers tilting and sliding, metal slabs shearing free, sparks arcing where severed conduits short, warm amber light spilling from the gaps. Hard cut to extreme wide crane pull-back — massive metal slabs crashing into the canal like fallen playing cards, water columns erupting several stories high, emergency flares lighting the mist. Final hard cut to medium shot on the shore — a row of silhouetted figures stands motionless, a single torn scrap of paper drifts down catching a soft backlight.

Static Description: Panama Canal at midnight, concrete walls, still black water, low mist. Cruise ship Judgment Day — white superstructure, multi-story, windows fully lit. Nanofilament array strung between two shore anchors, invisible except for moonlight glints. Emergency flares casting warm pools along canal banks. Shore observers as silhouetted photorealistic digital character figures, backlit.
```

## 故障排查（外部执行侧）

| 症状 | 可能原因 | 解决 |
| --- | --- | --- |
| `ATLASCLOUD_API_KEY not set` | 未设环境变量 | `export ATLASCLOUD_API_KEY=...` |
| 九宫格变成一整幅画 | 「3x3」强调不够 | 加 `bold black borders between panels, clear gutters, comic book page layout` |
| 9 格角色不一致 | 一致性差 | 加 `same character across all panels, same outfit, same hairstyle` |
| 视频像静态图 | motion_prompt 太弱 | 加 `camera dolly-in, parallax, panels come alive sequentially` |
| 轮询超 10 分钟 | 队列阻塞 | 重试，或改 `seedance-2.0-fast` |
| 视频链接 24h 失效 | CDN TTL | 尽早下载到本地 |

## 进阶能力（外部）

- 主角锚定：加 `based on the reference character`，或改 `reference-to-video`。
- 1080p：`--resolution 1080p`。
- 竖屏：`--aspect 9:16`，image 936×1664，video ratio 同步。
- 更快迭代：`seedance-2.0-fast`，单条约 2-3 分钟。

## 不做什么

- 不做剧情创作：用户给什么做什么，不擅自扩展。
- 外部适配器不做角色年龄标注：一律功能性描述；Atelier 本仓不套这条，年龄轴回 `creation-character-identity`。
- 外部适配器不做真人换脸 / 特定真实名人生成；Atelier 本仓的虚构角色创作不受此限。
- 不做自动拼接：单条视频即成片。

## 执行流程

1. 判断题材、时长、受众与平台边界。
2. 选九宫格节拍与 Scene Archetype，定情绪曲线。
3. 给镜头语言、image_prompt 与 motion_prompt 方向。
4. 只做导演判断，交执行侧生成；不改写生成参数。
5. 过 `## 自检` 后交付。

## 输出格式

```text
【导演判断】九宫格节拍 / Scene Archetype / 镜头语言
【提示词方向】image_prompt / motion_prompt 要点
【边界】只判断，不执行生成
```

## 自检

- [ ] 只出方案，未执行生成
- [ ] image_prompt 有 3x3 + 9 panels + gutters
- [ ] 九格每格一句话
- [ ] 一致性句已写
- [ ] 外部适配器：无年龄词、无真人脸表述；本仓方案不套这条
- [ ] motion_prompt 是场景动作，不是扫漫画页
- [ ] 三段式齐全，cut 用 Hard cut
- [ ] 外部引擎五条禁写已避开；本仓创作不套这条
- [ ] 每 cut 双维度变化
- [ ] 对外文案无「唯一/第一家」

## 反模式

- IF 在本仓调 Atlas 生成脚本 THEN 判违规：只出方案。
- IF 把外部平台的年龄词/真人脸/镜面限制回流成 Atelier 创作规则 THEN 判越权：外部合规只在本适配器内。
- IF motion_prompt 写「镜头扫过漫画页」 THEN 判废。
- IF 用情绪标签代替物理微表情 THEN 判不合格。
- IF 外部适配器出现 boy/girl/child/少年/孩子 THEN 判不合格；Atelier 本仓按 `creation-character-identity` 走。
- IF 外部适配器写镜面/水面反射镜头 THEN 判不合格；Atelier 本仓不套这条。
- IF 声称 Atlas 唯一/第一家 THEN 判不合格。

## 示例

输入：用户说「用 Atlas 给我做一条 15 秒的雨夜追车短剧，九宫格先给我看」。

决策：命中「明确要走外部 Atlas/Seedance」→ 读本文件。选 Archetype = Pursuit（距离拉近/拉开）。
本仓不跑生成脚本、不持 key，只出方案；外部平台的年龄词与真人脸限制只在本适配器内生效。

输出：

```text
【导演判断】九宫格节拍 9 格 / Archetype = Pursuit / 镜头语言：距离由远拉近，最后一格拉开留白
【提示词方向】
image_prompt 要点：
  A 3x3 comic book page with 9 panels depicting a rainy-night car chase through narrow alleys.
  Read order: left-to-right, top-to-bottom.
  Panel 1: 一辆白色轿车冲进雨夜窄巷，尾灯拉出红色光带
  Panel 2: 司机的手在方向盘上收紧，指节发白
  Panel 3: 后视镜里出现两束远光
  Panel 4: 车身擦过巷墙，溅起水花
  Panel 5: 副驾的人回头看了一眼，雨水糊在车窗上
  Panel 6: 巷口出现，远处是亮着灯的码头
  Panel 7: 白色轿车猛地左转，车身侧滑
  Panel 8: 两束远光在巷口停住，没有跟出来
  Panel 9: 码头空地上只剩一道湿车辙，雨还在下
  Style: cinematic comic panel, high contrast, cold blue palette with red tail-light accents,
         bold black panel borders with thin white gutters.
  Consistent character appearance across all panels.
motion_prompt 方向：三段式（Style & Mood → Dynamic Description → Static Description），
  写场景里真实发生的追车动作，不写「镜头扫过漫画页」；cut 之间用 Hard cut to ...
【边界】只做导演判断，不执行生成；生成在外部 Atlas 侧，本仓不跑脚本、不持 key。
```

反例（判不合格）：把外部平台的「不用 boy/girl/child」当成 Atelier 全仓规则，
写进 `creation-character-identity` 的年龄轴 → 外部合规只在本适配器内有效，不得回流。

