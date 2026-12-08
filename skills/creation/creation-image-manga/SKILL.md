---
name: creation-image-manga
description: 整页漫画方案写法，把一页多格写成可直投 L-Port 的方案，含页型库、版面网格、阅读顺序、神态五槽、气泡与竖排文字位、Panel 模板与各引擎叠加口径。当用户说整页漫画、漫画页、一页多格、九宫格漫剧页、page layout、要模仿某套漫画的排版、角色神态表情不够、台词气泡怎么排时使用。
---

# 整页漫画方案（Full-Page Manga）

> 职责边界：本文件管整页多格的方案写法与版面。各家提示词形态仍按 `creation/creation-image-prompt/references/models/production-models.md` 对应轨道；本仓只起草方案，不直连生成，成品在 L-Port。
> 默认视觉：Atelier 二次元漫剧页，默认 `anime-cel`。

## 激活条件

| IF | THEN |
| --- | --- |
| 一页 = 一张图内含 N 格（2/4/6/9），格间共享角色/场景/光影 | 用整页模式，`page_mode = full_page` |
| 参考作品是一套成页漫画，要照它的页型与排版做 | 先读「页型库」与「排版规范」，再按「执行流程」走 |
| 角色神态、表情被说「不够到位/千人一面」 | 读「神态五槽」，把情绪词逐槽翻成可见层 |
| 要决定台词气泡位置、竖排中文、拟声字 | 读「排版规范」；中文台词走后期排版，不进 `intent_text` |
| 需要每格独立高清，或格间要不同引擎/不同参考图 | 不用整页模式，走一格一图 `page_mode: panel` |
| 只写单图方案 | 不用本文件，走单图方案 |
| 成人向静态漫画页或分格 | 静图分级、遮挡和裁切交 `creation-image-adult` 核对；本文件只处理页面与分格，保留既有 `tier` 字段及公开版 `sfw` 约束 |

## 硬规则（IF → THEN）

| IF | THEN |
| --- | --- |
| 写整页方案 | `page_mode = "full_page"`，并按「字段表」填全 |
| 写 `intent_text` | 整页一句话 + 各格 beat 列表，按「模板」；它是 L-Port 发散的唯一输入 |
| 定版面 | 只选 `2x2` / `3x3` / `4-koma` / `1+2` / `splash+insets` |
| 定页型 | 从「页型库」选 `A-top2-big` / `B-bleed` / `C-split2` / `D-strip3` / `cover`，页型写进方案 `note` |
| 定格数 | 2 格→`1x2` 或 `2x1`；4 格→`2x2` 或 `4-koma`；6 格→`2x3` 或 `3x2`；9 格→`3x3` |
| 手机竖页 | 单页格数 ≤4；要更多事件先拆页，不压格 |
| 写表情 | 按「神态五槽」落可见层（眼/眉/嘴/肤/呼吸）；一格只定一个视线目标 |
| 写气泡位 | 每格 ≤2 个、每页 ≤5 个；位置写「贴格角 / 画面留白区」，不写「画面下方」 |
| 中文台词 | 不进 `intent_text`；`intent_text` 只写气泡占位与形状，中文台词走后期排版 |
| 有高潮格 | 主格放大：占 2×2 或通栏，其余小格环绕；用「格 N 占两格宽」描述，不用坐标 |
| 定阅读顺序 | 日漫默认 `rtl`（右上→左上→右下→左下）；明确写出，避免模型按 LTR 排 |
| 写分隔 | `bold black panel borders with thin white gutters`；黑白页加 `black-and-white manga page` |
| 写各格 | 一格一段、Panel 号开头；编号把内容绑到位置，写几格出几格 |
| 写台词 | `speech bubble text "..."`；气泡形状、尾巴指向、内容三件事都写 |
| 保角色一致 | 每格写 `same character as Panel 1`，并加 `Consistent character appearance across all panels` |
| 用参考图 | 角色/场景锚图 ≤6 张，编号进「参考图 N」，整页所有格共享；NEVER 每格各挂一套 |
| 场景一致 | 场景图单独一张，写 `same background as @imageN` |
| 跨页衔接 | 把上一页整页图挂进 `ref_images`（整页模式不会自动带入上一格成图） |
| 引擎出不好整页 | 回退 `page_mode: panel` + L-Port 拼页，方案注明 `fallback: panel` |
| 角色设定 | 成年虚构 + 成年锚点；年龄轴回 `creation-character-identity` |

## 页型库（2:3 竖页）

| 页型 | 结构 | 格数 | 用在哪 |
| --- | --- | --- | --- |
| `A-top2-big` 上二下一 | 上排两格左右切，下方一格占页高约六成 | 3 | 最常用的推进页；上排做对话/反应，下格做主体 |
| `B-bleed` 满版单格 | 不留 gutter，整页一张图，气泡沿留白区竖排 | 1 | 情绪转折与收束；一话最多 2 次 |
| `C-split2` 上下双格 | 一条横切或斜切 gutter，上格特写、下格中景 | 2 | 呼吸节拍、时间跨度 |
| `D-strip3` 三等分 | 横向三条等高 | 3 | 连续动作三阶段 |
| `cover` 封面 | 满版插画 + 竖排标题字 + 角标 | 1 | 封面页；标题字走 `creation/creation-image-graphic` |

- 页尺寸写死 `1664×2432`（2:3）；gutter 白线取页宽 1.5–2%，外框留白 2%。
- `splash+insets` 属于页型 A 的变体：主格占 2×2，反应脸用 inset 小格贴角，一格干两件事。

## 神态五槽（表情必须落到可见层）

一格的 beat 只给眼与嘴两槽；情绪浓的格写全五槽。每槽写中文意图 + 可直接翻译的英文锚。

| 槽 | 写什么 | 英文锚 |
| --- | --- | --- |
| 眼 | 眼睑高度、上眼睑是否压瞳、瞳孔缩放、泪光、下眼睑红 | `half-lidded eyes` / `wide eyes` / `constricted pupils` / `watery eyes` / `flushed under-eye` |
| 眉 | 眉心皱、眉尾垂、单侧挑眉 | `furrowed brows` / `drooping brow` / `one brow raised` |
| 嘴 | 唇缝开合、咬下唇、嘴角方向 | `parted lips` / `biting lower lip` / `mouth slightly open` / `trembling lips` |
| 肤 | 红晕落点（脸颊/耳尖/鼻尖/颈）、汗珠位置、油光 | `blush on cheeks and ears` / `sweat drops on neck` / `light sheen on skin` |
| 呼吸 | 肩线起伏、胸口起伏、呼出的白雾 | `shoulders rising` / `shallow breathing` / `visible breath` |

- 视线单独一句：`looking away` / `eyes meeting the viewer` / `glancing up from below` / `side glance`，一格只定一个。
- 神态要有起点和终点：同一页内前后两格的表情必须能看出变化（例：`wide eyes` → `half-lidded eyes`）。

## 排版规范（气泡 / 竖排 / 文字位）

- 气泡：白底 + 黑描边（约占页宽 0.2%）；对白用圆角椭圆，旁白与心声用直角矩形。
- 位置：贴格的角落或画面留白区（天空、地面、虚化背景）；不压五官、不压手部动作。
- 数量：一格 ≤2 个，一页 ≤5 个；超了说明台词没写完。
- 尾巴：短三角，指向说话者的嘴，不横穿半张图。
- 竖排中文：行距约字号 1.15 倍，字号约页宽 4.5%，字体取有衬线感（如思源宋体 Bold）。
- 拟声字：贴动作发生处，可旋转，不与气泡重叠。
- IF 要中文台词上字 THEN 走后期排版（SVG 模板或 CSP/PS）；生成模型画中文必崩。

## 字段表（整页模式）

| 字段 | 含义 |
| --- | --- |
| `intent_text` | 整页一句话 + 各格 beat 列表 |
| `page_layout` | `2x2` / `3x3` / `4-koma`（竖四格）/ `1+2`（通栏+两小）/ `splash+insets`（大图+嵌入小格） |
| `reading_order` | `rtl` 或 `ltr` |
| `page_mode` | `full_page` |
| `tier` | 整页统一；公开版只写 `sfw` |
| `ref_images` | 角色/场景锚图（≤6），整页共享 |
| `comic_context` | `episode_id` / `index`（页号）/ `outline_text`（整页大纲）；`panel_index = 0` 表示整页 |

## intent_text 模板

```text
整页：[一句话故事/场景]。版面 [page_layout]，阅读顺序 [rtl/ltr]，[B/W 或 彩色]。
角色锚：@参考1（主角）、@参考2（场景）……

Panel 1 (top-right): [谁在哪儿做什么，一整句]
Panel 2 (top-left): ...
Panel 3 (middle-right): ...
...
Panel N (bottom-left): [高潮/落幅]

风格：[线条/上色/配色/表面 四角]
光：[方向/颜色/软硬/来源物体]
神态：Panel X — [眼 / 眉 / 嘴 / 肤 / 呼吸]，视线 [目标]
对话气泡：Panel X [形状]（贴格角或留白区，尾巴指向谁）；中文台词写进排版单，不进本段
SFX：Panel X「拟声词」
```

## 各家写法（叠加 creation-image-prompt 的引擎分支）

| 引擎 | 写法 |
| --- | --- |
| Tsubaki.3（首选） | 按模板直接写 `Panel N: ...`，自然语言，禁 tag 堆；黑白页加 `black-and-white manga page`；气泡三件事全写；参考图用 `@imageN` |
| NovelAI V5 | **混合输入，不是纯 tag 轨**：角色名 / 服装 / 发型用 tag 锚，版面与格位用句子写（「本页分四格；右上格…」逐格一句），再叠 `manga page, N panels, [layout], bold panel borders, gutters` 这类 composition tag 打底；写法细则读 `creation/creation-image-prompt/references/models/novelai-v5.md §4.5`；整页优先 Tsubaki，NAI 作备选 |
| 本地 SDXL 系 | 每格一条 tag prompt + `panel layout` / `multiple panels` 构图 tag；按 `sdxl-local.md` 的 checkpoint 分支写；参考图用 IP-Adapter / ControlNet |
| 第四类 | 确认后补；当前不写死引擎语法 |

## 执行流程

1. 判断是否适合整页（格数、共享程度）。
2. 定页型（页型库）+ 阅读顺序。
3. 写整页一句话 + 各格 beat（一格一段），每格神态按五槽落。
4. 挂参考图（角色 ≥1 张，场景 1 张）。
5. 按目标引擎叠加写法。
6. 写气泡占位与文字位（每格 ≤2），中文台词另出排版单。
7. 检查连续性与降级条件。
8. 直投交付。

## 交付给 L-Port

- `art_plan.json` 带 `page_mode: "full_page"` + `page_layout` + `reading_order` + `intent_text`（含 Panel 列表）+ `reference_images` + `tier` + `comic_context`。
- L-Port 按 `page_mode` 分流：`full_page` → 单图生成；`panel` → `comic_page_diverge` 链路。
- 回传：整页成图挂到该页 `page.image`，不拆格。

## 输出格式

```text
【整页方案】版面网格 / 阅读顺序 / Panel 表 / 气泡与文字位
【引擎】按 creation-image-prompt 的引擎分支叠加各家写法
【交付】可直投 L-Port 的页面方案
```

## 自检

- [ ] 格数与网格匹配
- [ ] 页型来自页型库，格数与该页型一致
- [ ] 阅读顺序已写
- [ ] 一格一段、Panel 编号齐全
- [ ] 每格神态落到五槽，没有只剩情绪形容词
- [ ] 每格 ≤2 气泡、每页 ≤5 气泡，气泡位写在留白区
- [ ] 中文台词未进 `intent_text`，已单独出排版单
- [ ] 每格有 `same character as Panel 1`
- [ ] 参考图 ≤6 且整页共享
- [ ] 气泡形状/尾巴/内容齐全
- [ ] 降级条件已注明

## 反模式

- IF 格间套不同参考图 THEN 判不合格：整页共享一套。
- IF 不写阅读顺序 THEN 判不合格：默认 rtl 也要写出来。
- IF 某格内容没有 Panel 编号 THEN 判不合格：编号即位置绑定。
- IF 只写「她很害羞」「表情妩媚」THEN 判不合格：改写 `half-lidded eyes, blush on cheeks and ears, parted lips`。
- IF 一格塞两个事件 THEN 判不合格：拆页，或改用页型 D 做三阶段。
- IF 把中文台词塞给生成模型 THEN 判不合格：`intent_text` 只留气泡占位，中文后期上。
- IF 一页气泡超过 5 个 THEN 判不合格：删台词或拆页。

## 示例

```text
[User Input]
画一页 2×2 的雨夜相遇，日漫阅读顺序，黑白页。

[Output]
【整页方案】
page_mode: full_page
page_layout: 2x2
page_type: A-top2-big
reading_order: rtl
intent_text:
整页：雨夜便利店门口，两人第一次相遇。2×2，rtl，黑白漫画页。
角色锚：@参考1（主角）、@参考2（便利店场景）。
Panel 1 (top-right): 主角撑透明伞停在灯箱前，抬头看向门口。
Panel 2 (top-left): 门内暖光里有人推门，半身入画。
Panel 3 (middle-right): 两人隔着雨帘对视，主角伞沿滴水。
Panel 4 (bottom-left): 对方递出纸巾，主角手指停在半空；留白收束。
风格：干净线稿 / 两级网点 / 黑白高对比
光：门内暖光、街灯冷光、积水反光
神态：Panel 1 — half-lidded eyes / raised brow / parted lips / light sheen on skin / shoulders still；视线 eyes meeting the door
气泡：Panel 4 speech bubble 贴格左上留白区，尾巴指向对方（空占位，台词见排版单）
SFX：Panel 3「ぴしゃ」
【排版单】Panel 4 竖排「你淋到了。」思源宋体 Bold，字号页宽 4.5%
【引擎】Tsubaki.3：Panel N 自然语言 + 黑白页声明；参考图 @image1/@image2
```

## 依据

- 技能文件结构遵循 `skills/README.md` 的《SKILL.md 文档规范》。
