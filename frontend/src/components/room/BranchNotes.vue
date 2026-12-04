<template>
  <section v-if="branches.length > 1" class="branch-notes" aria-label="方向分支">
    <header class="branch-head">
      <span class="mono">BRANCH / 方向</span>
      <span class="mono">{{ branches.length }}</span>
    </header>
    <div class="branch-list">
      <button
        v-for="(item, index) in sortedBranches"
        :key="item.id"
        type="button"
        class="branch-row"
        @click="$emit('select', item)"
      >
        <span class="branch-label mono">{{ item.branch_label || String.fromCharCode(65 + index) }}</span>
        <span class="branch-main">
          <b>{{ item.title }}</b>
          <small class="branch-summary">{{ item.summary }}</small>
          <small v-if="beatsText(item)" class="branch-beats">{{ beatsText(item) }}</small>
        </span>
        <span class="branch-go mono">选用 →</span>
      </button>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import type { AgentArtifact } from '../../api/agent'

const props = defineProps<{ branches: AgentArtifact[] }>()
defineEmits<{ select: [artifact: AgentArtifact] }>()

const sortedBranches = computed(() =>
  [...props.branches].sort((a, b) =>
    String(a.branch_label || a.title).localeCompare(String(b.branch_label || b.title)),
  ),
)

function beatsText(item: AgentArtifact): string {
  const beats = item.payload?.beats
  if (!Array.isArray(beats) || !beats.length) return ''
  return beats.slice(0, 3).map((x) => String(x)).join(' / ')
}
</script>

<style scoped>
.branch-notes {
  border: 1px solid var(--at-line);
  background: var(--at-paper-3);
  padding: 12px 14px 13px;
}
.branch-head {
  display: flex;
  justify-content: space-between;
  color: var(--at-muted);
  font-size: 10px;
  letter-spacing: .1em;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--at-line);
}
.branch-list {
  display: flex;
  flex-direction: column;
  gap: 0;
}
.branch-row {
  display: flex;
  align-items: baseline;
  gap: 10px;
  width: 100%;
  padding: 9px 0;
  border: 0;
  border-bottom: 1px solid var(--at-line);
  background: transparent;
  text-align: left;
  cursor: pointer;
  font: inherit;
}
.branch-row:last-child { border-bottom: 0; }
.branch-row:hover .branch-main b { color: var(--at-iris); }
.branch-label {
  flex: 0 0 18px;
  color: var(--at-iris);
  font-size: 11px;
}
.branch-main {
  min-width: 0;
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 3px;
}
.branch-main b {
  color: var(--at-ink);
  font-family: var(--at-serif);
  font-size: 13px;
  font-weight: 600;
  line-height: 1.5;
}
.branch-beats {
  color: var(--at-muted);
  font-size: 10px;
  line-height: 1.5;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.branch-summary {
  color: var(--at-ink-2);
  font-size: 11px;
  line-height: 1.6;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.branch-go {
  flex: 0 0 auto;
  color: var(--at-muted);
  font-size: 10px;
}
</style>
