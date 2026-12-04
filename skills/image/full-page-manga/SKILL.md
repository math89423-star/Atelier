---
name: full-page-manga
description: 整页漫画方案写法，把一页多格写成可直投 L-Port 的方案，含版面网格、阅读顺序、Panel 模板与各引擎叠加口径。当用户说整页漫画、漫画页、一页多格、九宫格漫剧页或 page layout 时使用。
---

# 整页漫画方案（Full-Page Manga）

> 职责边界：本文件管整页多格的方案写法与版面。各家提示词形态仍按 `image/illustration-prompt/references/models/production-models.md` 对应轨道；本仓只起草方案，不直连生成，成品在 L-Port。
> 默认视觉：Atelier 二次元漫剧页，默认 `anime-cel`。

## 激活条件

| IF | THEN |
| --- | --- |
| 一页 = 一张图内含 N 格（2/4/6/9），格间共享角色/场景/光影 | 用整页模式，`page_mode = full_page` |
| 需要每格独立高清，或格间要不同引擎/不同参考图 | 不用整页模式，走一格一图 `page_mode: panel` |
| 只写单图方案 | 不用本文件，走单图方案 |

## 硬规则（IF → THEN）

| IF | THEN |
| --- | --- |
| 写整页方案 | `page_mode = "full_page"`，并按「字段表」填全 |
| 写 `intent_text` | 整页一句话 + 各格 beat 列表，按「模板」；它是 L-Port 发散的唯一输入 |
| 定版面 | 只选 `2x2` / `3x3` / `4-koma` / `1+2` / `splash+insets` |
| 定格数 | 2 格→`1x2` 或 `2x1`；4 格→`2x2` 或 `4-koma`；6 格→`2x3` 或 `3x2`；9 格→`3x3` |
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
| 角色设定 | 成年虚构 + 成年锚点；年龄轴回 `subject-identity` |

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
对话气泡：Panel X "台词"（regular round / jagged burst / empty，尾巴指向谁）
SFX：Panel X「拟声词」
```

## 各家写法（叠加 illustration-prompt 的引擎分支）

| 引擎 | 写法 |
| --- | --- |
| Tsubaki.3（首选） | 按模板直接写 `Panel N: ...`，自然语言，禁 tag 堆；黑白页加 `black-and-white manga page`；气泡三件事全写；参考图用 `@imageN` |
| NovelAI V5 | 自然语言描述 + 参考图锚：写明 `manga page, N panels, [layout], bold panel borders, gutters`，再按 Panel 顺序描述；可加 `comic, manga, multiple panels, panel layout` 等 composition tag，主体描述仍按 tag 轨；整页优先 Tsubaki，NAI 作备选 |
| 本地 SDXL 系 | 每格一条 tag prompt + `panel layout` / `multiple panels` 构图 tag；按 `sdxl-local.md` 的 checkpoint 分支写；参考图用 IP-Adapter / ControlNet |
| 第四类 | 确认后补；当前不写死引擎语法 |

## 执行流程

1. 判断是否适合整页（格数、共享程度）。
2. 选版面网格与阅读顺序。
3. 写整页一句话 + 各格 beat（一格一段）。
4. 挂参考图（角色 ≥1 张，场景 1 张）。
5. 按目标引擎叠加写法。
6. 检查连续性与降级条件。
7. 直投交付。

## 交付给 L-Port

- `art_plan.json` 带 `page_mode: "full_page"` + `page_layout` + `reading_order` + `intent_text`（含 Panel 列表）+ `reference_images` + `tier` + `comic_context`。
- L-Port 按 `page_mode` 分流：`full_page` → 单图生成；`panel` → `comic_page_diverge` 链路。
- 回传：整页成图挂到该页 `page.image`，不拆格。

## 输出格式

```text
【整页方案】版面网格 / 阅读顺序 / Panel 表 / 气泡与文字位
【引擎】按 illustration-prompt 的引擎分支叠加各家写法
【交付】可直投 L-Port 的页面方案
```

## 自检

- [ ] 格数与网格匹配
- [ ] 阅读顺序已写
- [ ] 一格一段、Panel 编号齐全
- [ ] 每格有 `same character as Panel 1`
- [ ] 参考图 ≤6 且整页共享
- [ ] 气泡形状/尾巴/内容齐全
- [ ] 降级条件已注明

## 反模式

- IF 格间套不同参考图 THEN 判不合格：整页共享一套。
- IF 不写阅读顺序 THEN 判不合格：默认 rtl 也要写出来。
- IF 某格内容没有 Panel 编号 THEN 判不合格：编号即位置绑定。

## 示例

```text
[User Input]
画一页 2×2 的雨夜相遇，日漫阅读顺序，黑白页。

[Output]
【整页方案】
page_mode: full_page
page_layout: 2x2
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
气泡：Panel 4 "你淋到了。"（regular round，尾巴指向对方）
【引擎】Tsubaki.3：Panel N 自然语言 + 黑白页声明；参考图 @image1/@image2
```

## 依据

- 技能文件结构遵循 `skills/README.md` 的《SKILL.md 文档规范》。
