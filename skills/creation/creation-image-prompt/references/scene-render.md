# 全图详细描述（scene-render）· 七道工序

> 职责：把「一句画面意思」编译成「一段能直出的完整描述」。8-block 管顺序，这份管**怎么把每一段写实**。
> 机位与构图法归 `composition-camera`；光影三要素归 `visual-aesthetics`；本文件只给工序与可用的词。
>
> **第一判据（DiT）**：NAI v5 与 Tsubaki.3 都是 DiT，读结构、读介词与修饰关系。**词表是词汇来源，不是语义边界。**
> - 单词平铺 → 看 Danbooru 投稿数，为零就是空转
> - 从句描述 → 看语义能不能核（光源位置 / 光比 / 色温 / 介质 / 谁挡谁），能核就成立，不必改成 tag
> 下面标了投稿数的，都是「作为单 tag 平铺」的命中率。

## 工序 0 · 先定这一张要被看哪里

一句话说出主焦点（脸 / 手 / 道具 / 剪影 / 一个动作瞬间）。定不出就停，别往下写。
主焦点只有一个；其余全部降噪。

## 工序 1 · 定光

先定**唯一主光**：哪一侧、多高、顺侧逆、色温、软硬。
再定**二光**：补光从哪反（墙、地、水），或者干脆不要补光。
最后定**环境基调**：亮场还是暗场，暗到只留一条亮带也行。

- 可平铺的实存词：`backlighting` 47k · `sidelighting` 14k · `light_rays` 34k · `sunbeam` 13.6k · `spotlight` 10k · `shadow` 170k · `drop_shadow` 18.4k · `high_contrast` 5.1k · `dark` 20.5k · `reflection` 58.6k · `wet` 201k · `bloom` 5.6k · `lens_flare` 51.8k · `diffraction_spikes` 8.3k
- 时段与天气：`sunset` 40.7k · `twilight` 9.2k · `overcast` 4.6k · `dim_lighting` 1.5k · `candlelight` 1.4k · `underlighting` 1.4k
- 弱词（有词但别指望它单独起作用）：`window_light` 698 · `chiaroscuro` 472 · `golden_hour` 408
- **写成从句更好用**：`a single hard key light from the upper left, the fill bouncing off the white wall, the shadow of the window frame cutting across the floor`
- 阴影深度：`depthness`（NovelAI V5 专有）

## 工序 2 · 定格（三层）

前景一句、中景一句、背景一句，缺一层就是贴纸。

- 景深：`depth_of_field` 128k · `blurry_background` 192k · `blurry_foreground` 43.3k · `bokeh` 11k
- 隔窗与框景：`through_window` 565 · `pov_doorway` 3.9k · `from_inside` 1k · `from_outside` 3k · `picture_frame` 19.3k · `out_of_frame` 46k
- 大气透视：`atmospheric_perspective` 只有 385 —— **改用从句**：`the trees outside fade into pale haze, their edges softer than the railing`
- 官方原话：V5 的背景不该是布景板（書き割り）——背景要能站人

## 工序 3 · 定人

顺序：躯干朝向 → 头往哪偏 → 视线落点 → 表情。四件互相自洽。
接触面写死：坐在什么上、脚踩什么、手撑什么。
`on_chair` 44.3k · `on_floor` 41.4k

## 工序 4 · 定装

每件一句物理事实：面料、褶的走向与压痕、金属件、缝线、卷起的袖口厚度。
只写款式名 = 出成色块。

## 工序 5 · 定色

主 60 / 辅 30 / 点缀 10；最高对比只给主焦点。
冷暖对冲写清：受光面偏暖，阴影偏冷。

## 工序 6 · 定镜

景别 + 角度 + 焦段感，**一次只放一个**。
`cowboy shot` 895k · `full body` 1.35M · `upper body` · `close-up` · `profile` 190k · `dutch angle` 168k · `from above` 153k · `from below` 125k · `foreshortening` 72.7k · `fisheye` 7k · `vignetting` 3k

## 工序 7 · 定质

风格串放最前（`official art, game cg, painterly` + `high contrast` + `year 2025`）；
质量桶关掉或 `[very aesthetic]`；精细度靠负权重 `-2.5::flat color ::`、`-6::simple illustration ::`；
锐度靠 Prompt Guidance（`--scale`）5–6 起。

## 组合禁忌

| 禁忌 | 原因 |
| --- | --- |
| 两个画角同时写（`full body` + `cowboy shot`） | 一次一个；叠用会滑向更近的构图 |
| `looking at viewer` 单用 | 把身体也拽成正面棒立，配 `turning head` / `looking to the side` |
| 正向写 `negative space` | NovelAI Heavy 与 Human Focus 预设里含它，会被抵消 |
| `close-up` 配全身信息 | 它会朝写到的部位推镜 |
| 双主接触点 | 必崩；只留一个 |
| 只写 `sex` 这类无体位的大词 | 构图不稳，永远配一个具体体位词 |
| `censored` 与 `uncensored` 同写 | 正负互搏，出半遮怪图 |

## 走一遍（示例，写法不是成品）

```
official art, game cg, painterly, high contrast, year 2025,
cowboy shot, from below, depth of field, depthness,
a girl in an off-white cotton blouse with the sleeves rolled to her forearms, the fabric
bunching in two folds at her waist, navy suspender skirt with pressed box pleats and a
scuffed brown loafer hanging off one foot,
she sits on the edge of the desk with both feet dangling together, one hand braced on the
desk top and the other holding the strap of her bag on her lap, head dipped, eyes lifting
to the viewer, a small loose smile,
foreground: an out of focus notebook and a half eaten bread on the near desk,
background: the blackboard with half erased chalk marks, a potted plant on the sill, the
trees outside fading into pale haze,
a single warm low sun coming through the window on her right, backlighting down her hair,
the fill bouncing off the white wall on her left, the window frame casting a striped shadow
across the floor,
backlighting, light_rays, bloom, lens flare
```

负向：`-2.5::flat color ::, extra limbs, fused body, missing fingers, text, watermark, signature, emblem, crest`

## 三个反杀点（写了没反应，先查这三处）

| 现象 | 真因 | 处置 |
| --- | --- | --- |
| 特效词没反应 | 负面预设里就有这个词 | Heavy 含 `film grain / chromatic aberration / halftone / screentone / negative space / multiple views` |
| 画风被洗成默认动画涂 | 质量桶在压 | 关 Quality Tags 或 `[very aesthetic]` |
| 词对了还是不够细 | 锐度在参数上 | `--scale` 6 起，过饱和用 `--rescale` 回拉 |
