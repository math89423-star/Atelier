<template>
  <section class="artifact-sheet" aria-label="产物">
    <div v-if="loading" class="artifact-loading mono">读取产物索引…</div>
    <div v-else-if="!artifacts.length" class="artifact-empty mono">{{ emptyText }}</div>
    <div v-else class="artifact-grid">
      <article v-for="item in displayArtifacts" :key="item.id" class="artifact-card">
        <div class="artifact-top">
          <span class="artifact-type mono">{{ item.type_label || typeLabel(item.type) }}</span>
          <span v-if="item.branch_label" class="artifact-branch mono">{{ item.branch_label }}</span>
          <span class="artifact-status mono">{{ item.status || '·' }}</span>
        </div>
        <h3 class="artifact-title">{{ item.title }}</h3>
        <p class="artifact-summary">{{ item.summary || '—' }}</p>
        <div class="artifact-meta mono">
          <span v-if="item.episode_id">{{ item.episode_id }}</span>
          <span v-if="item.updated_at">{{ dateLabel(item.updated_at) }}</span>
        </div>
        <button
          v-if="item.refine_url"
          type="button"
          class="artifact-open"
          @click="$emit('open', item)"
        >去精修 <span aria-hidden="true">→</span></button>
      </article>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import type { AgentArtifact } from '../../api/agent'

const props = withDefaults(defineProps<{
  artifacts: AgentArtifact[]
  loading?: boolean
  emptyText?: string
}>(), {
  loading: false,
  emptyText: '还没有产物。',
})

defineEmits<{ open: [artifact: AgentArtifact] }>()

const displayArtifacts = computed(() => {
  const drafts = props.artifacts
    .filter((x) => x.type === 'story_draft')
    .sort((a, b) => String(a.branch_label || '').localeCompare(String(b.branch_label || '')))
  const rest = props.artifacts.filter((x) => x.type !== 'story_draft')
  return [...drafts, ...rest]
})

const TYPE_LABELS: Record<string, string> = {
  story_draft: '故事草稿',
  story_confirmed: '已确认方向',
  episode: '集',
  screenplay: '剧本',
  shot: '分镜',
  character: '角色',
  art_plan: '美术方案',
  comic_page: '漫画剧本',
  receipt: '历史回执',
}

function typeLabel(type: string): string {
  return TYPE_LABELS[String(type || '')] || String(type || '产物')
}

function dateLabel(ms: number): string {
  const n = Number(ms || 0)
  if (!n) return ''
  const d = new Date(n)
  if (Number.isNaN(d.getTime())) return ''
  const mm = String(d.getMonth() + 1).padStart(2, '0')
  const dd = String(d.getDate()).padStart(2, '0')
  return `${mm}.${dd}`
}
</script>

<style scoped>
.artifact-sheet { min-height: 120px; }
.artifact-loading,
.artifact-empty {
  padding: 28px 0;
  color: var(--at-muted);
  font-size: 11px;
  letter-spacing: .08em;
}
.artifact-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}
.artifact-card {
  display: flex;
  flex-direction: column;
  gap: 7px;
  padding: 13px 14px 12px;
  border: 1px solid var(--at-line);
  background: var(--at-paper-2);
  min-width: 0;
}
.artifact-top {
  display: flex;
  align-items: center;
  gap: 7px;
  min-height: 16px;
}
.artifact-type {
  color: var(--at-iris);
  font-size: 10px;
  letter-spacing: .08em;
}
.artifact-branch {
  width: 18px;
  height: 18px;
  display: inline-grid;
  place-items: center;
  border: 1px solid var(--at-iris);
  color: var(--at-iris);
  font-size: 10px;
}
.artifact-status {
  margin-left: auto;
  color: var(--at-muted);
  font-size: 10px;
}
.artifact-title {
  margin: 0;
  color: var(--at-ink);
  font-family: var(--at-serif);
  font-size: 15px;
  line-height: 1.35;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.artifact-summary {
  margin: 0;
  color: var(--at-ink-2);
  font-size: 12px;
  line-height: 1.6;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.artifact-meta {
  display: flex;
  gap: 8px;
  color: var(--at-muted);
  font-size: 10px;
  margin-top: auto;
}
.artifact-open {
  align-self: flex-start;
  margin-top: 3px;
  padding: 0;
  border: 0;
  background: transparent;
  color: var(--at-iris);
  font: inherit;
  font-size: 11px;
  cursor: pointer;
}
.artifact-open:hover { color: var(--at-ink); }
@media (max-width: 700px) {
  .artifact-grid { grid-template-columns: 1fr; }
}
</style>
