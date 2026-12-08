---
name: creation-story-typesetting
description: 中文小说正文的标点、段落、对白、场景分隔与阅读稿转换总纲，规定全角标点、中文引号、段首缩进、剧本标记清洗和 /room 正文显示层。当用户要求写或改小说正文、把剧本清洗成小说阅读稿、审查标点排版、调整阅读页正文样式，或提到“小说排版/标点规范/正文格式”时使用。
---

# Novel Typesetting（小说正文排版）

> 职责边界：本文件管小说正文的标点、段落、对白、场景分隔与阅读稿转换。剧情结构归 `skills/creation/creation-story-development/SKILL.md`；单集剧本生产归 `skills/creation/creation-story-short-drama/stages/write/index.md`；前端通用布局与主题归 `skills/coding/coding-frontend/SKILL.md`。本文件只定义小说正文排版和 `/room` 阅读页正文契约，不重写剧情、不替代导演判断。

## 激活条件

| IF | THEN |
| --- | --- |
| 用户要求写/改小说、网文、轻小说正文 | 读本文件全文，按「硬规则」和「执行流程」落稿 |
| 输入是 `screenplay_md`，含 `[SFX]`、`[连续性]`、`[转场]`、`角色（动作）：台词` | 读本文件 + `references/screenplay-to-prose.md`，先转阅读稿，不改源稿 |
| 用户要求审查标点、对白、段首缩进、场景分隔 | 读本文件 + `references/typography.md`，只报问题与改法 |
| 要改 `/room` 阅读页正文样式 | 读本文件 + `references/reader-ui.md`，遵守 CSS 契约并截图验收 |
| 只写大纲、分镜、机位或角色设定 | 不走本文件；分别转 `creation-story-development`、`creation-story-short-drama` 的分镜阶段、`creation-image-composition` 或 `creation-character-design` |

## 硬规则（IF → THEN）

| IF | THEN |
| --- | --- |
| 中文正文写标点 | 用全角 `，。！？；：、（）《》“”‘’`；数字、英文、URL、代码保留半角 |
| 写对白 | 用中文双引号 `“”`，内层用 `‘’`；不同角色各起一段 |
| 写省略号 | 写 `……`（两个省略号字符），不写 `...` 或 `。。。` |
| 写破折号 | 写 `——`（两个破折号字符），不写 `--` 或单个 `—` |
| 写正文段落 | 段首 `text-indent: 2em`；段间留一个稳定间距；同一篇只用一种缩进策略 |
| 写场景切换 | 用空行、`* * *` 或项目统一的 `◇`；不把 `[转场] 淡出` 当正文 |
| 遇到 `[SFX]` / `[连续性]` / `[画面]` / `[镜头]` | 去掉方括号与生产标记，保留可读叙述；纯技术说明可删 |
| 遇到 `（私设服饰）/（造型）/（设定）` 等括号 | 当作生产备注，不进入正文 |
| 遇到 `角色（动作）：台词` | 动作并入叙述，台词加中文引号；动作是短状语时用 `角色动作说：“台词”` |
| 遇到 `角色：台词` | 改成 `角色说：“台词”`；角色名已含“说/问/道”时不重复 |
| 说话人无法确定 | 保留原行并在交付中标注，不猜测、不硬转 |
| 原文含图片、Markdown 链接、代码块 | 原样保留 URL、路径和代码，不参与标点清洗 |
| 阅读页渲染 `screenplay_md` | 用 `novelizeScreenplayBody()` 只改显示层；不写回 `sheetScript` / `screenplay_md` |
| 修改 `/room` 正文样式 | 宋体正文、行高 1.95、两端对齐、段首 2em；字号仍由 `atelier.reader.font` 控制 |

## 执行流程

1. 判定输入形态：小说稿 / `screenplay_md` / Markdown 大纲 / 阅读页正文。
2. 需要保留源稿时，先复制为阅读稿；禁止直接覆盖 `screenplay_md`、剧本或 `backend/data`。
3. 运行确定性清洗：

   ```bash
   python skills/creation/creation-story-typesetting/scripts/novelize.py --in draft.md --out draft.novel.md
   ```

4. 对清洗结果做人工校对，重点查说话人误判、嵌套引号、音效残句和转场语义。
5. 阅读页改动接入 `frontend/src/utils/novelText.ts`，在 `ProjectRoomView.vue` 使用 `readerDisplayBody`；完成 `npm run build` 与实际尺寸截图。
6. 交付时说明改了哪些排版规则、哪些是机械转换、哪些仍待作者确认。

## 输出格式

清洗/写作交付：

```text
【阅读稿】<文件路径或正文>
【已应用】全角标点 / 中文引号 / 段首两字 / 场景分隔 / 剧本标记清洗
【待确认】<行号 + 原句 + 原因，没有则写“无”>
```

审稿交付：

```text
【排版问题】
- <文件>:<行号> | <问题> | <建议改法>
【未改动】源稿未被覆盖
```

阅读页交付：

```text
【改动】<CSS/显示层文件>
【验证】build + 截图尺寸 + 关键检查项
【数据】<项目 ID / EP ID>
```

## 自检

- [ ] 中文正文无半角逗号、句号、问号、冒号、分号
- [ ] 对白均有中文引号，且不同角色分段
- [ ] 省略号为 `……`，破折号为 `——`
- [ ] 正文无 `[SFX]`、`[连续性]`、`[转场]` 生产标记
- [ ] `时间：`、`地点：`、`备注：` 没有被误转成台词
- [ ] 图片 URL、Markdown 链接、代码块未被改动
- [ ] 源 `screenplay_md` 未被覆盖
- [ ] 阅读页构建通过，窄屏抽屉不遮挡正文与翻页条

## 反模式

- IF 直接改 `screenplay_md` 来“排版” THEN 判不合格：应生成阅读稿或在显示层转换。
- IF 把 `[SFX] 门轴轻响` 原样留在正文 THEN 判不合格：去掉标记，保留叙述并补句号。
- IF 把 `时间：午夜` 转成 `时间说：“午夜”` THEN 判不合格：先按「识别说话人」排除结构标签。
- IF 对白不加引号、只写 `角色：台词` THEN 判不合格：改成小说对白。
- IF 每段都手打两个半角空格或 Tab THEN 判不合格：用 CSS `text-indent: 2em` 或两个全角空格，全文统一。
- IF 一段里混用多种缩进/省略号/引号写法 THEN 判不合格：全篇统一一种。
- IF 为了排版改写人名、时间、事件或语气 THEN 判不合格：排版不改情节。

## 示例

```text
[输入]
[SFX] 门轴轻响
林晚（皱眉）：你迟到了。
[连续性] 林晚左手仍提着湿伞。

[输出]
门轴轻响。

林晚皱了皱眉：“你迟到了。”

她左手仍提着那把湿伞。
```

## 资源

- `references/typography.md`：标点、对白、段落、标题、图片的完整规范与反例。需要细查规则时读。
- `references/screenplay-to-prose.md`：剧本标记、动作括号、台词与转场的转换约定。输入含 `[SFX]` / `角色（动作）：台词` 时读。
- `references/reader-ui.md`：`/room` 正文 CSS 契约与验收项目。改阅读页时读。
- `scripts/novelize.py`：无第三方依赖的确定性清洗脚本，支持 `novel` / `clean` 与 `--check`。

## 依据

- GB/T 15834—2011《标点符号用法》：<http://www.moe.gov.cn/ewebeditor/uploadfile/2015/01/13/20150113091548267.pdf>
- 中国作家网《与“某某说”相关的标点》：<http://www.chinawriter.com.cn/n1/2022/0821/c407521-32507576.html>
- 纯纯写作《网文排版格式》：<https://writer.drakeet.com/zh-hans/blog/web-novel-formatting/>
- 江山文学网排版规则：<https://www.vsread.com/index.php/help/show/8>
