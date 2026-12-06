<template>
  <section class="task-rail" :class="{ embedded }" aria-label="任务单">
    <header v-if="!embedded" class="rail-head">
      <div class="rail-title">
        <span class="mono">A2A / ORDERS</span>
        <b>任务单 <em>{{ orders.length }}</em></b>
      </div>
      <div class="rail-actions">
        <button class="rail-btn" type="button" :disabled="refreshing" title="刷新任务单" aria-label="刷新任务单" @click="load(true)">
          <Refresh class="ico" :class="{ spinning: refreshing }" />
        </button>
        <button class="rail-btn rail-close" type="button" title="关闭任务单" aria-label="关闭任务单" @click="$emit('close')">
          <Close class="ico" />
        </button>
      </div>
    </header>
    <header v-else class="rail-head rail-head-compact">
      <span class="mono">{{ orders.length }} ORDERS</span>
      <button class="rail-btn" type="button" :disabled="refreshing" title="刷新任务单" aria-label="刷新任务单" @click="load(true)">
        <Refresh class="ico" :class="{ spinning: refreshing }" />
      </button>
    </header>

    <p v-if="error" class="rail-alert">
      {{ error }}
      <button type="button" @click="load(true)">重试</button>
    </p>

    <div class="rail-list" aria-live="polite">
      <p v-if="loading && !orders.length" class="rail-note">读取任务单…</p>
      <p v-else-if="!orders.length" class="rail-note">还没有提交给 L-Port 的任务单</p>
      <template v-else>
        <div v-for="order in orders" :key="order.job_id" class="order-block" :class="{ open: expandedId === order.job_id }">
        <button
          class="order-row"
          type="button"
          :aria-expanded="expandedId === order.job_id"
          :aria-controls="`task-detail-${order.job_id}`"
          @click="toggle(order)"
        >
          <span class="order-id mono" :title="order.job_id">{{ order.job_id }}</span>
          <span class="order-status" :class="`is-${statusGroup(order)}`">{{ statusText(order) }}</span>
          <span
            v-if="canCancel(order)"
            class="order-cancel"
            :class="{ busy: cancellingId === order.job_id }"
            :title="cancellingId === order.job_id ? '取消中…' : '取消任务单'"
            @click.stop="cancelOrder(order)"
          >{{ cancellingId === order.job_id ? '…' : '×' }}</span>
        </button>

        <div v-if="expandedId === order.job_id" :id="`task-detail-${order.job_id}`" class="order-detail">
          <p v-if="detailLoading" class="detail-note">读取详情…</p>
          <p v-else-if="detailError" class="detail-note error">{{ detailError }}</p>
          <template v-else-if="detail">
            <p class="detail-title">{{ orderTitle(detail) }}</p>
            <p v-if="detailSub(detail)" class="detail-sub">{{ detailSub(detail) }}</p>

            <div v-if="detail.status === 'running'" class="detail-progress">
              <span>{{ detail.progress?.label || detail.progress?.node || '执行中' }}</span>
              <span v-if="detail.progress?.mode === 'determinate'">{{ detail.progress.percent ?? 0 }}%</span>
            </div>

            <dl class="detail-grid">
              <dt>模板</dt>
              <dd>{{ workflowText(detail) }}</dd>
              <dt>尺寸</dt>
              <dd>{{ sizeText(detail) }}</dd>
              <dt>耗时</dt>
              <dd>{{ durationText(detail.task?.elapsed_sec) }}</dd>
              <dt>费用</dt>
              <dd>{{ costText(detail) }}</dd>
            </dl>

            <div v-if="canCancel(detail)" class="detail-actions">
              <button
                class="detail-action danger"
                type="button"
                :disabled="cancellingId === detail.job_id"
                @click="cancelOrder(detail)"
              >
                {{ cancellingId === detail.job_id ? '取消中…' : '取消任务单' }}
              </button>
            </div>
            <p v-if="cancelError" class="detail-note error">{{ cancelError }}</p>

            <p v-if="statusNote(detail)" class="detail-state">{{ statusNote(detail) }}</p>
            <p v-if="detail.last_event?.message" class="detail-event">
              <span class="mono">最近</span>{{ detail.last_event.message }}
            </p>
            <img v-if="detail.task?.image_url" class="detail-image" :src="detail.task.image_url" :alt="orderTitle(detail)" loading="lazy" />
          </template>
        </div>
      </div>
      </template>
    </div>

    <footer v-if="!embedded" class="rail-foot mono">
      <span>{{ orders.length }} ORDERS</span>
      <span>4S AUTO</span>
    </footer>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { Close, Refresh } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { fetchOrder, fetchOrders, type A2AOrder } from '../api/orders'
import { artPlanApi } from '../api/art'

defineOptions({ name: 'TaskOrderRail' })
const props = withDefaults(defineProps<{ embedded?: boolean }>(), { embedded: false })
defineEmits<{ close: [] }>()

type StatusGroup = 'running' | 'waiting' | 'paused' | 'done' | 'failed' | 'cancelled'

const orders = ref<A2AOrder[]>([])
const loading = ref(true)
const refreshing = ref(false)
const error = ref('')
const expandedId = ref('')
const detailLoading = ref(false)
const detailError = ref('')
const details = ref<Record<string, A2AOrder>>({})
const cancellingId = ref('')
const cancelError = ref('')

let timer: ReturnType<typeof setTimeout> | undefined
let mounted = false
let listSequence = 0
let detailSequence = 0

const detail = computed(() => (expandedId.value ? details.value[expandedId.value] || orders.value.find((row) => row.job_id === expandedId.value) : null))

function statusGroup(order: A2AOrder): StatusGroup {
  if (order.status === 'running') return 'running'
  if (order.status === 'paused') return 'paused'
  if (order.status === 'completed') return 'done'
  if (order.status === 'cancelled') return 'cancelled'
  if (order.status === 'failed') return 'failed'
  return 'waiting'
}

function statusText(order: A2AOrder): string {
  if (order.status_label) return order.status_label
  return {
    running: '进行中', waiting: '等待中', paused: '已暂停',
    done: '已完成', failed: '失败', cancelled: '已取消',
  }[statusGroup(order)]
}

function orderTitle(order: A2AOrder): string {
  return order.title || order.plan_title || '未命名任务'
}

function detailSub(order: A2AOrder): string {
  const title = orderTitle(order)
  const parts: string[] = []
  if (order.project_name) parts.push(order.project_name)
  if (order.plan_title && order.plan_title !== title) parts.push(order.plan_title)
  return parts.join(' · ')
}

function workflowText(order: A2AOrder): string {
  return order.workflow_name || order.template_id || '—'
}

function sizeText(order: A2AOrder): string {
  return order.width && order.height ? `${order.width}×${order.height}` : '—'
}

function durationText(seconds?: number | null): string {
  if (!seconds || seconds < 1) return '—'
  const total = Math.floor(seconds)
  const min = Math.floor(total / 60)
  const sec = total % 60
  return min ? `${min}m ${String(sec).padStart(2, '0')}s` : `${sec}s`
}

function costText(order: A2AOrder): string {
  const cost = order.estimated_cost || {}
  return `${cost.amount ?? 0} ${cost.currency || 'CNY'}`
}

function statusNote(order: A2AOrder): string {
  if (order.status === 'cancelled') return order.status_reason || '已取消'
  return order.status_reason || ''
}

/** 非终态都能取消；waiting 单后端只作废本地账本，不打远端。 */
function canCancel(order: A2AOrder | null): boolean {
  if (!order) return false
  return ['waiting', 'submitted', 'queued', 'running', 'blocked', 'paused'].includes(String(order.status || ''))
}

async function cancelOrder(order: A2AOrder) {
  const jobId = order.job_id
  if (!jobId || cancellingId.value) return
  cancellingId.value = jobId
  cancelError.value = ''
  try {
    const res: any = await artPlanApi.cancelProduction(jobId)
    if (res && typeof res.code === 'number' && res.code !== 0) {
      throw new Error(res.msg || '取消失败')
    }
    ElMessage.success('任务单已取消')
    details.value = {}
    await load(true)
    if (expandedId.value === jobId) await loadDetail(jobId)
  } catch (reason) {
    cancelError.value = reason instanceof Error ? reason.message : '取消失败'
    ElMessage.error(cancelError.value.slice(0, 120))
  } finally {
    cancellingId.value = ''
  }
}

async function load(manual = false) {
  if (!mounted) return
  const sequence = ++listSequence
  refreshing.value = true
  if (manual) error.value = ''
  try {
    const data = await fetchOrders({ limit: 100 })
    if (!mounted || sequence !== listSequence) return
    orders.value = data.items || []
    error.value = ''
  } catch (reason) {
    if (!mounted || sequence !== listSequence) return
    error.value = reason instanceof Error ? reason.message : '任务单同步失败'
  } finally {
    if (mounted && sequence === listSequence) {
      refreshing.value = false
      loading.value = false
    }
  }
}

async function loadDetail(jobId: string) {
  const sequence = ++detailSequence
  detailLoading.value = true
  detailError.value = ''
  try {
    const data = await fetchOrder(jobId)
    if (sequence !== detailSequence) return
    details.value = { ...details.value, [jobId]: data }
  } catch (reason) {
    if (sequence !== detailSequence) return
    detailError.value = reason instanceof Error ? reason.message : '任务单详情加载失败'
  } finally {
    if (sequence === detailSequence) detailLoading.value = false
  }
}

function toggle(order: A2AOrder) {
  if (expandedId.value === order.job_id) {
    expandedId.value = ''
    detailSequence += 1
    detailLoading.value = false
    return
  }
  expandedId.value = order.job_id
  detailError.value = ''
  cancelError.value = ''
  if (!details.value[order.job_id]) void loadDetail(order.job_id)
}

function onVisibilityChange() {
  if (!document.hidden) void load()
}

/** 有单在跑就 4 秒盯一次，全静止时降到 12 秒；避免侧栏一直全量拉任务单。 */
function pollDelay(): number {
  const busy = orders.value.some(
    (o) => o.status === 'running' || o.status === 'queued' || o.status === 'submitted' || o.status === 'waiting',
  )
  return busy ? 4000 : 12000
}

function scheduleNext() {
  timer = window.setTimeout(async () => {
    if (!document.hidden) await load()
    if (mounted) scheduleNext()
  }, pollDelay())
}

onMounted(() => {
  mounted = true
  void load()
  scheduleNext()
  document.addEventListener('visibilitychange', onVisibilityChange)
})

onUnmounted(() => {
  mounted = false
  if (timer) window.clearTimeout(timer)
  document.removeEventListener('visibilitychange', onVisibilityChange)
})
</script>

<style scoped>
.task-rail {
  display: flex;
  min-height: 0;
  height: 100%;
  flex-direction: column;
  background: var(--at-paper-3);
  color: var(--at-ink);
}

.task-rail.embedded { flex: 1 1 auto; width: 100%; min-width: 0; background: transparent; }
.task-rail.embedded .rail-list { padding: 0 0 6px; }
.rail-head-compact {
  align-items: center;
  min-height: 28px;
  padding: 0 0 8px;
}
.rail-head-compact .mono { color: var(--at-muted); font-size: 7.5px; letter-spacing: 0.12em; }

.rail-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
  flex: 0 0 auto;
  padding: 18px 14px 12px;
  border-bottom: 1px solid var(--at-line);
}

.rail-title { display: grid; gap: 5px; min-width: 0; }
.rail-title .mono { color: var(--at-gold); font-size: 7.5px; letter-spacing: 0.16em; }
.rail-title b { font-family: var(--at-serif); font-size: 19px; font-weight: 600; line-height: 1; }
.rail-title em { margin-left: 5px; color: var(--at-muted); font-family: var(--at-mono); font-size: 10px; font-style: normal; }
.rail-actions { display: flex; align-items: center; gap: 2px; }

.rail-btn {
  display: grid;
  width: 28px;
  height: 28px;
  place-items: center;
  border: 1px solid transparent;
  background: transparent;
  color: var(--at-muted);
  cursor: pointer;
}
.rail-btn:hover { border-color: var(--at-line); color: var(--at-ink); }
.rail-btn:disabled { cursor: wait; opacity: 0.6; }
.rail-btn .ico { width: 13px; height: 13px; }
.rail-close { display: none; }

.rail-alert {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin: 10px 12px 0;
  padding: 7px 8px;
  border: 1px solid color-mix(in srgb, var(--at-danger, #b4473f) 34%, var(--at-line));
  color: var(--at-danger, #b4473f);
  font-size: 9px;
  line-height: 1.45;
}
.rail-alert button { flex: 0 0 auto; padding: 0; border: 0; background: transparent; color: inherit; font: inherit; text-decoration: underline; cursor: pointer; }

.rail-list { min-height: 0; flex: 1; overflow-y: auto; padding: 6px 10px 14px; }
.rail-note { margin: 16px 6px; color: var(--at-muted); font-size: 10px; line-height: 1.7; }

.order-block { border-bottom: 1px solid var(--at-line); }
.order-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  width: 100%;
  min-height: 40px;
  padding: 7px 4px;
  border: 0;
  background: transparent;
  text-align: left;
  cursor: pointer;
}
.order-row:hover { background: rgba(255, 253, 250, 0.72); }
.order-row:focus-visible { outline: 1px solid var(--at-gold); outline-offset: -1px; }
.order-block.open .order-row { background: var(--at-paper-2); }

.order-id { min-width: 0; overflow: hidden; color: var(--at-ink-2); font-size: 9.5px; letter-spacing: -0.02em; text-overflow: ellipsis; white-space: nowrap; }
.order-status {
  flex: 0 0 auto;
  padding: 3px 7px;
  border: 1px solid var(--at-line);
  font-size: 9px;
  line-height: 1;
  white-space: nowrap;
}
.order-status.is-running { border-color: rgba(61, 111, 158, 0.36); background: rgba(61, 111, 158, 0.08); color: #3d6f9e; }
.order-status.is-waiting { border-color: rgba(169, 119, 22, 0.34); background: rgba(169, 119, 22, 0.08); color: #a97716; }
.order-status.is-done { border-color: rgba(63, 125, 87, 0.34); background: rgba(63, 125, 87, 0.08); color: #3f7d57; }
.order-status.is-failed { border-color: rgba(180, 71, 63, 0.34); background: rgba(180, 71, 63, 0.08); color: #b4473f; }
.order-status.is-cancelled { border-color: rgba(122, 113, 101, 0.28); background: rgba(122, 113, 101, 0.07); color: #7a7165; }

.order-cancel {
  flex: 0 0 auto;
  width: 18px;
  height: 18px;
  display: grid;
  place-items: center;
  color: var(--at-muted);
  font-size: 13px;
  line-height: 1;
  opacity: 0.5;
  cursor: pointer;
  transition: opacity 0.15s, color 0.15s;
}
.order-row:hover .order-cancel { opacity: 1; }
.order-cancel:hover { color: #b4473f; }
.order-cancel.busy { opacity: 1; cursor: wait; }

.order-detail { padding: 4px 4px 12px; }
.detail-title { margin: 0 0 3px; font-family: var(--at-serif); font-size: 12.5px; font-weight: 600; line-height: 1.45; }
.detail-sub { margin: 0 0 9px; color: var(--at-muted); font-size: 9.5px; line-height: 1.55; }
.detail-progress { display: flex; justify-content: space-between; gap: 8px; margin: 0 0 8px; padding: 5px 7px; border-left: 2px solid #3d6f9e; background: rgba(61, 111, 158, 0.06); color: #3d6f9e; font-size: 9px; line-height: 1.45; }
.detail-grid { display: grid; grid-template-columns: 34px minmax(0, 1fr); gap: 4px 8px; margin: 0 0 8px; font-size: 9.5px; line-height: 1.45; }
.detail-grid dt { color: var(--at-muted); }
.detail-grid dd { margin: 0; color: var(--at-ink-2); overflow-wrap: anywhere; }
.detail-actions { display: flex; gap: 6px; margin: 0 0 8px; }
.detail-action {
  padding: 4px 10px;
  border: 1px solid var(--at-line);
  background: transparent;
  color: var(--at-ink-2);
  font-size: 9.5px;
  line-height: 1.3;
  cursor: pointer;
}
.detail-action:hover:not(:disabled) { border-color: var(--at-gold); color: var(--at-ink); }
.detail-action.danger { border-color: rgba(180, 71, 63, 0.34); color: #b4473f; }
.detail-action.danger:hover:not(:disabled) { background: rgba(180, 71, 63, 0.06); }
.detail-action:disabled { opacity: 0.55; cursor: wait; }
.detail-state { margin: 0 0 7px; color: var(--at-ink-2); font-size: 9.5px; line-height: 1.55; }
.detail-event { margin: 0; padding-top: 7px; border-top: 1px solid var(--at-line); color: var(--at-ink-2); font-size: 9.5px; line-height: 1.55; overflow-wrap: anywhere; }
.detail-event .mono { margin-right: 5px; color: var(--at-muted); font-size: 8px; }
.detail-note { margin: 0 0 8px; color: var(--at-muted); font-size: 9.5px; line-height: 1.55; }
.detail-note.error { color: #b4473f; }
.detail-image { display: block; width: 100%; max-height: 150px; margin-top: 8px; border: 1px solid var(--at-line); object-fit: contain; background: var(--at-paper-2); }

.rail-foot { display: flex; justify-content: space-between; gap: 8px; flex: 0 0 auto; padding: 9px 14px 12px; border-top: 1px solid var(--at-line); color: var(--at-muted); font-size: 7.5px; letter-spacing: 0.1em; }

.spinning { animation: rail-spin 800ms linear infinite; }
@keyframes rail-spin { to { transform: rotate(360deg); } }

@media (max-width: 1180px) {
  .rail-close { display: grid; }
}
</style>
