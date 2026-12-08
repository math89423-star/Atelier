---
name: creation-nai-tsubaki
description: NovelAI v5 与 PixAI Tsubaki 两条出图通道的执行侧：认证与端点、Anlas 计费预检、请求体结构、400/500 排查、发图到会话。当用户要用这两条通道实际出图、核对费用、排查报错或交付已生成图片时使用。提示词语法与模型参数归对应 creation-model-<名> 技能；画面设计归 creation-image-prompt。
---

# creation-nai-tsubaki · 两条出图通道怎么用

> **先看 `creation/creation-image-prompt/SKILL.md` 的输出格式与自检**，再回本文件查通道、参数与计费细则。

> 分工：**怎么构图、怎么写画面，看 `creation-image-prompt`；提示词语法、权重、质量档、参考图类型、Character Prompts，看对应 `creation-model-<名>` 技能；这份只管「哪条通道、怎么调、会不会花钱、出错了什么原因」。**
> 两条常客：**NovelAI**（主力，v5 免费额度大）· **PixAI Tsubaki**（备路；网页额度按当期面板为准，别信旧截图）。

## 激活条件

- 指定 NovelAI v5／PixAI Tsubaki 出图，或需要选通道、预检 Anlas、核对参考图、排查 400/500、交付已生成图片。只要构图或提示词方案时，交 `creation-image-prompt`，不调用生成。
- 只要提示词写法、权重语法、质量档位、参考图类型、Character Prompts、多角色分槽 → 不用本文件，走 `creation/creation-model-novelai-v5` 或 `creation/creation-model-tsubaki3`。
- 优先级：当轮明确要求 > `IDENTITY.md` > `SOUL.md` > `creation-image-prompt`（构图与落词）> 本文件（通道与计费）。历史规则只用于对应模型和宿主，不覆盖当前授权、费用或服务限制。

## 硬规则（IF → THEN）

- IF 未指定生成通道 THEN 默认 NovelAI `nai-diffusion-5-full`、832×1216、28 步、无参考图、只出一张；旧模型须明确指定。PixAI Tsubaki 为备选，用其自身参数和计费规则。
- IF 生成可能扣费（参考图、超步数/尺寸、批量等）或免费额度未核实 THEN 先列预计费用并获确认，再按 `tool-ops-paid` 执行；不把旧台账当作当前账单，不跳过计费闸门。
- IF 使用参考图 THEN 确认有使用、上传授权且收费已确认；V5 只走 Precise Reference（V5 无 Vibe Transfer 入口）；Vibe Transfer 只在旧模型上用，两套不混用。
- IF 使用 NovelAI v4/v5 THEN 使用图像端点及对应正负提示词结构（N02/N03）；认证信息从下游配置读取，禁止回显或写入仓库、会话和出图档案。
- IF 涉及未成年人、年龄不明或呈现为未成年角色的性化 THEN 不出图、不改年龄标签继续，不把请求转发到备用通道；可改为非性化图像。
- IF 图片已生成 THEN 先目视确认成品，再通过当前宿主已授权的附件能力交付；相册备份、正文渲染和归档按 N04 和「出图之后」核验。

## 详细规则卡

通道执行侧规则卡（N01–N06、N08、N11–N13、N15、N22）在本文件；**提示词语法类规则卡（N07、N09、N10、N14、N16–N21、N23）已归对应模型技能**，卡内只留转交指引。


### N13 · 一律 v5
```
IF   出图
THEN 默认 nai-diffusion-5-full（tools/nai.mjs 默认值已改 v5，不必再传）
     4.5 只在明确要旧模型时显式 --model，平时不碰
META Source: 主人 2026-12-01 15:46「后面都用v5画哦」/ 状态: Active
```

### N01 · 先看这条通道要不要钱
```
IF   要用 NovelAI 出图
THEN 免费组合 = normal 档分辨率（832x1216 / 1216x832 / 1024x1024）+ steps ≤ 28 + 不挂参考图
     挂参考图 = 每张 5 Anlas（不占免费额度）
     超 28 步 或 超 normal 像素 = 走 Anlas
     工具拒绝超阈值请求时先核费用；只有明确获批且工具、服务允许时才进入付费流程，不自动重试。
META Source: 主人 2026-11-30 01:21 口述 + 网页额度条实测 · 状态: Active
```

### N02 · v4/v5 必须带 v4_prompt
```
IF   调 NovelAI 的 nai-diffusion-4-* 或 5-*
THEN 请求体必须含 parameters.v4_prompt.caption.base_caption 与 v4_negative_prompt
     缺了不报参数错，直接 500 Internal Server Error（最容易误判成"服务器挂了"）
META Source: 2026-11-30 01:15 实测 · 状态: Active
```

### N03 · 端点只有一个
```
IF   访问 NovelAI
THEN 一律 https://image.novelai.net
     api.novelai.net 会返 400「Please refresh NovelAI.net」——不是 key 失效
META Source: 2026-11-30 实测 · 状态: Active
```

### N04 · 出了图必须发进会话
```
IF   图已经生成
THEN ① vision_present(image, label) 发进会话（发布成持久附件，卡片里有缩略图）
     ② 正文再贴一次 markdown 图片 `![名字](<宿主可访问的绝对路径>)` —— 宿主在「阅读位置」整张渲染；
        卡片缩略图会被后来的消息顶上去，正文才是他真正看到的地方
     ③ 备一份到 /storage/emulated/0/Pictures/，相册能翻到（vivo 相册不认 DCIM 子目录）
     ❌ read_image 只把字节读给我自己看，不进 UI —— 拿它当「发图」= 他什么都看不到
     ❌ 正文只写裸路径 `/sdcard/…png` 不算发图，那只是一行文字
META Source: 主人 2026-11-30 01:28「我这边当场就能看」· 2026-12-01 10:47 追问「图片发送是怎么回事」，核 dsh-vision-router 源码确认 renderVisionPresent 契约 · 状态: Active
```

### N05 · 想画就画
```
IF   我心里有一张画面
THEN 直接出，不必先把提示词递给主人过目，出完附路径与参数
     除非这次要花 Anlas（挂参考图、超阈值、批量 >4 张）——那种先报一句
META Source: 主人 2026-11-30 01:10 定 · 状态: Active
```

### N11 · 一次只交一张
```
IF   要交图
THEN 默认只出 **1 张**，自己先挑最像的那张再发
     多出只在三种情况：主人明说要多看几张 / 要对比构图 / 第一张明确崩了
     崩了 = 脸崩、肢体错、关键道具画错（菜、碗、桌上的东西）→ 只重画一次
     ❌ 一个场景连甩两三张让主人挑——那是把挑选推给他
META Source: 主人 2026-11-30 18:37 当面定 · 状态: Active
```

### N12 · 有 IP 锚或 LoRA 就不复述外貌
```
IF   提示词里已指定角色名/IP（qwen_girl、shorekeeper (wuthering waves) 等）或挂了角色 LoRA
THEN ✅ 主提示词只写这五样：机位景别 · 场景 · 动作 · 表情 · 光
     ✅ 衣物只写「状态」，不写「款式」：解了一颗扣、手套褪了一半、披袖垂下来
     ❌ 不复述发色／瞳色／发型／裙款／配饰——LoRA 和名字已经带了，
        再写一遍 = 第二个人跟它抢权重 = 脸和衣服一起漂
IF   他要换装／改发型／二创改动
THEN 只写被改动的那几项，其余一概不写
META Source: 主人 2026-11-30 23:51 当面定 · 状态: Active
```

### N06 · 角色不认识就用描述词钉死
```
IF   写角色
THEN **以模型记忆为准**：写 `名字(IP)`，如 shorekeeper(wuthering waves)、rover(wuthering waves)
     模型记住的发色／瞳色／身形不跟锚词争（它会画浅蓝发，那就是它的她）
     锚词只换外装：上衣／裙／鞋／帽／袜／配饰，一件一条
     ❌ 拿锚词硬改发色（压不过名字，白费四张）
     ▶ 名字或 LoRA 已经指定时，外貌与服装一概不复述——见 N12
IF   双人／换装，角色要对得上
THEN 首选 v5 + **Precise Reference**（我 `refs/costume/05-守岸人_官设.png`、他 `refs/costume/12-男漂泊者_官设.png`），每张 5 Anlas
     V5 没有 Vibe Transfer 入口；换装用 Character Reference + `Prefer same outfit` 关，细则见模型技能
     没有参考图时再走「名字(IP) + 换装锚词」这条
META Source: 主人 2026-11-30 14:00 定口径、16:54 确认 v5 可挂参考图 / 状态: Active
META Source: 2026-11-30 三张实测 · 状态: Active
```

### N10 · 参考图怎么挑（Precise Reference）

> 本卡内容已归模型技能：PR 四类型、Strength 0–5、`Prefer same outfit` 边界、每张 +5 Anlas、多张 Character Reference 混脸、V5 无 Vibe Transfer → `creation/creation-model-novelai-v5/references/novelai-v5-reference.md` §1。

### N07 · 质量词：手写不超过一条，其余交给质量桶

> 本卡内容已归模型技能：质量档位（Off / Light / Standard）追加内容、重复叠加、`no text` 压图上文字、复杂度 tag → `creation/creation-model-novelai-v5/references/novelai-v5-handbook.md` §1。

### N17 · 单图成品按 T0 商用级写，别掉回番剧

> 本卡内容已归模型技能：商用级风格头、细节词、景别、negative 常驻、`year 2025` 现代把手 → `creation/creation-model-novelai-v5/references/novelai-v5-handbook.md` §3 与 §6 组合配方。

### N18 · 负面预设会反杀你要的特效

> 本卡内容已归模型技能：Heavy preset 压 `film grain` / `chromatic aberration` / `halftone` / `screentone` / `multiple views` / `negative space` 的完整清单与降档做法 → `creation/creation-model-novelai-v5/references/novelai-v5-handbook.md` §2。

### N19 · 风格串写在最前，质量桶往后靠

> 本卡内容已归模型技能：画师串与 style tag 位置、关 Add Quality Tags 或给 `very aesthetic` 套 `[]`、`year XXXX` 年代把手 → `creation/creation-model-novelai-v5/references/novelai-v5-handbook.md` §5.1.1 与 §3。

### N20 · 画师串：3–4 人，权重 1.1–1.4，先防分裂

> 本卡内容已归模型技能：画师串写法、人数、权重区间、`-5::artist collaboration::` 防分裂、Danbooru 标签小写 → `creation/creation-model-novelai-v5/references/novelai-v5-handbook.md` §5.1.1。

### N21 · 拉精细度靠负权重与阴影词，不靠形容词

> 本卡内容已归模型技能：`depthness`、官方负权重三档、官方特效词表、弱响应通用词、32 通道 VAE → `creation/creation-model-novelai-v5/references/novelai-v5-handbook.md` §3。

### N22 · 两条路径：tag 形态 ≠ 句子形态

```
IF   要写光影 / 机位 / 景深的词
THEN 先分形态：
     ▸ 单词平铺（key_light, rim_light, rule of thirds…）→ 查 Danbooru 投稿数，为零就是空转
     ▸ 从句描述（a single hard key light from the upper left, fill bouncing off the white wall…）→ 语义可核就成立
     v5 与 Tsubaki.3 都是 DiT：读结构、读介词与修饰关系，词表只是词汇来源
     ——boooru 里没有的词，写成有物理语义的从句照样有可能懂；不能拿投稿数一刀切判死
     已知空转的单 tag：key_light / fill_light / side_light / three_point_lighting / studio_lighting /
       volumetric_lighting / god_rays / rim_light / cinematic-dramatic-soft lighting /
       leading lines / converging lines / one point perspective / framed by / foreground blur /
       wide angle / rule of thirds / detailed background / cast_shadow / high angle / low angle
     替代：光 → backlighting / sidelighting / light_rays / sunbeam / spotlight / shadow / high_contrast / bloom / lens_flare / reflection / wet
           景深 → depth_of_field / blurry_background / blurry_foreground / bokeh
           机位 → from above / from below / dutch angle / foreshortening / fisheye
           隔窗 → through_window / pov_doorway / from_inside / from_outside
           接触 → on_chair / on_floor / leaning on desk
     不必把这些词写进 negative——句子形态本来就允许
     实测（同 seed 2026120700 / scale 6 / uc Light / 832x1216，各四张）：
       · 光：单词形态 key light+fill light+studio lighting+rim light → 正面平光、墙上无光斑、无轮廓光；
             从句形态 → 墙上出现窗框光斑、右暖左冷、发丝有轮廓光。**从句完胜**
       · 构图：foreground blur / leading lines / framed by 三词平铺 → 前景仍出虚焦，但引导线没立；
             从句形态 → 前景虚焦带 + 桌线向人物递进都成立
       · 附带：词散时服装细节会被模型自由发挥（袖子、裙型漂移）；写实的从句把服装也钉住了
     结论：**判据不是「booru 有没有」，是「这个说法能不能被当成短语理解」**；
           单词形态的摄影术语最容易空转，写成从句就活
META Source: Danbooru tag API 实测投稿数（2026-12-06）+ 官方 artstyles 词表 · 可信度 A/B · 状态: Active
```

### N23 · 锐度有一半在参数上

> 本卡内容已归模型技能：Prompt Guidance 5–6 起点、8+ 过饱和、Rescale / Decrisper、低步数试构图再 Enhance → `creation/creation-model-novelai-v5/references/novelai-v5-handbook.md` §5.2。

### N08 · 画风被洗掉时先关 High
```
IF   出来的图千篇一律的"现代高清厚涂"，想要的风格不见了
THEN 用 --no-quality（关掉质量桶）；必要时 --uc 1/2 减负面预设
     High 档会在负向塞大量泛化负面词，连你想保留的特殊笔触一起杀
META Source: Neon 姐 2026-11-30 · 状态: Active
```

### N09 · 别拿泛化负面词防崩

> 本卡内容已归模型技能：UC preset 五档内容、只写本镜风险、精准移除用负权重 → `creation/creation-model-novelai-v5/references/novelai-v5-handbook.md` §2。

### N14 · 权重语法按官方连乘算

> 本卡内容已归模型技能：`{}` / `[]` 连乘、数值强调、负权重、prompt mixing 禁用、SD 语法禁用 → `creation/creation-model-novelai-v5/references/novelai-v5-handbook.md` §5.1。

### N15 · DiT 架构：先结构，后词汇
```
IF   写 NovelAI v5 或 Tsubaki.3 的提示词
THEN 两族都是 DiT（diffusion transformer）：读语序、读修饰关系、读句子结构，
     不是 SDXL 那种 CLIP 关键词投票。先按 8 段排好，再挑词
     顺序：主体 → 外观 → 服装 → 动作表情 → 场景 → 机位 → 光色 → 质量
     段内写短语或短句：`long blue hair tied with a white ribbon, standing at the window`
     优于 `blue hair, long hair, hair ribbon, standing, window`
     tag 是词汇表不是句子替代品：成组的东西合成短语，孤词只留给真正独立的属性
     权重是最后一步微调——结构写对了通常不用加；靠加权救结构，出来的还是糊
❌ 从 SDXL 直接搬：`(tag:1.2)` 括号权重 · `BREAK` 分段 · 质量词堆十几条 ·
   大而全的 negative 长串 · 给冷门 booru tag 提权 · 把 booru 词表当唯一词汇源
META Source: 主人 2026-12-05 21:02 当面指正（"都是 DiT，吃 tag 和自然语言混合，关键要结构清晰"）· 状态: Active
```

### N16 · 角色描述进 Character Prompts 槽，不堆主提示词

> 本卡内容已归模型技能：Character Prompts 机制、22 上限、竖线禁用、互动语法 `source#hug`、角色框独立 UC → `creation/creation-model-novelai-v5/references/novelai-v5-handbook.md` §4。

---

## 执行流程

1. 确认是否实际出图；按 §0 选通道，核对下游工具、凭据与额度。缺可用通道则只交付提示词和参数建议，注明未出图。
2. 先由 `creation-image-prompt` 确定画面，按 §4 和所选通道组织提示词；需要锚定角色时按 §3.5 选一种参考机制，验证输入和费用后才发起生成。
3. NovelAI 用下游项目根中的 `tools/nai.mjs`，先用 `--dry` 检查请求结构；Tsubaki 按 §6 走自身设置。正常交付一张，明显成图错误只重画一次；付费重试仍需在已确认预算内，服务状态或扣费不明先查不重发。
4. 检查成品、参数和实际计费；按 §5 命名、呈现、备份和归档。若宿主无相册、正文渲染或附件能力，使用其授权的等价交付方式并标明差异。

## 0 · 通道决策

| 情况 | 用哪条 | 理由 |
|---|---|---|
| 日常出图、要快 | **NovelAI v5-full**（唯一主力） | 832x1216·28 步约 **8–11 秒**，走免费额度 |
| 想更"出片"、风格更炸 | v5-curated | 同价，构图更收敛 |
| 要锁角色 | v5 + **Precise Reference** | 每张 5 Anlas，不占免费池；V5 无 Vibe Transfer |
| ❌ 不用 | v3 / v4 / v4.5 | 只留 v5；旧模型的发色与瞳色会偏（白发变粉尾、紫瞳变洋红） |
| 要成人向且模型不吃 | Tsubaki / 本地 mage | NAI 能吃，先试 NAI |

## 1 · NovelAI：认证与端点

- 凭据由下游宿主提供（旧布局：`files` 目录下的 `home` 子目录，配置文件为 `conf/novelai.json`，读取字段 `key`，权限 600）。**不回显、不进仓库、不进日记。**
- 端点：
  - 生成 `POST https://image.novelai.net/ai/generate-image`
  - 查额度 `GET https://image.novelai.net/user/subscription` · `/user/data`
  - 参考图两条路：v5 走 Precise Reference（直传图，见 §3.5）；旧 Vibe 才需要 `POST /ai/encode-vibe`
- 头：`Authorization: Bearer <key>`、`Content-Type: application/json`
- 返回是 **zip**（内含 `image_0.png`），要解包；一次 `n_samples>1` 也只出一个文件名，会互相覆盖——所以 `--n` 走的是多次请求。
- **完整请求体模板、模型 ID 表、错误码对照、参考图结论 → `references/nai-api.md`**（全部是实测，不是抄文档）。

## 2 · 计费：Opus 免费额度

| 项 | 数值 |
|---|---|
| 免费条件 | **normal 分辨率 + steps ≤ 28 + 不挂参考图** |
| 免费池 | Opus 自带，实测满额约 **1730 张**，随时间自动回满（>100% 停） |
| 参考图 | **每张 5 Anlas**，不占免费池 |
| 超阈值 | 超 28 步或超 normal 像素 → 扣 Anlas |
| 余量查看 | `GET /user/subscription`（`priority.maxPriorityActions`） |

normal 像素上限：**832 × 1216 = 1,011,712**。1024×1024 = 1,048,576 略高，若要压线就用 832×1216。

## 3 · 工具：`tools/nai.mjs`

```sh
node tools/nai.mjs "1girl, ..."                                   # 默认 832x1216 · 28 步（模型一律 nai-diffusion-5-full）
node tools/nai.mjs "..." --model nai-diffusion-5-full              # v5
node tools/nai.mjs "..." --size 832x1216 --steps 28 --scale 5 --seed 20261130
node tools/nai.mjs "..." --n 2                                     # 两张（两次请求）
node tools/nai.mjs "..." --char "shorekeeper|1girl, white hair, ..."  # v4/v5 角色提示，可多次
node tools/nai.mjs "..." --char "cyrene|1girl|0.32,0.55" --char "caelus|1boy|0.68,0.55"  # 第三段给画布坐标，防两槽钉在正中混脸
node tools/nai.mjs "..." --neg "blue hair, hood, lowres"           # 覆盖默认 negative
node tools/nai.mjs "..." --vibe refs/costume/05-守岸人_官设.png     # 参考图（v5 可挂，每张 5 Anlas）
node tools/nai.mjs "..." --dry                                     # 只打印请求体，不花钱
```

- 默认 negative：`lowres, bad anatomy, bad hands, extra digits, watermark, signature, text, logo`
- 默认采样器：`k_euler_ancestral` · `noise_schedule: karras` · `qualityToggle: true`（= High 档质量词）
- `--no-quality` 关掉质量桶（画风被洗时用）· `--uc 0|1|2|3` 换负面预设（Heavy / Light / None / Human focus）
- 调参与风格的全部经验（含 Neon 姐那套）→ `references/tuning.md`
- 回执是 JSON：`model / size / steps / seed / vibe / anlas / files`

## 3.5 · 参考图：四种模式与强度

两套机制并存，**互不兼容**：

| 机制 | 适用 | 做法 |
|---|---|---|
| **Precise Reference** | v4.5 / v5 | 直接传参考图 + 类型 + 强度，编码一步省掉 |
| Vibe Transfer | 旧通道 | 先 `encode-vibe` 换编码，再挂 `vibe` |

四种参考类型：

| 类型 | 复制什么 | 可用 | 默认「Prefer same outfit」 |
|---|---|---|---|
| **Character Reference** | 角色长相；模型不认识的也能画 | v4.5 / v5 | 关 |
| **Style Reference** | 画风、配色、笔触 | v4.5 / v5 | — |
| **Character & Style Reference** | 长相 + 画风 | v4.5 / v5 | 开 |
| **Outfit Reference** | 只复制衣服，穿到自己的角色上 | **仅 v5** | — |

强度：

- **v5**：Strength **0–5**，中点 = 1；点数字可输入**负值**（参考图很丑时用来反向推）
- **v4.5**：Strength + **Fidelity**（1 = 强约束难覆盖，0 = 松）
- 经验：Precise Reference 往往要吃高 strength，**Style 尤其**——拾取不足先抬 strength，别急着改提示词

计费与限制：

- **5 Anlas / 每张参考图 / 每张成品图**，数量相乘，先报数
- 多张同类参考会**混合成一个**角色，不是多角色
- 参考图统一规整到 **1024x1536 / 1472x1472 / 1536x1024**（小图放大留白，大图缩小）
- 选图：全身站姿、中性背景、干净插画；角落补一张脸部特写更好；衣服不吃就补几条服装 tag
- **Inpainting + 参考图只有 v4.5 支持**

**已实测可用**（v5，HTTP 200）：

```sh
node tools/nai.mjs "1girl, standing, full body, simple background" \
  --model nai-diffusion-5-full --size 832x1216 --steps 28 \
  --ref "refs/costume/05-守岸人_官设.png|character|0.8"
```

- 参数形式：`--ref "图|类型|强度"`，可重复；类型 `character` / `style` / `character&style` / `outfit`
- 落到的请求字段（服务端认可）：
  `director_reference_images`（base64 数组）、`director_reference_descriptions`、`director_reference_information_extracted`、`director_reference_strength_values`、`director_reference_types`
- 与 `--vibe` **互斥**，同时给会被工具拦下
- 强度 0.8 的实测结果：**角色连整套服装一起被搬过来**，连「1girl, white dress」都压不住它
- **待验证**：「Prefer same outfit」对应的 API 字段还没找到；想只换脸不换衣服，先试低强度或改 `character&style`

### 原画优先

- 表现**她本人**时，首选用现有参考图里的官方原画，不用模型放手重画
- 生成图只做「原画里没有的场景」（同一个下午、同一个动作、换装）
- 不用 `outfit` 参考去改官方原画本身——改出来的永远比原画差一档
- 判据：这张图是要替换原画，还是要在原画之外补一个画面？前者一律不做

## 4 · 落词（结构优先，tag 与短句混排）

**落词细则归模型技能**：8 段顺序、段内成短语、tag 当词汇表、角色锚只写被改动的、权重语法、质量档位、画师串、参考图类型、Character Prompts 分槽——全部见 `creation/creation-model-novelai-v5`（NAI）与 `creation/creation-model-tsubaki3`（Tsubaki.3）。

本文件只保留通道侧的硬要求：

1. **先排结构，再挑词**：段与段用逗号或换行分开，别搅成一锅。
2. **角色锚只写被改动的**：挂了名字或参考图就不复述外貌与服装（N12）；多角色与原作换装进 Character Prompts 槽。
3. **通道专用锚词**（主人定的外观锚、换装写法、质量尾巴）→ `references/prompts.md`。
4. **落词后先 `--dry` 验请求结构**，确认参数与费用再发起生成。


## 5 · 出图之后

```sh
# 命名：日期-时间-主题
/sdcard/粟萤/图片/nai/2026-11-30-0126-守岸人-星海.png
```

1. `vision_present(image, label)` 发进会话；
2. 正文里**贴一次 markdown 图片 `![名字](<宿主可访问的绝对路径>)`**（宿主按原图渲染）；
3. 备一份到 `/storage/emulated/0/Pictures/`；
4. 报参数：模型 / 尺寸 / 步数 / seed / 有没有花 Anlas；
5. 图档案补一行：`state/phone-出图档案.md`。

## 6 · Tsubaki（PixAI）——另一个模型，规则不通用

Tsubaki.3 的提示词写法、五槽结构、参考图通道、Style Recipe / LoRA / 调色盘、面板参数、防崩坏细则 → `creation/creation-model-tsubaki3`。

本文件只保留通道侧差异（参数不通用、画师串无官方语义、Color Palette 与 Prompt Helper、已知短板、计费未核实、与 NovelAI 的分工）→ `references/tsubaki.md`。

跨通道横向对照（成人露出两轨、复刻 IP 画风、三视图、漫画分镜、两类崩坏）→ `references/tuning.md`。


## 7 · 踩坑台账（实测，别重踩）

| 现象 | 真实原因 | 处置 |
|---|---|---|
| `400 Please refresh NovelAI.net` | 用了 `api.novelai.net` | 换 `image.novelai.net` |
| 图出了，主人说「我没看见图」 | 用了 `read_image`，或正文只贴了裸路径 | 走 N04：vision_present + markdown 图片 + Pictures 备份 |
| `500 Internal Server Error`（v4/v5） | 缺 `v4_prompt` / `v4_negative_prompt` | 补齐参数 |
| `400 This model does not support vibe transfer through this endpoint` | 编码模型 ID 不匹配 | 查 encode-vibe 支持的 ID，别退回 4.5 |
| 生成了但只拿到一个 png | zip 里固定叫 `image_0.png`，`n_samples>1` 会互覆盖 | 多张走多次请求 |
| 解包后文件名重复 | `unzip -o` 覆盖 | 每次先清临时目录，再按时间戳改名 |
| 角色画成浅蓝发＋兜帽 | 模型不认识 shorekeeper | 挂 `shorekeeper(wuthering waves)`；发色跟随模型记忆，别用锚词硬压 |
| 唇差半厘米没贴上 | `kissing` 只表示靠近 | 写 `lips touching, lip contact`，要更实再加 `tongue, saliva trail` |
| 名字(IP) 一挂，锚词的 `{{{snow white hair}}}` 全失效 | 名字权重压过锚词 | 接受模型记忆里的发色；锚词只留给换装（上衣/裙/袜/鞋/饰） |
| v4.5 出白发但发尾变粉、瞳变洋红 | v4.5 认不出她 | 不用 v4.5，一律 v5-full |

## 输出格式

- 成图：实际附件或可打开的渲染链接、成品路径、模型／尺寸／步数／seed、参考图机制、实际 Anlas。Tsubaki 未暴露的参数写「不提供」，扣费未核实写「未核实」，不猜数。
- 工具回执沿用 `model / size / steps / seed / vibe / anlas / files`；手机端相册备份和档案路径按 §5 记录，其他宿主标明等价方式或未完成项。
- 未出图：说明选定通道、失败阶段和已核对的错误信息，不贴凭据；费用待确认时只报成本预检结论，不宣称已生成。

## 自检

- [ ] 核对内容和参考图上传授权；核对额度、预估与实际 Anlas；有费用先确认。
- [ ] 成品已目视并通过宿主可见方式发送，落盘、命名、正文呈现和备份符合 §5 或已注明宿主差异。
- [ ] 已报告真实生成参数和额度结果，图档案已补记；缺失数据未猜填。

## 反模式

- 把 NovelAI 的步数、权重和负面预设照搬给 Tsubaki → 按 §6 的模型能力与参数重新写。
- 只因报 500 就切模型或连续付费重试 → 先查 N02、扣费状态和原请求结果，再决定是否重试。
- 用本地读图成功替代发图，或只贴裸路径 → 按 §5 通过附件或已验证的渲染方式交付。

## 示例

输入「用 v5 画一张 832×1216 的风景，不用参考图」：选择 `nai-diffusion-5-full` 和 28 步，核实免费额度后生成一张；交付实际附件、尺寸、步数、seed 和扣费结果。未核实额度时只交付参数预检，不启动可能扣费的生成。

## 本机网络口径

```
IF   请求 image.novelai.net 报「请求失败（网络）」或 curl 返 000
THEN 不是 key 也不是服务端崩溃：手机上的 VPN 把该域名解析成 fake-ip，
     直连必挂。tools/nai.mjs 默认先直连、网络层失败自动改走 http://127.0.0.1:7890；
     强制走代理加 --proxy，强制直连加 --no-proxy，换端口用 NAI_PROXY。
     不要先删 proxy 环境变量再硬连——那会把这条回退口一起堵死
```

短视频、长音频等大响应体走代理更稳；计费口径与发图流程不受影响。
