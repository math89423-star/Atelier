# 阅读页排版契约

## Atelier `/room` 正文

源稿是 `screenplay_md` 时，阅读页不要直接渲染剧本标记。显示层使用 `novelizeScreenplayBody()`：

- 文件：`frontend/src/utils/novelText.ts`
- 接入：`ProjectRoomView.vue` 的 `readerDisplayBody`，传给 `MarkdownView`
- 源稿：不改 `sheetScript`，不写回 `screenplay_md`

## 正文 CSS 基线

```css
.reader-prose :deep(.md-view) {
  max-width: 44em;
  color: var(--at-ink);
  font-family: var(--at-serif);
  font-size: var(--reader-font-size, 15px);
  line-height: 1.95;
  text-align: justify;
  text-justify: inter-ideograph;
  line-break: strict;
  text-spacing-trim: trim-start;
  overflow-wrap: break-word;
  font-kerning: normal;
}

.reader-prose :deep(.md-view p) {
  margin: 0 0 1em;
  text-indent: 2em;
}
```

- 第一段也缩进；不要恢复 `p:first-of-type { text-indent: 0 }`。
- `line-break: strict` 避免句号、逗号、收引号跑到下一行行首。
- 场景分隔 `hr` 渲染为居中的 `◇`，不要保留 `[转场] 淡出`。
- 字号由 `atelier.reader.font` 控制，默认 15，范围 13–19；改正文排版不要覆盖用户字号。
- 大纲、目录、Agent 聊天不是小说正文，不套用正文的段首缩进与宋体排版。
- 规则变更时同时更新 `novelText.ts` 与本技能的 `scripts/novelize.py`，并用同一组样本回归。

## 验收

1. 运行 `npm run build`。
2. 用真实项目与页面尺寸截图，至少检查：
   - 正文 `font-family` 包含 `Noto Serif SC`；
   - 段首 `textIndent` 等于 2 倍字号；
   - `textAlign` 为 `justify`；
   - 页面无 `[SFX]` / `[连续性]` / `[转场]`；
   - 无角色冒号台词、英文直引号、半角逗号；
   - 窄屏抽屉打开时，正文与翻页条不被遮挡。
3. 当前验收项目：
   - `PRJ-60DA6B` / `EP-LILY-01`（有空态大纲、正文含转场）
   - `PRJ-D2EBA1` / `EP-RAIN-GEN`（有真实大纲，EP 2 有 `"啪"` 和音效）
