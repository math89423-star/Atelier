<template>
  <div class="md-view" v-html="html" @click="onClick" />
</template>
<script setup lang="ts">
import { computed } from 'vue'
import { renderMarkdown } from '../utils/markdown'
import { copyText } from '../utils/clipboard'
const props = defineProps<{ content: string; captions?: boolean }>()
const html = computed(() => renderMarkdown(props.content || '', { imageCaptions: !!props.captions }))
function onClick(e: MouseEvent) {
  const btn = (e.target as HTMLElement)?.closest?.('.md-copy') as HTMLElement | null
  if (!btn) return
  const wrap = btn.closest('.md-code-wrap')
  const code = wrap?.querySelector('pre code')
  const text = (code?.textContent ?? '').replace(/\n$/, '')
  if (!text) return
  btn.textContent = '已复制'
  setTimeout(() => { btn.textContent = '复制' }, 1200)
  copyText(text)
}
</script>
<style scoped>
.md-view { min-width: 0; max-width: 100%; font-size: 13px; line-height: 1.78; color: var(--at-ink, var(--el-text-color-primary, #303133)); word-break: break-word; }
.md-view :deep(p) { margin: 0 0 9px; }
.md-view :deep(p:last-child) { margin-bottom: 0; }
.md-view :deep(h1), .md-view :deep(h2), .md-view :deep(h3), .md-view :deep(h4) { margin: 15px 0 7px; font-family: var(--at-serif, Georgia, serif); font-weight: 600; line-height: 1.38; letter-spacing: -0.01em; }
.md-view :deep(h1) { font-size: 19px; }
.md-view :deep(h2) { font-size: 17px; }
.md-view :deep(h3), .md-view :deep(h4) { font-size: 14.5px; }
.md-view :deep(h1):first-child, .md-view :deep(h2):first-child, .md-view :deep(h3):first-child, .md-view :deep(p):first-child { margin-top: 0; }
.md-view :deep(strong) { font-weight: 600; color: var(--at-ink, #1b1620); }
.md-view :deep(em) { color: var(--at-ink-2, #4b4350); }
.md-view :deep(ul), .md-view :deep(ol) { margin: 4px 0 10px; padding-left: 19px; }
.md-view :deep(li) { margin: 3px 0; }
.md-view :deep(li)::marker { color: var(--at-iris, #5b4b8a); }
.md-view :deep(.md-task) { list-style: none; margin-left: -19px; display: flex; gap: 7px; align-items: flex-start; }
.md-view :deep(.md-task input) { margin-top: 5px; accent-color: var(--at-iris, #5b4b8a); }
.md-view :deep(a) { color: var(--at-iris, #5b4b8a); text-decoration: underline; text-decoration-thickness: 1px; text-underline-offset: 3px; }
.md-view :deep(code) { padding: 1px 5px; border: 1px solid var(--at-line, rgba(27, 22, 32, 0.14)); border-radius: 2px; background: var(--at-paper-3, #f4efe8); color: var(--at-ink-2, #4b4350); font-family: var(--at-mono, var(--suli-mono, monospace)); font-size: 11px; }
.md-view :deep(pre) { max-width: 100%; margin: 0; padding: 0; border: 0; background: transparent; overflow-x: auto; overflow-y: hidden; }
.md-view :deep(pre code) { display: block; min-width: 100%; padding: 0; border: 0; background: transparent; color: #f4efe8; font-size: 11.5px; line-height: 1.72; white-space: pre; }
.md-view :deep(.md-code-wrap) { min-width: 0; max-width: 100%; position: relative; margin: 11px 0 13px; border: 1px solid rgba(27, 22, 32, 0.24); border-radius: 3px; background: #211a29; box-shadow: 0 1px 0 rgba(27, 22, 32, 0.08); overflow: hidden; }
.md-view :deep(.md-code-head) { display: flex; align-items: center; justify-content: space-between; gap: 12px; min-height: 29px; padding: 5px 9px 5px 11px; border-bottom: 1px solid rgba(255, 255, 255, 0.09); background: rgba(255, 255, 255, 0.035); }
.md-view :deep(.md-code-lang) { color: #b9a9c9; font-family: var(--at-mono, var(--suli-mono, monospace)); font-size: 9px; letter-spacing: 0.14em; }
.md-view :deep(.md-copy) { position: static; padding: 3px 8px; border: 1px solid rgba(255, 255, 255, 0.15); border-radius: 2px; background: transparent; color: rgba(255, 255, 255, 0.56); font: 9px/1.2 var(--at-mono, var(--suli-mono, monospace)); cursor: pointer; transition: color .16s ease, border-color .16s ease, background .16s ease; }
.md-view :deep(.md-copy:hover) { color: #fffdfa; border-color: rgba(255, 255, 255, 0.34); background: rgba(255, 255, 255, 0.07); }
.md-view :deep(.md-code-wrap pre) { margin: 0; padding: 12px 13px 14px; scrollbar-width: auto; scrollbar-color: #d0bce3 #4a3758; }
.md-view :deep(.md-code-wrap pre)::-webkit-scrollbar { height: 14px; }
.md-view :deep(.md-code-wrap pre)::-webkit-scrollbar-track { background: #4a3758; border-top: 1px solid rgba(255, 255, 255, 0.18); }
.md-view :deep(.md-code-wrap pre)::-webkit-scrollbar-thumb { background: #d0bce3; border: 3px solid #4a3758; border-radius: 999px; }
.md-view :deep(.md-code-wrap pre)::-webkit-scrollbar-thumb:hover { background: #f4ecfa; }
.md-view :deep(.tok-kw) { color: #d9a8e8; }
.md-view :deep(.tok-str) { color: #b9d79f; }
.md-view :deep(.tok-com) { color: #857990; font-style: italic; }
.md-view :deep(.tok-num) { color: #efbb87; }
.md-view :deep(.tok-fn) { color: #9dbdf0; }
.md-view :deep(.tok-attr) { color: #e8c98f; }
.md-view :deep(.tok-punc) { color: #b9afc2; }
.md-view :deep(blockquote) { margin: 10px 0 12px; padding: 8px 12px; border-left: 2px solid var(--at-gold, #a67c34); border-radius: 0 2px 2px 0; background: var(--at-paper-3, #f4efe8); color: var(--at-ink-2, #4b4350); }
.md-view :deep(hr) { border: none; border-top: 1px solid var(--at-line, rgba(27, 22, 32, 0.14)); margin: 14px 0; }
.md-view :deep(del) { color: var(--at-muted, #756b7b); }
.md-view :deep(.md-img-wrap) { display: block; margin: 9px 0; }
.md-view :deep(.md-img) { max-width: 100%; border: 1px solid var(--at-line, rgba(27, 22, 32, 0.14)); border-radius: 2px; display: block; background: var(--at-paper-3, #f4efe8); }
.md-view :deep(.md-figure) { margin: 10px 0 12px; }
.md-view :deep(.md-figure figcaption) { margin-top: 5px; color: var(--at-muted, #756b7b); font-size: 10px; line-height: 1.5; }
.md-table-wrap, .md-view :deep(.md-table-wrap) { overflow-x: auto; margin: 10px 0 13px; border: 1px solid var(--at-line, rgba(27, 22, 32, 0.14)); background: var(--at-paper-2, #fffdfa); }
.md-view :deep(table) { width: 100%; border-collapse: collapse; font-size: 11.5px; line-height: 1.55; }
.md-view :deep(th), .md-view :deep(td) { padding: 6px 9px; border-top: 1px solid var(--at-line, rgba(27, 22, 32, 0.14)); border-right: 1px solid var(--at-line, rgba(27, 22, 32, 0.08)); text-align: left; vertical-align: top; }
.md-view :deep(th) { border-top: 0; background: var(--at-paper-3, #f4efe8); color: var(--at-ink, #1b1620); font-family: var(--at-serif, Georgia, serif); font-weight: 600; white-space: nowrap; }
.md-view :deep(th:last-child), .md-view :deep(td:last-child) { border-right: 0; }
.md-view :deep(tbody tr:nth-child(even)) { background: rgba(244, 239, 232, 0.35); }
</style>
