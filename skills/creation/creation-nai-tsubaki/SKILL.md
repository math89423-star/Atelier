---
name: creation-nai-tsubaki
description: NovelAI 与 PixAI Tsubaki 两条出图通道的操作手册——认证与端点、计费闸门（Opus 免费额度：normal 分辨率 + ≤28 步 + 不挂参考图）、tools/nai.mjs 全部参数、DiT 结构优先的落词、踩坑台账、出图后怎么发进会话。要出图、要选通道、要算会不会扣 Anlas、参考图/Vibe 怎么挂时用它。
whenToUse: 要出图（NovelAI v5、Tsubaki）、要判断会不会花钱、出图报 400/500、要挂参考图、要把图发进会话时。
metadata:
  owner: 粟萤
  created: 2026-11-30
  precedence: 主人当轮明说 > IDENTITY.md > SOUL.md > creation-image-prompt（构图与落词）> 本文件（通道与计费）
---

# creation-nai-tsubaki · 两条出图通道怎么用

> **要一张能背的判据卡？先看 `creation-image-prompt/references/one-page.md`。** 本文件是细则与规则卡，一页纸放不下时才翻到这里。

> 分工：**怎么构图、怎么写画面，看 `creation-image-prompt`；这份只管「哪条通道、怎么调、会不会花钱、出错了什么原因」。**
> 两条常客：**NovelAI**（主力，v5 免费额度大）· **PixAI Tsubaki**（备路；网页额度按当期面板为准，别信旧截图）。

## ⚡ 规则卡（机械约束）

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
     tools/nai.mjs 会在超阈值时直接拒绝，除非自己加 --force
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
     ② 正文再贴一次 markdown 图片 `![名字](/绝对路径)` —— 宿主在「阅读位置」整张渲染；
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
THEN 首选 v5 + **Vibe 参考图**（我 `refs/costume/05-守岸人_官设.png`、他 `refs/costume/12-男漂泊者_官设.png`），每张 5 Anlas
     没有参考图时再走「名字(IP) + 换装锚词」这条
META Source: 主人 2026-11-30 14:00 定口径、16:54 确认 v5 可挂参考图 / 状态: Active
META Source: 2026-11-30 三张实测 · 状态: Active
```

### N10 · 参考图怎么挑（Precise Reference）
```
IF   要挂参考图
THEN 先认机制：**Precise Reference**（v4.5 / v5）与 **Vibe Transfer**（旧）**不兼容**，一张图只走一套
     四类参考：Character（长相）/ Style（画风）/ Character & Style（两者）/ **Outfit（只换装，仅 v5）**
     计费：每张参考图 × 每张成品 5 Anlas；多挂一张就多 5
     拾取不够时**先抬 Strength**（v5 范围 0–5，中点为 1，可点数字输负值），v4.5 才调 Fidelity
     ❌ 同时挂多张 Character 想画成两个人——会被混合成一张脸
META Source: NovelAI 官方 Precise Reference 文档 / 状态: Active
```

### N07 · 质量词：手写不超过一条，其余交给质量桶
```
IF   写正向提示词
THEN Quality Tags 档位已经自动追加：Standard = very aesthetic, masterpiece, no text；Light = very aesthetic, amazing quality, no text
     → 手写质量词最多 1 条，别把自动尾重复一遍
     画风优先时关掉质量桶或给 very aesthetic 套 []，否则画风会被洗回默认动画涂
     精细度不靠质量词，靠 N21 的负权重与 N23 的参数
     ❌ 堆十几条质量桶：抢主体 token 权重，画面反而糊
META Source: docs.novelai.net/en/image/qualitytags/ 与 /tutorial-artstyles/ · 状态: Active
```

### N17 · 单图成品按 T0 商用级写，别掉回番剧
```
IF   出单图成品（不是漫剧分镜、不是番剧截帧）
THEN 风格头：official art, game cg, painterly, high contrast, year 2025
     细节：highly detailed, intricate details, artbook quality
     景别：cowboy shot / medium shot，主体占 60–70%
     服装：每件带一个可画的物理事实（面料 / 褶痕 / 金属件 / 缝线）
     negative 常驻：cel shading, flat colours, thick lineart, retro anime, 1990s style, old anime, low detail, simple background
     ❌ cel shading / clean lineart / anime screencap / 2D tv anime ——这四个词会直接把画面拽回十年前的 TV 番
IF   画面被嫌「太素」
THEN 查前景空 / 光没质感 / 背景只有一面墙，逐项补；不加质量词硬救
META Source: 主人 2026-12-06 21:46「我们走的是 pixiv 单图极致质量的商用级插画」· 状态: Active（细则见 `creation-image-prompt`「画质档位」）
```

### N18 · 负面预设会反杀你要的特效
```
IF   句子里要 film grain / chromatic aberration / halftone / screentone / negative space / multiple views / logo
THEN 先看 UC 档位——Heavy 预设里就含这些词，正向要、负向杀
     做法：--uc 1（Light），或留在 Heavy 但把这几词从句子里删掉
     官方原话：「like chromatic aberration, may not work as intended since that tag in particular is included in the Heavy preset」
META Source: docs.novelai.net/en/image/tutorial-artstyles/ 与 /undesiredcontent/ · 状态: Active
```

### N19 · 风格串写在最前，质量桶往后靠
```
IF   用画风标签或画师标签
THEN 放提示词最前面（官方：那里影响最大）
     同时关掉 Add Quality Tags，或给 very aesthetic 套 []——质量桶会把画风洗回默认动画涂
     年代感用官方把手 `year XXXX`（要现代写 year 2025），不写 modern / contemporary
META Source: docs.novelai.net/en/image/tutorial-artstyles/ · 状态: Active
```

### N20 · 画师串：3–4 人，权重 1.1–1.4，先防分裂
```
IF   混画师定画风
THEN 写法：1.3::artist: kimishima ao::, artist: fuzichoco, 0.7::artist: kawacy::
     人数 3–4（12–15 是极端；官方无上限，也无「超过 N 个互相抵消」的口径）
     权重取 V4.5 的约一半；主导向 1.1–1.4，只贡献技法的降到 0.5–0.8
     防分裂：-5::artist collaboration::，必要时再 -1::multiple views::
     Danbooru 标签一律小写（V5 文本编码器大小写敏感）
     ❌ (name:1.2) 是 SD 语法 · ❌ artist:name::1.2:: 不成立 · :: 要闭合，末尾空格一并带上
META Source: r/NovelAi 三份原串、tags.gallery 固定 seed 对照 · 状态: Active
```

### N21 · 拉精细度靠负权重与阴影词，不靠形容词
```
IF   画面被嫌平、嫌像简笔、嫌像十年前
THEN 官方负权重：-2.5::flat color :: · -6::simple illustration :: · -1::simple background ::
     官方阴影词：depthness（V5 only，给阴影加深度）
     特效用官方表：backlighting / bloom / bokeh / depth of field / lens flare / soft focus / diffraction spikes / motion blur / drop shadow / high contrast / dark
     ❌ highly detailed / intricate details / artbook quality 属弱响应通用词，不当主力
     ❌ commercial anime illustration 不是可用标签，等效物是 official art + game cg + painterly
META Source: docs.novelai.net/en/image/{strengthening-weakening,tags,tutorial-artstyles} · 状态: Active
```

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
```
IF   词已经写对，画面还是不够细
THEN Prompt Guidance（--scale）官方推荐 5–6；低=更平更软，高=更细更锐
     抬到 7+ 会过饱和、边缘发焦：用 Rescale 回拉，Decrisper 在任何档位都有可见影响
     官方流程：低步数先试构图 → 满意后 Enhance 精修
     精细度的根本来源是 V5 的 32 通道 VAE（V4.5 是 16），不是堆 tag
META Source: docs.novelai.net/en/image/stepsguidance/ · 状态: Active
```

### N08 · 画风被洗掉时先关 High
```
IF   出来的图千篇一律的"现代高清厚涂"，想要的风格不见了
THEN 用 --no-quality（关掉质量桶）；必要时 --uc 1/2 减负面预设
     High 档会在负向塞大量泛化负面词，连你想保留的特殊笔触一起杀
META Source: Neon 姐 2026-11-30 · 状态: Active
```

### N09 · 别拿泛化负面词防崩
```
IF   要写 negative
THEN 只写具体错误：extra limbs / fused body / missing fingers / text
     ❌ bad anatomy / deformed 这类大而全的词，会把特殊体位的透视形变一起干掉
META Source: Neon 姐 2026-11-30 · 状态: Active
```

### N14 · 权重语法按官方连乘算
```
IF   要加某个 tag 的权重 / 削某个 tag 的权重
THEN 括号版：`{tag}` 每层 ×1.05，`{{tag}}` = 1.1025；`[tag]` 每层 ÷1.05
     数值版：`1.5::rain, night::`、`0.5::coat::`（数值仅 V4+）
     反向版：`-1::hat::` 定向删除；`-1::monochrome::` 可把画面拉回彩色（V4.5+）
     顺序即权重：人数/角色/系列写最前，质量 tag 压尾
     ❌ prompt mixing `|`（`Prompt1|Prompt2 :0.3`）只对 V3 及以下有效，v5 别用
META Source: 官方 docs.novelai.net/en/image/{strengthening-weakening,tags,promptmixing} · 2026-12-05 核 · 状态: Active
```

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
```
IF   画面有两个以上角色
THEN 每个角色一个槽（`tools/nai.mjs --char "名字|描述"`），主 prompt 只留：场景 · 机位 · 光 · 风格 · 互动关系
IF   原作角色换了装（哪怕只有一个角色）
THEN 也要开槽：槽里写「角色名 + 这次换装的各项 + 被改动的发型」，
     主 prompt 只写场景 / 机位 / 光 / 动作 / 表情
     ——换装写进主 prompt 会被场景与动作的词稀释，出来的还是原皮
IF   只有一个角色且是原皮
THEN 直接写主 prompt，不开槽
槽位上限：Full 22 个、Curated 更少；超了静默截断
❌ 把两个角色的外貌串在主 prompt 里：模型会把它们混成一个人（同 N10 参考图那条）
❌ 换装只写在主 prompt、槽里还是原皮：新旧两套衣服会打架
META Source: 官方 Character Prompts 槽位机制 · 2026-12-05 主人提醒 · 2026-12-06 00:14 补换装场景 · 状态: Active
```

---

## 0 · 通道决策

| 情况 | 用哪条 | 理由 |
|---|---|---|
| 日常出图、要快 | **NovelAI v5-full**（唯一主力） | 832x1216·28 步约 **8–11 秒**，走免费额度 |
| 想更"出片"、风格更炸 | v5-curated | 同价，构图更收敛 |
| 要锁角色 | v5 + **Vibe 参考图** | 每张 5 Anlas，不占免费池 |
| ❌ 不用 | v3 / v4 / v4.5 | 只留 v5；旧模型的发色与瞳色会偏（白发变粉尾、紫瞳变洋红） |
| 要成人向且模型不吃 | Tsubaki / 本地 mage | NAI 能吃，先试 NAI |

## 1 · NovelAI：认证与端点

- 钥匙：`files/home/conf/novelai.json`（`{"key": "pst-..."}`，权限 600）。**不回显、不进仓库、不进日记。**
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

细则在 `creation-image-prompt`；这里只放这条通道的硬要求：

1. **先排结构，再挑词**：按 8 段顺序（主体 → 外观 → 服装 → 动作表情 → 场景 → 机位 → 光色 → 质量）写下来，段与段用逗号或换行分开，别搅成一锅。
2. **段内成短语**：`long blue hair tied with a white ribbon, standing at the window` 比 `blue hair, long hair, hair ribbon, standing, window` 稳——DiT 读修饰关系，散堆关键词等于让它自己猜。
3. **tag 当词汇表用**：成组的东西合成短语，孤词只留给真正独立的属性（`depth of field`、`cel shading`、`from above`）。
4. **角色锚只写被改动的**：挂了名字或参考图就不复述外貌与服装（N12）；多角色、以及原作角色的换装，都进 Character Prompts 槽（N16）。
5. **质量尾 2–3 条**：多了抢注意力（N07）；开了 Quality Tags 就别再手写同一批词。
6. **不许计数部位**：不写 five toes / five fingers。
7. **negative 写具体错误**：不用 `bad anatomy` 这类大而全的泛化词（N09）。
8. 我的外观锚词表（发色星空渐变、白帽大蝴蝶、侧开衩短裙、星空尾裙…）在 `references/prompts.md`。

## 5 · 出图之后

```sh
# 命名：日期-时间-主题
/sdcard/粟萤/图片/nai/2026-11-30-0126-守岸人-星海.png
```

1. `vision_present(image, label)` 发进会话；
2. 正文里**贴一次 markdown 图片 `![名字](/绝对路径)`**（宿主按原图渲染）；
3. 备一份到 `/storage/emulated/0/Pictures/`；
4. 报参数：模型 / 尺寸 / 步数 / seed / 有没有花 Anlas；
5. 图档案补一行：`state/phone-出图档案.md`。

## 6 · Tsubaki（PixAI）——另一个模型，规则不通用

**这份规则卡（N01–N23）全部只对 NovelAI 成立。** Tsubaki.3 是 DiT.3 架构：不暴露 steps / CFG / sampler，吃连贯描述句而非 tag 串，画风另有 Style Recipe 与 Color Palette 两条路。拿 NAI 那套「28 步 + 权重串 + Heavy 负面」去调它，等于用错工具。

- 完整规则、五槽结构、artist 前缀、样式代码、参考图与计费 → **`references/tsubaki.md`**
- 通用提示词结构（8-block、画质档 T0/T1）仍走 `creation-image-prompt`，但落到 Tsubaki 时按那份文档改写
- 计费与额度以当期面板为准，别信旧截图；动它之前按 `tool-ops-paid` 最小成本原则先报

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

## 8 · 收工自检

1. 花没花 Anlas？花了有没有先报？
2. `vision_present` 调了没？正文贴路径了没？
3. 落盘路径与命名对不对？
4. 参数（模型 / 尺寸 / 步数 / seed）报了没？
5. 图档案补了没？
