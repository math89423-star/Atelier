---
name: pixai
description: creation-video-prompt 的 PixAI 分支，写 PixAI 视频生成提示词（Tsubaki Video / Flash、V4.0 Preview / Lite、V3.2、V3.0 HC / Flash、V2.7），覆盖 @image 参考堆叠、时间分块、相机动词、台词与 SFX 格式、漫画条模式、迭代循环与五类失败修法。当目标引擎是 PixAI 视频 / PixAI I2V，或用户提到椿 / Tsubaki 视频 / PixAI 视频模型时读本文件。
---

# PixAI Video Prompting（creation-video-prompt 的 PixAI 分支）

> 职责边界：本文件只编译 PixAI 视频的参考素材、时间分块、运镜与声音字段，不与 MiniMax H3 格式混用。内容分级归 `creation-video-nsfw`；静图提示词归 `creation-image-prompt`。
>
> 兼容性：纯本地文件，无需 API。来源见文末「依据」。

## 激活条件

| IF | THEN |
| --- | --- |
| 目标引擎是 PixAI 视频 / PixAI I2V | 按本文件出稿 |
| 用户提「椿 / Tsubaki 视频 / PixAI 视频模型」 | 按本文件出稿，先按 §1 命名澄清确认是视频线而非图像线 |
| 目标引擎是 MiniMax H3 | 不用本文件，走 `references/h3/h3.md` |
| 要写图像提示词（Tsubaki.1/.2/.3） | 走 `creation-image-prompt` 的引擎分支 |
| API 自动化出视频 | 本文件不支持：PixAI API 不提供视频生成 |

## 命名澄清

| 名称 | 是什么 |
| --- | --- |
| Tsubaki / 椿（Tsubaki.3 最新） | PixAI 的**图像**旗舰模型（漫画分页、版面文字、光照叙事、角色一致性） |
| `Tsubaki Video` / `Tsubaki Video Flash` | **视频**模型：界面（專業档）已上线，标 NEW，多图参考 + 支持音频；官方周报确认存在，docs/blog 尚无专页 |
| V4.0 Lite Preview / V4.0 Preview / V3.2 / V3.0 Lite / V2.7 | 同档其他视频模型 |

| IF | THEN |
| --- | --- |
| 官方没出 Tsubaki Video 专页 | 按 v4.0 家族口径处理（多图参考 + 音频）；时长档位与模式名以界面为准（本项目取宽松上限 15s） |
| 界面文案与本文冲突 | 以界面为准，并回写本文件 |

## 型号分叉（同一框架，这三项必按型号改）

同一套框架（自然语言导演腔 + `[0-Xs]` beat + 真动词运镜 + 台词/SFX 行）全线通用；下表写错就是白跑。

| 项 | Tsubaki Video / Flash | V4.0 Preview / Lite | V3.2 | V3.0 Lite | V2.7 (HD) |
| --- | --- | --- | --- | --- | --- |
| 参考图语义 | 多图参考（语义锚，同 v4 家族） | 语义锚（`@image1`，非首帧）；多图 + 参考视频；Keyframe 与 Multi-Reference 互斥 | 首/尾帧锁帧 | 首/尾帧锁帧 | 仅首帧 |
| 时长上限 | 以界面为准（本项目取 15s） | 15s | 10s | 10s | 10s |
| 音频 | 支持（Voice 三段式） | 支持（Voice 三段式） | 支持（配音） | 无音频 → 台词改口型提示 | 无音频 → 台词改口型提示 |
| 运镜写法 | 写进提示词 | 写进提示词 | 写进提示词 | 写进提示词 | 用相机下拉，正文不写运镜 |
| 提示词预算 | 5000 tokens（界面实测上限），按 token 写满 | ≤2000 字符 | ≤2000 字符 | ≤2000 字符 | ≤2000 字符 |

本项目已实现型号级校准（时长夹取 / Voice→口型 / 删运镜句），并在镜卡显示「调整」提示；交付前对着这张表再核一遍。

## 硬规则（IF → THEN）

| IF | THEN |
| --- | --- |
| 出稿前 | 先定型号，再按下表核对参考图语义、时长上限、音频、运镜写法、提示词预算 |
| 提示词预算 | Tsubaki Video 按 token 写满；v4.0 / v3.x 按 ≤2000 字符收；两套不混用 |
| 已有输入图 | 不复述画面里已有的细节（那是「描述」不是「导演」）；只留一句身份锚 |
| 报台词 | 逐字照抄剧本，不让 AI 转写时改写语气 |
| 写台词原文 | 用原语言字符（中日韩原文；日文用 `「」`），绝不写罗马字 |
| 过渡 | 要溶解必须给可动画物理介质（镜子/窗帘/花瓣），否则一律被当硬切 |
| 超现实 | 直说 `this is a dream, no physical realism needed`，否则模型自造水/地板来圆 |
| 交付 | 标清用的是 Start Frame 还是 `@image1` 参考图 |

## 选型

| 模型 | 强项 | 时长 | 参考输入 | 备注 |
| --- | --- | --- | --- | --- |
| `V4.0 Preview` | 旗舰：运动质量/相机控制/一致性最强 | 5-15s | 多图（≤6）+ 参考视频（≤3） | Multi-Reference 独占 |
| `V4.0 Lite Preview` | 同能力更便宜 | 5-15s | 同上 | 草稿与迭代首选 |
| `V3.2` | 提示词遵循最好，唯一支持语音/音效生成 | 5/10s | 首/尾帧 | 有声片、台词片用它 |
| `V3.0 (High Consistency)` | 角色/画风锁得最死 | 5/10s | 首/尾帧 | 配 9 个舞蹈预设；动作偏稳 |
| `V3.0 (Flash)` | 最快最省 | 5/10s | 首/尾帧 | 批量试结构 |
| `V2.7 (High Dynamics)` | 电影感运镜，独立相机下拉 | 5/10s | 仅首帧 | 大动作、镜头感 |

迭代循环：LLM 起草 → 便宜模型试（v4.0 Lite / v2.7）→ **读失败原因，不读提示词** → v4.0 Preview 出终稿。

## 参考图机制

v4.0 系列的参考图不是首帧，是身份语义锚：身份（发色/瞳色/服装/标志配饰）与姿势/环境解耦，动作完全由提示词驱动。v3.x 及更早把参考图当第一帧锁死。

| 想要 | 用哪个槽 |
| --- | --- |
| 锁死开场构图与姿势（本项目单图动画默认） | Start Frame（Keyframe 模式） |
| 角色跑到新场景/新姿势，只保身份 | `@image1` 参考图（Multi-Reference 模式） |
| 借运镜与节奏，不借内容 | `@video1-3`（≤3 段，合计 ≤15s，mp4 ≤50MB） |
| 借音色或音乐气质 | `@audio1-3` |

| IF | THEN |
| --- | --- |
| 选参考图数量 | ≤6 张，2-3 张最好（官方实测 4 张比 6 张更锐：每多一张都是对长相的又一次投票，模型会平均化） |
| 选模式 | Keyframe 与 Multi-Reference 互斥，一次只选一种 |
| 分图指代 | 提示词用 `@image1` `@image2`；角色/场景/服装分图时写清谁用哪张：`She stands in the scene from @image2, wearing the outfit from @image1.` |

本项目映射：分镜页「首帧」两种用法都支持（① 构图不变 → Start Frame；② 只保角色、动作自由 → `@image1`）。

## 提示词结构

四层：`Subject（身份锚，一句带过）+ Motion（动作，灵魂）+ Environment（环境与光）+ Camera（运镜，可选）`。

时间分块（混用是多镜变幻灯片的头号原因）：

```text
[0-1.2s] ...         ← beat 结构：同一镜内的节拍流动（连续长镜用这个）
[Scene 1: 0-3s] ...  ← framing 结构：告诉模型在这里切镜（多镜用这个）
```

| IF | THEN |
| --- | --- |
| 单镜连续（本项目「一镜一段视频」） | 用 `[0-<时长>s]` 一条 beat 包住整段，或按节拍拆多条 beat |
| 多镜切 | `[Scene 1: 0-3s]` / `[Scene 2: 3-8s]`，每段各自写构图与运镜 |
| 写每拍 | 只放一个主体 + 一个动作 + 一个环境元素（堆元素 = 视觉噪音） |

写作习惯：

| IF | THEN |
| --- | --- |
| 定文体 | 像导演不像小说：短陈述句，一句一事实（`Hair flutters slightly. Fixed shot. Eyes blink slowly.`） |
| 写运镜 | 用真动词：`pushes in / pulls back / tilts up / drifts / orbits / pans / dollies`；不写 `zoom in`、不写 `the camera moves` |
| 排顺序 | 用连接词 `then` / `and`；没有连接词模型会把一切压成一个静态瞬间 |
| 挑句子 | 只写会变的东西；静止外观描写整段删掉，否则出静帧 |

相机动词（照抄）：

| 意图 | 写法 |
| --- | --- |
| 情绪推进 | `camera slowly pushes in from medium to close-up` |
| 交代环境 | `camera pulls back to reveal the whole room` |
| 横扫 | `camera pans smoothly from left to right across the scene` |
| 自下而上 | `camera tilts up from her feet to her face` |
| 环绕展示 | `camera orbits the subject in a slow clockwise motion` |
| 跟随 | `camera tracks alongside as she walks` |
| 升到大远景 | `camera cranes up from ground level to a high wide view` |
| 滑轨推进 | `smooth dolly shot moving forward while maintaining focus` |

## 声音与台词

| IF | THEN |
| --- | --- |
| 写台词 | 三段式 `音色描述 — 情绪 — 原文`，例 `Voice — shy, warm and slightly trembling: 「あの……お昼、一緒に行かない？」` |
| 写 SFX | 用破折号串：`SFX: heavy rain — thunder rumbling — silence — a single heartbeat`；写成一整段描述效果最差 |
| 选 Add Audio | `ON`（选语言，台词写进提示词框，生成配音并同步）/ `SE Only`（只要音效）/ `OFF`（全静音） |

## 漫画条模式

```text
From left to right, top to bottom, present this as a comic strip.
Add special sound effects for scene transitions.
```

多格动态漫画：面板会动、带转场。配合 PixAI Edit Pro 排版 → 导出单张漫画页 → 交给视频模型活起来。

## 五类失败与修法

| 症状 | 病因 | 修法 |
| --- | --- | --- |
| 出现参考图没有的特征（凭空长尾巴/加领结） | 起草 LLM 自己脑补 | 对着图逐句删掉图里看不见的特征 |
| 出静帧、不动 | 在「描述」而不是「导演」 | 删描写句，只留会变的东西 + 动词 |
| 画面过载、乱 | 一帧里堆了十几个元素 | 每拍限：一主体 + 一动作 + 一环境元素 |
| 模型自造物理（凭空出现水池） | 没点明超现实 | 直说 `this is a dream, no physical realism needed` |
| 要溶解却每次硬切 | 过渡没给桥 | 给可动画物理介质（镜子/帘子/花瓣） |

## 内容模式与素材限制

| IF | THEN |
| --- | --- |
| 选择内容模式 | 核对当前账户与模型的实际选项，以 `references/pixai/model-lineup.md` 的模式与模型区分为准；输入参考图也须符合所选模式的限制 |
| 走 `Normal` 档 | 仅限 SFW（适合公开场合的内容） |
| 需要判定视频内容分级 | 转 `creation-video-nsfw`，本分支不定义分级 |
| `V4.0 Preview` 不支持该内容 | 采用所选模型和模式明确支持的内容及素材；仍不支持则停止该版本 |

## 硬限制

| 项 | 限制 |
| --- | --- |
| 单次时长 | v4.0 系列 5-15s；v3.x 与 v2.7 只有 5s / 10s |
| 参考图 | ≤6 张（实测 2-3 张最优） |
| 参考视频 | ≤3 段，单段 ≤50MB / ≤15s，合计 ≤15s |
| 参考音频 | ≤3 段 |
| 模式互斥 | Keyframe（首/尾帧）与 Multi-Reference 互斥 |
| 提示词长度 | Tsubaki Video / Flash 5000 tokens；v4.0 Preview / Lite 与 v3.x ≤2000 字符 |
| 会员门槛 | 视频功能需 Starter+（Normal）；Enhanced 需 Plus+ |
| 成本与耗时 | 起步约 16,000 credits，单次 1-5 分钟 |

## API 现状

| IF | THEN |
| --- | --- |
| 要 API 出视频 | 不支持：官方 Limits 原文 `Video generation is not supported.`；Tsubaki Video 只能走网页/App，出稿 → 人工粘贴 |
| 要 API 出图 | 可用：`https://api.pixai.art`，`POST /v2/image/create` → `GET /v1/task/{taskId}` → `GET /v1/media/{mediaId}/image`；`Bearer` 鉴权；每账号 10 个 waiting；轮询 ≥1.5s；媒体不长期保存；白名单目前 Tsubaki.2 |
| 要自动化视频 | 换执行侧（火山方舟 Seedance 系列有首帧/首尾帧生视频 API，24fps、4-30s），或等 PixAI 开放；细节见 `references/pixai/api-status.md` |

## 本项目落点

| 项 | 规则 |
| --- | --- |
| 引擎切换 | 导演页组装时 `pixai` 出本格式，`h3` 出 MiniMax 格式 |
| 字段映射 | `duty_en` → 动作句；`camera.movement` → 相机动词短语；`duration_s` → `[0-Xs]`；`sound` → Voice 行；首帧 → Start Frame 或 `@image1` |
| 出稿后 | 人工审：读失败、不读提示词（看结果差在哪，再改对应那一句） |
| 多图参考 | 分镜 images 中 kind=ref/last 的图（每项可选 role/desc）按 `@image2` 起排出，beat 自动追加 Carry 句；含首帧一镜最多 6 张，超了只取前 6；有额外参考自动切 Multi-Reference；role 词表 character/outfit/style/face/pose/scene/prop（last 默认 ending） |

## OSS 增补（shortfilm-prompts 蒸馏）

详见 `references/pixai/oss-5stage-and-negative.md`；本节只留可执行纪律。

| IF | THEN |
| --- | --- |
| 排段 | 5 段顺序不乱：`Core theme | Character & scene | Atmosphere & look | Camera rules | Storyboard` |
| 单镜 | StyleA per-second（Action+Camera+VFX） |
| 多镜 | StyleB per-shot（Shot size+Composition+Camera move+Action） |
| 用形容词 | Rule1 禁词：epic/stunning/perfect/handsome/4K/HD/texture-rich/cinematic/movie-quality；替换成机身 + 镜头 + 物理细节；自检挑 3 个形容词，不能成像就删 |
| 定机身 | 大场 `IMAX + Panavision C-series (35mm, f/4)`；硬科幻 `Sony Venice + Canon K-35`；Noir `Kodak 35mm bleach-bypass`；人像 `Canon EF 85mm f/1.2`；动漫转真人 `ARRI Alexa + vintage primes` |
| 写 beat | 每 beat = Action+Camera+Sound 三行；例 `0-2s hook + 2-8s confrontation + 8-12s cliff`；竖屏加 `faces upper-middle, 9:16` |
| 治塑料感 | Rule5 ≥2 残缺：每主体至少 2 处不完美锚（matte 磨损/油光/伤痕/线头） |
| 收结尾 | Rule6 空结尾：末行声明不发生什么，`No dialogue. No explosion. No blinding light. Just {{subject}}{{action}}, {{env}}.`；无 negative 栏的模型用此正向护栏代替 |
| 路由 negative | 有栏（Veo/Kling/Wan/Hailuo）贴 canonical 逗号块不加 no/don't；Runway 禁 `no X`（会招 X）；Seedance 消费端无框则折叠进正向；单 ≤15s、多 ≤8 镜，超了重拆 |

## 执行流程

1. 先定型号，按型号分叉表确认参考图、时长、音频与运镜写法。
2. 选参考图通道，写清 @image 语义锚。
3. 按时间分块写动作与镜头，补 Voice/SFX。
4. 套五类失败修法迭代，不改用户方向。
5. 过 `## 自检` 后交付。

## 输出格式

```text
【PixAI 提示词】型号 / 参考图 / 时间分块 / Voice-SFX
【参数】时长、比例、音频、运镜
【迭代】五类失败对应修法
```

## 自检

- [ ] 型号已定，五项分叉已核
- [ ] 参考图槽选对（Start Frame / `@image1`）
- [ ] beat 与 framing 未混用
- [ ] 每拍一主体 + 一动作 + 一环境元素
- [ ] 相机动词为真动词
- [ ] 台词原文字符、逐字
- [ ] 过渡有桥、超现实已点明
- [ ] 提示词预算按型号
- [ ] 10 项 OSS 自检：5 段齐 / 机身镜头 / 呼吸原句 / Sound 原句 / ≥2 残缺 / 空结尾 / 无禁词 / 无 IP 或加警告 / negative 已路由 / 时长镜数合法

## 反模式

- IF 给 Tsubaki 出稿却按 2000 字符收 THEN 判不合格。
- IF 把 `@image1` 当首帧写 THEN 判废。
- IF Keyframe 与 Multi-Reference 同时用 THEN 判不合格。
- IF 复述画面已有细节 THEN 判「描述」不是「导演」。
- IF 台词写罗马字 THEN 判废。
- IF 参考图堆到 6 张还嫌不够 THEN 判不合格：2-3 张最优。

## 依据

- `https://docs.pixai.art/docs/tools/video`（核心设置、模型表、运动提示词建议）
- `https://blog.pixai.art/en/how-to-prompt-pixai-v4-0-preview/`（参考图机制、时间分块、语音格式、迭代循环、五类失败）
- `https://blog.pixai.art/en/pixai-image-to-video-tutorial-model-guide-prompt-writing/`（六模型对比、面板设置、四层提示词、相机动词表）
- `https://blog.pixai.art/en/tsubaki-3-prompt-guide/`（Tsubaki.3 图像侧提示词）

配套：`references/pixai/model-lineup.md`（模型/设置细节）、`references/pixai/v4-preview-field-guide.md`（实战教程精编 + 可抄示例）。
