<template>
  <el-dropdown trigger="click" :disabled="saving" @command="choose">
    <button type="button" class="agent-effort-chip" :class="{ saving }" title="Agent 思考等级">
      <el-icon><Odometer /></el-icon>
      <span>思考</span>
      <b class="mono">{{ saving ? '保存中' : current.label }}</b>
    </button>
    <template #dropdown>
      <el-dropdown-menu>
        <el-dropdown-item
          v-for="opt in OPTIONS"
          :key="opt.value"
          :command="opt.value"
          :disabled="saving"
        >
          <span class="agent-effort-option">
            <b>{{ effort === opt.value ? '✓ ' : '' }}{{ opt.label }}</b>
            <small>{{ opt.desc }}</small>
          </span>
        </el-dropdown-item>
      </el-dropdown-menu>
    </template>
  </el-dropdown>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Odometer } from '@element-plus/icons-vue'
import { api } from '../api/client'

type Effort = 'minimal' | 'low' | 'medium' | 'high' | 'xhigh' | 'max'

const OPTIONS: Array<{ value: Effort; label: string; desc: string }> = [
  { value: 'minimal', label: '极简', desc: '最少思考，最快' },
  { value: 'low', label: '低', desc: '省时，适合闲聊/改写' },
  { value: 'medium', label: '中', desc: '速度与深度平衡' },
  { value: 'high', label: '高', desc: '细想，适合复杂任务' },
  { value: 'xhigh', label: '超高', desc: '更深，耗时更长' },
  { value: 'max', label: '最深', desc: '当前默认，最慢' },
]

const effort = ref<Effort>('max')
const saving = ref(false)
const current = computed(() => OPTIONS.find(o => o.value === effort.value) || OPTIONS[OPTIONS.length - 1])

async function load() {
  try {
    const d: any = (await api.getModelSettings()).data
    const v = String(d?.llm?.agent_effort || 'max')
    if (OPTIONS.some(o => o.value === v)) effort.value = v as Effort
  } catch {}
}

async function choose(value: string) {
  if (value === effort.value || saving.value) return
  const prev = effort.value
  effort.value = value as Effort
  saving.value = true
  try {
    await api.saveModelSettings({ llm: { agent_effort: value } })
    ElMessage.success(`Agent 思考等级：${current.value.label}（下一轮生效）`)
  } catch (e: any) {
    effort.value = prev
    ElMessage.error('保存思考等级失败：' + (e?.response?.data?.msg || e?.message || '未知错误'))
  } finally {
    saving.value = false
  }
}

function onFocus() { void load() }

onMounted(() => {
  void load()
  window.addEventListener('focus', onFocus)
})
onBeforeUnmount(() => window.removeEventListener('focus', onFocus))
</script>

<style scoped>
.agent-effort-chip {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  height: 28px;
  margin-left: 2px;
  padding: 0 8px;
  border: 1px solid var(--at-line, var(--studio-line, #d9d9d9));
  border-radius: 999px;
  background: transparent;
  color: var(--at-muted, var(--studio-ink-3, #777));
  font: inherit;
  font-size: 10.5px;
  cursor: pointer;
  white-space: nowrap;
}
.agent-effort-chip:hover {
  border-color: var(--at-line-strong, var(--studio-ink-3, #bbb));
  color: var(--at-ink, var(--studio-ink, #222));
  background: var(--at-paper-2, var(--studio-paper-2, #f6f6f6));
}
.agent-effort-chip.saving { opacity: .65; cursor: wait; }
.agent-effort-chip b {
  color: var(--at-ink-3, var(--studio-ink-3, #999));
  font-size: 9px;
  font-weight: 500;
}
.agent-effort-option {
  display: flex;
  align-items: baseline;
  gap: 10px;
  min-width: 168px;
}
.agent-effort-option b { font-size: 12px; font-weight: 600; }
.agent-effort-option small { color: var(--at-muted, var(--studio-ink-3, #999)); font-size: 10px; }
</style>
