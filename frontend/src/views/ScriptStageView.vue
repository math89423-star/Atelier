<template>
  <div class="script-stage">
    <header class="stage-head">
      <div class="stage-ident">
        <span class="stage-mark mono">ATL / SCRIPT DESK</span>
        <div class="stage-context">
          <b>{{ projectName || '当前项目' }}</b>
          <i aria-hidden="true" />
          <span class="mono">{{ episodeId || '未选集号' }}</span>
        </div>
      </div>

      <nav class="stage-tabs" aria-label="剧本台工序">
        <RouterLink to="/script/story" class="stage-tab" active-class="is-on">
          <span class="stage-no mono">01</span>
          <span>故事</span>
        </RouterLink>
        <RouterLink to="/script/board" class="stage-tab" active-class="is-on">
          <span class="stage-no mono">02</span>
          <span>分镜</span>
        </RouterLink>
        <RouterLink to="/script/director" class="stage-tab" active-class="is-on">
          <span class="stage-no mono">03</span>
          <span>导演</span>
        </RouterLink>
      </nav>

      <span class="stage-hint mono">故事 → 分镜 → 导演</span>
    </header>

    <div class="stage-body">
      <RouterView />
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink, RouterView } from 'vue-router'
import { useAppStore } from '../stores/app'

const store = useAppStore()
const projectName = computed(() => {
  const row = ((store.projects || []) as any[]).find((p) => p.id === store.projectId)
  return String(row?.name || '')
})
const episodeId = computed(() => store.episodeId || '')
</script>

<style scoped>
.script-stage {
  min-height: 100%;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.stage-head {
  display: flex;
  align-items: flex-end;
  gap: 18px;
  min-width: 0;
  padding: 0 2px 10px;
  border-bottom: 1px solid var(--at-line);
}

.stage-ident {
  display: grid;
  gap: 4px;
  min-width: 190px;
}

.stage-mark {
  font-size: 8px;
  letter-spacing: 0.18em;
  color: var(--at-gold);
}

.stage-context {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
  color: var(--at-ink-2);
  font-size: 11.5px;
}

.stage-context b {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-family: var(--at-serif);
  font-size: 13px;
  font-weight: 500;
  color: var(--at-ink);
}

.stage-context i {
  width: 14px;
  height: 1px;
  flex: 0 0 14px;
  background: var(--at-line-strong);
}

.stage-tabs {
  display: flex;
  align-items: stretch;
  gap: 3px;
  min-width: 0;
  padding-bottom: 0;
}

.stage-tab {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px 9px;
  border: 1px solid transparent;
  border-bottom: 0;
  color: var(--at-ink-3);
  font-size: 12px;
  line-height: 1;
  text-decoration: none;
  transition: color 140ms ease, background 140ms ease, border-color 140ms ease;
}

.stage-tab:hover {
  color: var(--at-ink);
  background: rgba(166, 124, 52, 0.06);
}

.stage-tab.is-on {
  color: var(--at-ink);
  border-color: var(--at-line);
  background: var(--at-paper-2);
}

.stage-no {
  font-size: 8px;
  letter-spacing: 0.08em;
  color: var(--at-gold);
}

.stage-tab.is-on .stage-no {
  color: var(--at-gold);
}

.stage-hint {
  margin-left: auto;
  padding-bottom: 2px;
  font-size: 8px;
  letter-spacing: 0.08em;
  color: var(--at-ink-3);
  white-space: nowrap;
}

.stage-body {
  flex: 1;
  min-height: 0;
  display: flex;
}

.stage-body > :deep(*) {
  flex: 1;
  min-width: 0;
}

@media (max-width: 980px) {
  .stage-head {
    flex-wrap: wrap;
    align-items: flex-start;
    gap: 10px 14px;
  }

  .stage-hint {
    display: none;
  }
}

@media (max-width: 620px) {
  .stage-tabs {
    width: 100%;
  }

  .stage-tab {
    flex: 1;
    justify-content: center;
  }

  .stage-context {
    font-size: 10.5px;
  }
}
</style>
