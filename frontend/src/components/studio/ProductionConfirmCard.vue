<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{
  job: any
  plan?: any
  busy?: string
  now?: number
}>()

const emit = defineEmits<{
  approve: []
  cancel: []
  pause: []
  resume: []
  retry: []
  requote: []
  refresh: []
  dismiss: []
  open: []
}>()

const quote = computed(() => props.job?.quote || {})
const capacity = computed(() => props.job?.capacity || {})
const status = computed(() => String(props.job?.status || ''))
const plan = computed(() => props.plan || {})
const expiresMs = computed(() => {
  const raw = String(quote.value.expires_at || '')
  if (!raw) return 0
  const ms = Date.parse(raw)
  return Number.isFinite(ms) ? ms : 0
})
const expired = computed(() => expiresMs.value > 0 && (props.now || Date.now()) >= expiresMs.value)
const stateLabel = computed(() => {
  if (false) return '报价已过期'
  const labels: Record<string, string> = {
    waiting: '等待接单',
    quoted: '待确认',
    capacity_changed: '容量变化',
    submitted: '已送出',
    queued: '排队中',
    running: '生成中',
    completed: '已送达',
    failed: '生成失败',
    cancelled: '已取消',
  }
  return labels[status.value] || status.value || '待确认'
})
const stateClass = computed(() => ({
  expired: false,
  [status.value]: true,
}))
const needsComfyStart = computed(() => {
  const reasons = Array.isArray(capacity.value.reasons) ? capacity.value.reasons : []
  const action = capacity.value.recommended_action || {}
  return status.value === 'quoted'
    && capacity.value.state === 'unavailable'
    && reasons.includes('COMFYUI_OFFLINE')
    && action.type === 'prepare_model'
})
const canApprove = computed(() => status.value === 'waiting' && props.busy !== 'approve')
const canRequote = computed(() =>
  status.value === 'failed' || status.value === 'cancelled'
)
const canPause = computed(() =>
  ['submitted', 'queued', 'running'].includes(status.value) && props.busy !== 'pause'
)
const canResume = computed(() => status.value === 'paused' && props.busy !== 'resume')
const canCancel = computed(() =>
  ['waiting', 'submitted', 'queued', 'running', 'paused'].includes(status.value) && props.busy !== 'cancel'
)
const canRetry = computed(() =>
  ['failed', 'cancelled'].includes(status.value) && props.busy !== 'retry'
)
const approveLabel = computed(() => {
  if (props.busy === 'approve') return '提交中…'
  return '交给 L-Port'
})
const requoteLabel = computed(() => (props.busy === 'requote' ? '提交中…' : '重新生成任务单'))
/** 任务单四字段：这是交给 L-Port 的东西，确认前先让人看清。 */
const taskOrder = computed(() => props.job?.task_order || {})
const sourceNames = computed(() => {
  const list = taskOrder.value.Task_Sources || []
  return list.map((s: any) => s.name || String(s.url || '').split('/').pop() || '资源')
})
const routeLabel = computed(() => {
  const route = String(quote.value.route || '')
  if (route === 'local') return '本地'
  if (route === 'cloud') return '云端'
  return route || ''
})
const costLabel = computed(() => {
  const cost = quote.value.estimated_cost || {}
  return `${cost.amount ?? 0} ${cost.currency || 'CNY'}`
})
const sizeLabel = computed(() => {
  if (!quote.value.width || !quote.value.height) return ''
  return `${quote.value.width}×${quote.value.height}`
})
const etaLabel = computed(() => (quote.value.estimated_time_sec ? `${quote.value.estimated_time_sec} 秒` : ''))
/** L-Port 返回的执行计划：它打算怎么画，确认前先让人看懂。 */
const execPlan = computed(() => quote.value.execution_plan || {})
const TASK_TEXT: Record<string, string> = {
  txt2img: '文生图',
  img2img: '图生图',
  inpaint: '局部重绘',
}
const taskLabel = computed(() => TASK_TEXT[String(execPlan.value.task_type || '')] || '')
const WARNING_TEXT: Record<string, string> = {
  'assets.base.ignored': '有底图，但当前模板只能文生图，底图不会生效',
  'assets.mask.ignored': '有蒙版，但当前模板不支持局部重绘',
  'assets.ref.prompt_only': '参考图只进提示词，不参与图像条件',
  'assets.base.slot_missing': '模板没有图片输入槽，底图无处可填',
  'assets.mask.slot_missing': '模板没有蒙版槽',
  'assets.not_applied': '素材已排进计划，但执行面尚未生效',
  'batch.clamped': '请求多张，当前一次只能出 1 张',
  'template.requires_image.missing': '模板需要输入图，但这次没给',
  'template.only_candidate': '只有这一个可用模板，确认是否对题',
}
const warningList = computed(() =>
  (execPlan.value.warnings || []).map((code: string) => WARNING_TEXT[code] || code),
)
const vramLabel = computed(() => {
  const mb = Number(capacity.value.vram_free_mb || 0)
  return mb > 0 ? `${(mb / 1024).toFixed(1)}GB` : ''
})
const recommendation = computed(() => {
  const rec = capacity.value.recommended_action || {}
  return String(rec.label || rec.message || '')
})
const metaLine = computed(() =>
  [taskLabel.value, quote.value.workflow_name, sizeLabel.value, etaLabel.value, costLabel.value, routeLabel.value]
    .filter(Boolean)
    .join(' · '),
)
const detailTip = computed(() => {
  const bits = [plan.value.id || props.job?.plan_id, props.job?.job_id].filter(Boolean)
  if (capacity.value.reasons?.length) bits.push(`原因 ${capacity.value.reasons.join(' / ')}`)
  if (capacity.value.risks?.length) bits.push(`风险 ${capacity.value.risks.join(' / ')}`)
  return bits.join(' · ')
})
const compactAlert = computed(() => {
  if (status.value === 'capacity_changed') {
    return `容量已变化${vramLabel.value ? `（空闲 ${vramLabel.value}）` : ''}，需重新询价`
  }
  if (status.value !== 'quoted') return ''
  if (capacity.value.state !== 'unavailable') return ''
  if (needsComfyStart.value) return '确认后自动启动 ComfyUI，约 30–120 秒'
  return `容量不足${vramLabel.value ? `（空闲 ${vramLabel.value}）` : ''}，暂不能执行${recommendation.value ? ` · ${recommendation.value}` : ''}`
})
const alertTone = computed(() => {
  if (status.value === 'capacity_changed') return 'danger'
  if (status.value === 'quoted' && capacity.value.state === 'unavailable' && !needsComfyStart.value) return 'danger'
  return 'info'
})
const isTracking = computed(() => ['submitted', 'queued', 'running', 'completed', 'failed', 'cancelled'].includes(status.value))
const isRunning = computed(() => ['submitted', 'queued', 'running'].includes(status.value))
const isTerminal = computed(() => ['completed', 'failed', 'cancelled'].includes(status.value))
const feedback = computed(() => {
  if (status.value === 'submitted') return '已接单，正在排队；完成后自动更新成图。'
  if (status.value === 'queued') return 'L-Port 正在等 GPU，前面任务完成后开始生成。'
  if (status.value === 'running') return '正在生成，完成后自动更新。'
  if (status.value === 'completed') return '成图与回执已入库，可直接查看。'
  if (status.value === 'failed') return String(props.job?.error || '执行失败，查看日志或重新询价。').slice(0, 110)
  if (status.value === 'cancelled') return '制作单已终止，不再占用 L-Port 队列。'
  return ''
})
const feedbackTone = computed(() => {
  if (isRunning.value) return 'warn'
  if (status.value === 'completed') return 'ok'
  if (status.value === 'failed' || status.value === 'cancelled') return 'danger'
  return 'info'
})
const artifact = computed(() => props.job?.artifact || {})
const receiptText = computed(() => {
  const receipt = props.job?.receipt || {}
  if (receipt.status === 'done') return '回执已入库'
  if (receipt.status) return `回执 ${receipt.status}`
  return '等待回执'
})
</script>

<template>
  <article class="production-confirm" aria-label="制作确认" :title="detailTip">
    <header class="pc-head">
      <div class="pc-title">
        <b>{{ plan.title || '制作确认' }}</b>
        <span class="pc-meta">{{ metaLine }}</span>
      </div>
      <span class="pc-state" :class="stateClass">{{ stateLabel }}</span>
    </header>

    <div v-if="taskOrder.Task_ID" class="pc-task">
      <div class="pc-task-title">{{ taskOrder.Task_Description || '任务单' }}</div>
      <div v-if="sourceNames.length" class="pc-task-src">资源 {{ sourceNames.length }} 个：{{ sourceNames.join('、') }}</div>
      <details v-if="taskOrder.Task_Doc" class="pc-task-doc">
        <summary>详细说明</summary>
        <pre>{{ taskOrder.Task_Doc }}</pre>
      </details>
    </div>

    <div v-if="compactAlert" class="pc-alert" :class="alertTone">
      <span class="pc-mark" aria-hidden="true" />
      <span>{{ compactAlert }}</span>
    </div>
    <div v-else-if="feedback" class="pc-alert" :class="feedbackTone">
      <span v-if="isRunning" class="pc-pulse" aria-hidden="true" />
      <span v-else class="pc-mark" aria-hidden="true" />
      <span>{{ feedback }}</span>
    </div>

    <ul v-if="warningList.length && status === 'waiting'" class="pc-warns">
      <li v-for="w in warningList" :key="w">{{ w }}</li>
    </ul>

    <div v-if="artifact.url" class="pc-artifact">
      <a :href="artifact.url" target="_blank" rel="noopener">
        <img :src="artifact.url" alt="L-Port 成图" />
      </a>
      <div class="pc-artifact-meta">
        <span>{{ receiptText }}</span>
        <span class="mono">{{ job.task_id || '' }}</span>
      </div>
    </div>

    <div class="pc-actions">
      <button
        v-if="canRequote"
        type="button"
        :disabled="busy === 'requote'"
        @click="emit('requote')"
      >
        {{ requoteLabel }}
      </button>
      <button
        v-if="status === 'waiting'"
        type="button"
        class="pc-primary"
        :disabled="!canApprove"
        @click="emit('approve')"
      >
        {{ approveLabel }}
      </button>
      <button v-if="canPause" type="button" :disabled="busy === 'pause'" @click="emit('pause')">暂停</button>
      <button v-if="canResume" type="button" :disabled="busy === 'resume'" @click="emit('resume')">继续</button>
      <button v-if="canCancel" type="button" :disabled="busy === 'cancel'" @click="emit('cancel')">取消</button>
      <button v-if="canRetry" type="button" :disabled="busy === 'retry'" @click="emit('retry')">重试</button>
      <button v-if="isTerminal" type="button" @click="emit('dismiss')">关闭</button>
      <button v-if="isTracking" type="button" @click="emit('refresh')">刷新</button>
      <button type="button" class="pc-link" @click="emit('open')">在创作页查看 ↗</button>
    </div>
  </article>
</template>

<style scoped>
.production-confirm {
  border: 1px solid #ffd1e8;
  border-radius: 14px;
  background: #fff;
  padding: 10px 12px;
  display: flex;
  flex-direction: column;
  gap: 7px;
  max-width: 560px;
  box-shadow: 0 6px 18px rgb(122 59 85 / 5%);
}
.pc-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 10px; }
.pc-title { min-width: 0; display: flex; flex-direction: column; gap: 1px; }
.pc-title b { font-size: 13.5px; line-height: 1.35; color: #7a3b55; }
.pc-meta {
  font-size: 10.5px;
  line-height: 1.4;
  color: #b97a91;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.pc-state {
  flex: 0 0 auto;
  font-size: 10.5px;
  font-weight: 800;
  border-radius: 999px;
  padding: 2px 8px;
  border: 1px solid #ffd1e8;
  background: #fff5f9;
  color: #b97a91;
}
.pc-task {
  margin: 8px 0 10px;
  padding: 8px 10px;
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.04);
  border: 1px solid rgba(255, 255, 255, 0.07);
}
.pc-task-title { font-size: 12.5px; line-height: 1.5; color: #e6e6ea; }
.pc-task-src { margin-top: 4px; font-size: 11.5px; color: #9aa0ad; word-break: break-word; }
.pc-task-doc { margin-top: 6px; }
.pc-task-doc summary { font-size: 11.5px; color: #8b93a3; cursor: pointer; }
.pc-task-doc pre {
  margin: 6px 0 0;
  max-height: 180px;
  overflow: auto;
  font-size: 11.5px;
  line-height: 1.55;
  color: #b9bfcc;
  white-space: pre-wrap;
  word-break: break-word;
}
.pc-warns {
  margin: 0;
  padding: 5px 8px 5px 20px;
  border-radius: 8px;
  border: 1px solid #ffe0ad;
  background: #fff7e8;
  color: #b87912;
  font-size: 11px;
  line-height: 1.5;
}
.pc-warns li { word-break: break-word; }
.pc-state.completed { background: #eefbf3; border-color: #b7e8c9; color: #238a52; }
.pc-state.failed, .pc-state.cancelled, .pc-state.expired, .pc-state.capacity_changed {
  background: #fff1f3; border-color: #ffc9d3; color: #c94a63;
}
.pc-state.running, .pc-state.queued, .pc-state.submitted {
  background: #fff7e8; border-color: #ffe0ad; color: #b87912;
}
.pc-alert {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  border-radius: 8px;
  padding: 5px 8px;
  font-size: 11px;
  line-height: 1.45;
  word-break: break-word;
}
.pc-alert.info { background: #fff9fc; border: 1px solid #ffe4ef; color: #a0677d; }
.pc-alert.warn { background: #fff7e8; border: 1px solid #ffe0ad; color: #b87912; }
.pc-alert.ok { background: #eefbf3; border: 1px solid #b7e8c9; color: #238a52; }
.pc-alert.danger { background: #fff1f3; border: 1px solid #ffc9d3; color: #c94a63; }
.pc-mark {
  width: 5px;
  height: 5px;
  margin-top: 6px;
  border-radius: 50%;
  background: currentcolor;
  opacity: .65;
  flex: 0 0 auto;
}
.pc-pulse {
  width: 7px;
  height: 7px;
  margin-top: 4px;
  border-radius: 50%;
  background: #ff7aa8;
  box-shadow: 0 0 0 0 rgb(255 122 168 / 50%);
  animation: pc-pulse 1.6s infinite;
  flex: 0 0 auto;
}
@keyframes pc-pulse {
  0% { box-shadow: 0 0 0 0 rgb(255 122 168 / 45%); }
  70% { box-shadow: 0 0 0 6px rgb(255 122 168 / 0%); }
  100% { box-shadow: 0 0 0 0 rgb(255 122 168 / 0%); }
}
.pc-artifact { border: 1px solid #ffd1e8; border-radius: 10px; overflow: hidden; background: #fff; }
.pc-artifact a { display: block; }
.pc-artifact img { width: 100%; max-height: min(30vh, 260px); object-fit: contain; display: block; background: #fff8fb; }
.pc-artifact-meta { display: flex; justify-content: space-between; gap: 8px; padding: 5px 8px; border-top: 1px solid #fff0f6; font-size: 10px; color: #a0677d; word-break: break-all; }
.pc-actions { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.pc-actions button {
  border: 1px solid #ffd1e8;
  border-radius: 999px;
  background: #fff;
  color: #a0677d;
  padding: 4px 11px;
  font-size: 11.5px;
  font-weight: 700;
  line-height: 1.3;
  cursor: pointer;
}
.pc-actions button:disabled { opacity: .55; cursor: not-allowed; }
.pc-actions .pc-primary { background: #ff7aa8; border-color: #ff7aa8; color: #fff; }
.pc-actions .pc-link { border-color: transparent; color: #b97a91; padding-inline: 2px; }
</style>
