<template>
  <div
    v-if="runtime.visible && ready"
    ref="shellEl"
    class="agent-orb-shell"
    :class="{ 'is-open': expanded, 'is-dragging': dragging }"
    :style="{ left: `${pos.x}px`, top: `${pos.y}px` }"
  >
    <Transition name="agent-float">
      <section
        v-if="expanded"
        class="agent-float-panel"
        :class="`anchor-x-${anchorX} anchor-y-${anchorY}`"
        :style="panelStyle"
        role="dialog"
        aria-label="莉露 Agent 浮窗"
      >
        <header class="float-head" title="拖动浮窗" @pointerdown="beginDrag($event, 'panel')">
          <div class="float-id">
            <span class="float-avatar">
              <img v-if="avatar && !avatarError" :src="avatar" alt="" draggable="false" @error="avatarError = true" />
              <span v-else aria-hidden="true">莉</span>
              <i class="float-avatar-dot" :class="`is-${displayStatus}`" aria-hidden="true" />
            </span>
            <span class="float-name">
              <b>莉露恩</b>
              <small>Atelier 艺术总监</small>
            </span>
          </div>
          <div class="float-head-actions">
            <span class="float-state" :class="`is-${displayStatus}`">{{ statusText }}</span>
            <button
              class="float-collapse"
              type="button"
              title="缩起浮窗"
              aria-label="缩起浮窗"
              @click.stop="collapse"
            >﹀</button>
          </div>
        </header>

        <div ref="bodyEl" class="float-body" @scroll="onBodyScroll">
          <div v-if="runtime.pending > 0" class="float-pending">
            <span><i aria-hidden="true" />{{ runtime.pending }} 个操作待确认</span>
            <button type="button" @click="openAgent">去确认</button>
          </div>

          <div v-if="!previewTurns.length" class="float-empty">
            <p>{{ runtime.isRunning || sending ? '莉露正在处理一个任务' : '有什么想做的？' }}</p>
            <span>{{ runtime.isRunning || sending ? '完成后可以在这里继续对话。' : '写一段、拆镜头、做张图，直接和莉露说。' }}</span>
            <div v-if="!runtime.isRunning && !sending" class="float-hints">
              <button v-for="hint in hints" :key="hint" type="button" @click="draft = hint">{{ hint }}</button>
            </div>
          </div>

          <div v-for="(turn, index) in previewTurns" :key="`${turn.ts}-${index}`" class="float-turn">
            <p class="float-q">{{ turn.q }}</p>
            <div class="float-a" :class="`is-${turn.status}`">
              <template v-if="displayText(turn.a)">{{ displayText(turn.a) }}</template>
              <span v-else-if="turn.status === 'running'" class="float-typing" aria-label="正在思考">
                <i /><i /><i />
              </span>
              <span v-else class="float-muted">等待回复…</span>
            </div>
          </div>

          <p v-if="loadError" class="float-error">{{ loadError }}</p>
        </div>

        <div v-if="sending || runtime.isRunning" class="float-live">
          <span class="float-live-pulse" aria-hidden="true" />
          <span class="float-live-text">{{ liveText }}</span>
          <button v-if="canStop" type="button" class="float-stop" @click="stopRun">停止</button>
        </div>

        <form class="float-composer" @submit.prevent="send">
          <textarea
            ref="composerEl"
            v-model="draft"
            rows="1"
            :placeholder="sending || runtime.isRunning ? '莉露正在运行…' : '和莉露说…'"
            :disabled="sending || runtime.isRunning"
            aria-label="和莉露说"
            @input="resizeComposer"
            @keydown.enter.exact.prevent="send"
          />
          <button
            class="float-send"
            type="submit"
            :disabled="!canSend"
            :title="canSend ? '发送' : runtime.isRunning ? '等莉露完成当前任务' : '说点什么'"
            aria-label="发送"
          >↑</button>
        </form>

        <footer class="float-foot">
          <button type="button" class="float-open" @click="openAgent">
            <span>打开完整 Agent</span>
            <span aria-hidden="true">↗</span>
          </button>
          <span class="float-key" :title="sessionKey">{{ sessionKey || '新会话' }}</span>
        </footer>
      </section>
    </Transition>

    <button
      class="agent-orb"
      :class="[`is-${displayStatus}`, { 'is-open': expanded }]"
      type="button"
      :title="orbTitle"
      :aria-label="orbTitle"
      @pointerdown="beginDrag($event, 'orb')"
      @click="onOrbClick"
    >
      <span v-if="runtime.isRunning || sending" class="orb-pulse" aria-hidden="true" />
      <img v-if="avatar && !avatarError" :src="avatar" alt="" draggable="false" @error="avatarError = true" />
      <span v-else class="orb-fallback" aria-hidden="true">莉</span>
      <span class="orb-dot" aria-hidden="true" />
      <span v-if="runtime.pending" class="orb-badge" aria-hidden="true">{{ runtime.pending > 9 ? '9+' : runtime.pending }}</span>
      <span class="orb-drag-hint" aria-hidden="true">⠿</span>
    </button>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { agentApi, DEFAULT_AGENT_PROFILE } from '../api/agent'
import { dshApi } from '../api/dsh'
import { AGENT_FOCUS_KEY, useAgentRuntimeStore } from '../stores/agentRuntime'
import { agentContext, agentContextDynamic, staticSentKey } from '../utils/agentContext'

type FloatStatus = 'idle' | 'running' | 'done' | 'error' | 'stopped'
type TurnStatus = 'running' | 'done' | 'error' | 'stopped'

interface FloatTurn {
  q: string
  a: string
  status: TurnStatus
  ts: number
  runId?: string
}

interface SessionRow {
  key: string
  dsh_session_id?: string
  last_active?: number
  created_at?: number
}

const props = withDefaults(defineProps<{ right?: string; bottom?: string }>(), {
  right: '18px',
  bottom: '76px',
})

const POS_KEY = 'atelier.agent.orb.pos'
const ORB_SIZE = 54
const MIN_GAP = 12
const router = useRouter()
const runtime = useAgentRuntimeStore()

const avatar = ref(DEFAULT_AGENT_PROFILE.avatar_url)
const avatarError = ref(false)
const ready = ref(false)
const expanded = ref(false)
const pos = ref({ x: 0, y: 0 })
const panelW = ref(330)
const panelH = ref(420)
const anchorX = ref<'left' | 'right'>('right')
const anchorY = ref<'top' | 'bottom'>('bottom')
const shellEl = ref<HTMLElement | null>(null)
const bodyEl = ref<HTMLElement | null>(null)
const composerEl = ref<HTMLTextAreaElement | null>(null)
const stickToBottom = ref(true)

const sessionKey = ref('')
const sessionSid = ref('')
const turns = ref<FloatTurn[]>([])
const draft = ref('')
const sending = ref(false)
const activeRunId = ref('')
const activeAbort = ref<AbortController | null>(null)
const loadError = ref('')
let hydrateSeq = 0
let attachedRunId = ''

const hints = ['写一段开场', '拆这组镜头', '做一张主视觉']

const panelStyle = computed(() => {
  const style: Record<string, string> = {
    width: `${panelW.value}px`,
    height: `${panelH.value}px`,
  }
  if (anchorX.value === 'right') style.right = '0px'
  else style.left = '0px'
  if (anchorY.value === 'bottom') style.bottom = '0px'
  else style.top = '0px'
  return style
})

const displayStatus = computed<FloatStatus | 'pending'>(() => {
  if (sending.value) return 'running'
  if (runtime.pending > 0 && !runtime.isRunning) return 'pending'
  return runtime.status as FloatStatus
})

const runSteps = computed(() => Number(runtime.run?.n || 0))

const statusText = computed(() => {
  if (sending.value && !runtime.isRunning) return '正在接上…'
  if (runtime.pending > 0) return `${runtime.pending} 个待确认`
  if (runtime.isRunning) return runSteps.value > 0 ? `正在思考 · ${runSteps.value} 步` : '正在思考'
  if (runtime.status === 'done') return '已完成'
  if (runtime.status === 'error') return '运行失败'
  if (runtime.status === 'stopped') return '已停止'
  return '待命'
})

const liveText = computed(() => {
  if (sending.value && !runtime.isRunning) return '正在接上莉露…'
  if (runtime.isRunning) return runSteps.value > 0 ? `莉露正在思考 · 已走 ${runSteps.value} 步` : '莉露正在思考'
  return ''
})

const orbTitle = computed(() => {
  if (expanded.value) return '缩起莉露浮窗；拖动可移动'
  if (runtime.pending > 0) return `莉露有 ${runtime.pending} 个待确认操作，点击展开`
  if (runtime.isRunning) return runSteps.value > 0 ? `莉露正在思考 · ${runSteps.value} 步，点击展开` : '莉露正在思考，点击展开'
  if (runtime.status === 'done') return '莉露已完成，点击查看'
  if (runtime.status === 'error') return '莉露运行失败，点击查看'
  if (runtime.status === 'stopped') return '莉露已停止，点击查看'
  return '打开莉露浮窗'
})

const canStop = computed(() => !!activeRunId.value || (runtime.isRunning && !!runtime.run?.id))
const canSend = computed(() => !!draft.value.trim() && !sending.value && !runtime.isRunning)
const previewTurns = computed(() => turns.value.slice(-3))

function rowsOf(raw: any): SessionRow[] {
  const data = raw?.data ?? raw
  const rows = Array.isArray(data) ? data : Array.isArray(data?.sessions) ? data.sessions : []
  return rows
    .filter((s: any) => s && String(s.key || ''))
    .map((s: any) => ({
      key: String(s.key),
      dsh_session_id: s.dsh_session_id,
      last_active: Number(s.last_active || 0),
      created_at: Number(s.created_at || 0),
    }))
}

function sortSessions(rows: SessionRow[]) {
  return [...rows].sort((a, b) => Number(b.last_active || b.created_at || 0) - Number(a.last_active || a.created_at || 0))
}

function turnKey() {
  return `agent-turns:${sessionKey.value}`
}

function runStoreKey() {
  return `agent-run:${sessionKey.value}`
}

function readPos() {
  try {
    const value = JSON.parse(localStorage.getItem(POS_KEY) || 'null')
    if (value && Number.isFinite(value.x) && Number.isFinite(value.y)) return { x: value.x, y: value.y }
  } catch {}
  return null
}

function savePos() {
  try { localStorage.setItem(POS_KEY, JSON.stringify(pos.value)) } catch {}
}

function measurePanel() {
  panelW.value = Math.min(330, Math.max(220, window.innerWidth - 24))
  panelH.value = Math.min(420, Math.max(240, window.innerHeight - 24))
}

function clampPos(x: number, y: number) {
  const width = window.innerWidth
  const height = window.innerHeight
  let minX = MIN_GAP
  let maxX = width - ORB_SIZE - MIN_GAP
  let minY = MIN_GAP
  let maxY = height - ORB_SIZE - MIN_GAP

  if (expanded.value) {
    if (anchorX.value === 'right') minX = Math.max(minX, panelW.value - ORB_SIZE + MIN_GAP)
    else maxX = Math.min(maxX, width - panelW.value - MIN_GAP)
    minY = Math.max(minY, panelH.value - ORB_SIZE + MIN_GAP)
  }

  // 极窄窗口下 min/max 会相交；取能保证面板主体可见的一侧。
  if (minX > maxX) minX = Math.max(MIN_GAP, width - ORB_SIZE - MIN_GAP)
  if (minY > maxY) minY = Math.max(MIN_GAP, height - ORB_SIZE - MIN_GAP)
  return {
    x: Math.min(Math.max(x, minX), Math.max(minX, maxX)),
    y: Math.min(Math.max(y, minY), Math.max(minY, maxY)),
  }
}

function initPosition() {
  measurePanel()
  const saved = readPos()
  if (saved) {
    pos.value = clampPos(saved.x, saved.y)
  } else {
    const right = Number.parseFloat(props.right) || 18
    const bottom = Number.parseFloat(props.bottom) || 76
    pos.value = clampPos(
      window.innerWidth - right - ORB_SIZE,
      window.innerHeight - bottom - ORB_SIZE,
    )
  }
  ready.value = true
}

function updateAnchors() {
  anchorX.value = pos.value.x + ORB_SIZE / 2 >= window.innerWidth / 2 ? 'right' : 'left'
  // 浮窗始终从悬浮球向上展开，球贴在窗口底角；这样窗口拖到顶部时不会盖住标题栏。
  anchorY.value = 'bottom'
}

function loadTurns() {
  if (!sessionKey.value) {
    turns.value = []
    return
  }
  try {
    const raw = JSON.parse(localStorage.getItem(turnKey()) || '[]')
    turns.value = Array.isArray(raw)
      ? raw
          .filter((t: any) => t && typeof t.q === 'string')
          .slice(-30)
          .map((t: any) => ({
            q: String(t.q || ''),
            a: String(t.a || ''),
            status: t.status === 'done' || t.status === 'error' || t.status === 'stopped' ? t.status : 'running',
            ts: Number(t.ts || Date.now()),
            runId: t.runId ? String(t.runId) : undefined,
          }))
      : []
  } catch {
    turns.value = []
  }
}

function saveTurns() {
  if (!sessionKey.value) return
  try { localStorage.setItem(turnKey(), JSON.stringify(turns.value.slice(-30))) } catch {}
}

function rememberRun(runId: string) {
  if (!sessionKey.value) return
  try { localStorage.setItem(runStoreKey(), runId) } catch {}
}

function forgetRun() {
  if (!sessionKey.value) return
  try { localStorage.removeItem(runStoreKey()) } catch {}
}

async function hydrate() {
  const seq = ++hydrateSeq
  loadError.value = ''
  try {
    const rows = sortSessions(rowsOf(await dshApi.dshSessions('agent')))
    if (seq !== hydrateSeq) return
    const preferred = String(runtime.run?.key || '')
    const row = rows.find((item) => item.key === preferred) || rows[0]
    if (!row) {
      sessionKey.value = ''
      sessionSid.value = ''
      turns.value = []
      return
    }
    sessionKey.value = row.key
    sessionSid.value = String(row.dsh_session_id || '')
    loadTurns()
    await nextTick()
    scrollBottom(true)
    if (runtime.isRunning) maybeAttachRun()
    else void settleLatestRun()
  } catch {
    if (seq === hydrateSeq) loadError.value = '对话暂时读不到，稍后再试。'
  }
}

function defaultSessionKey() {
  const d = new Date()
  const p = (n: number) => String(n).padStart(2, '0')
  return `会话 ${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`
}

async function ensureSession() {
  if (sessionKey.value) return true
  try {
    const rows = sortSessions(rowsOf(await dshApi.dshSessions('agent')))
    const base = defaultSessionKey()
    let key = base
    let suffix = 2
    while (rows.some((row) => row.key === key)) {
      key = `${base} ${suffix}`
      suffix += 1
    }
    await dshApi.dshEnsure('agent', key)
    sessionKey.value = key
    const after = sortSessions(rowsOf(await dshApi.dshSessions('agent')))
    sessionSid.value = String(after.find((row) => row.key === key)?.dsh_session_id || '')
    loadTurns()
    return true
  } catch {
    loadError.value = '新建会话失败，后端未起？'
    return false
  }
}

function displayText(text: string) {
  return String(text || '')
    .replace(/!\[[^\]]*\]\([^)]*\)/g, '[图片]')
    .replace(/^ATTACH:.*$/gm, '')
    .replace(/^#+\s*/gm, '')
    .replace(/[*_`>]/g, '')
    .replace(/\n{3,}/g, '\n\n')
    .trim()
}

function onBodyScroll() {
  const el = bodyEl.value
  if (!el) return
  stickToBottom.value = el.scrollHeight - el.scrollTop - el.clientHeight < 28
}

function scrollBottom(force = false) {
  nextTick(() => {
    const el = bodyEl.value
    if (el && (force || stickToBottom.value)) el.scrollTop = el.scrollHeight
  })
}

function resizeComposer() {
  nextTick(() => {
    const el = composerEl.value
    if (!el) return
    el.style.height = 'auto'
    el.style.height = `${Math.min(96, Math.max(38, el.scrollHeight))}px`
  })
}

function openPanel() {
  if (!ready.value || expanded.value) return
  measurePanel()
  updateAnchors()
  expanded.value = true
  pos.value = clampPos(pos.value.x, pos.value.y)
  stickToBottom.value = true
  void hydrate()
  nextTick(() => {
    scrollBottom(true)
    resizeComposer()
  })
}

function collapse() {
  expanded.value = false
}

function toggle() {
  if (expanded.value) collapse()
  else openPanel()
}

function onOrbClick() {
  if (suppressOrbClick) {
    suppressOrbClick = false
    return
  }
  toggle()
}

function openAgent() {
  try {
    if (sessionKey.value) localStorage.setItem(AGENT_FOCUS_KEY, sessionKey.value)
  } catch {}
  runtime.acknowledge()
  if (!sessionKey.value) runtime.focusRun()
  void router.push('/agent')
}

let suppressOrbClick = false
let drag: {
  kind: 'orb' | 'panel'
  startX: number
  startY: number
  originX: number
  originY: number
  moved: boolean
} | null = null
const dragging = ref(false)

function beginDrag(event: PointerEvent, kind: 'orb' | 'panel') {
  if (event.button !== 0 || !ready.value) return
  if (kind === 'panel' && (event.target as HTMLElement)?.closest('button, textarea, input')) return
  if (kind === 'panel') event.preventDefault()
  drag = {
    kind,
    startX: event.clientX,
    startY: event.clientY,
    originX: pos.value.x,
    originY: pos.value.y,
    moved: false,
  }
  window.addEventListener('pointermove', onDragMove, { passive: false })
  window.addEventListener('pointerup', onDragEnd, { once: true })
  window.addEventListener('pointercancel', onDragEnd, { once: true })
}

function onDragMove(event: PointerEvent) {
  if (!drag) return
  const dx = event.clientX - drag.startX
  const dy = event.clientY - drag.startY
  if (!drag.moved && Math.hypot(dx, dy) > 6) {
    drag.moved = true
    dragging.value = true
  }
  if (!drag.moved) return
  event.preventDefault()
  pos.value = clampPos(drag.originX + dx, drag.originY + dy)
}

function onDragEnd() {
  if (!drag) return
  const moved = drag.moved
  const kind = drag.kind
  drag = null
  dragging.value = false
  window.removeEventListener('pointermove', onDragMove)
  window.removeEventListener('pointerup', onDragEnd)
  window.removeEventListener('pointercancel', onDragEnd)
  if (!moved) {
    if (kind === 'orb') suppressOrbClick = false
    return
  }
  savePos()
  if (kind === 'orb') {
    suppressOrbClick = true
    window.setTimeout(() => { suppressOrbClick = false }, 0)
  }
}

function onResize() {
  measurePanel()
  pos.value = clampPos(pos.value.x, pos.value.y)
}

function onKeydown(event: KeyboardEvent) {
  if (event.key === 'Escape' && expanded.value) collapse()
}

async function followRun(runId: string, turn: FloatTurn) {
  let done: any = null
  let errMsg = ''
  let streamErr = ''
  let aborted = false
  let streamBuf = ''
  let flushTimer = 0
  let lastSave = 0
  const ac = new AbortController()
  activeAbort.value = ac

  const flush = () => {
    flushTimer = 0
    if (!streamBuf) return
    turn.a = `${turn.a || ''}${streamBuf}`
    streamBuf = ''
    const now = Date.now()
    if (now - lastSave > 900) {
      lastSave = now
      saveTurns()
    }
    scrollBottom()
  }

  turn.a = ''
  turn.status = 'running'
  try {
    await dshApi.dshRunFollow(
      runId,
      0,
      (ev, data) => {
        const inner = data?.event
        if (ev === 'dsh') {
          if (inner?.type === 'text_delta' && inner.text) {
            streamBuf += String(inner.text)
            if (!flushTimer) flushTimer = window.setTimeout(flush, 80)
            return
          }
          if (inner?.type === 'text' && inner.text) {
            if (flushTimer) window.clearTimeout(flushTimer)
            streamBuf = ''
            turn.a = String(inner.text)
            scrollBottom()
            return
          }
          return
        }
        if (ev === 'done') done = data
        else if (ev === 'error') {
          errMsg = String(data?.msg || '运行失败')
          turn.status = data?.stopped ? 'stopped' : 'error'
          turn.a = turn.status === 'stopped' ? '[已停止]' : `[失败] ${errMsg.slice(0, 180)}`
        }
      },
      ac.signal,
    )
  } catch (e: any) {
    if (ac.signal.aborted) aborted = true
    else streamErr = String(e?.message || '流中断').slice(0, 200)
  } finally {
    if (flushTimer) window.clearTimeout(flushTimer)
    flush()
    if (activeAbort.value === ac) activeAbort.value = null
  }

  if (aborted) {
    saveTurns()
    return
  }

  if (done) {
    turn.a = String(done.answer || turn.a || '')
    turn.status = 'done'
    if (done.session_id) sessionSid.value = String(done.session_id)
    forgetRun()
  } else if (errMsg) {
    forgetRun()
  } else {
    try {
      const state: any = (await dshApi.dshRunState(runId))?.data
      if (state && state.status !== 'running') {
        turn.a = state.status === 'stopped' ? '[已停止]' : String(state.answer || state.err || turn.a || '')
        turn.status = state.status === 'done' ? 'done' : state.status === 'stopped' ? 'stopped' : 'error'
        forgetRun()
      } else {
        turn.a = turn.a || '[连接中断，任务可能仍在运行]'
        rememberRun(runId)
      }
    } catch {
      rememberRun(runId)
    }
  }
  saveTurns()
  scrollBottom()
}

async function settleLatestRun() {
  if (sending.value || runtime.isRunning) return
  const rid = String(runtime.run?.id || '')
  if (!rid) return
  const last = turns.value[turns.value.length - 1]
  if (!last || last.status !== 'running') return
  try {
    const state: any = (await dshApi.dshRunState(rid))?.data
    if (!state || state.status === 'running') return
    if (state.status === 'done') {
      last.a = String(state.answer || last.a || '')
      last.status = 'done'
      if (state.session_id) sessionSid.value = String(state.session_id)
    } else if (state.status === 'stopped') {
      last.a = '[已停止]'
      last.status = 'stopped'
    } else {
      last.a = `[失败] ${String(state.err || '运行失败').slice(0, 180)}`
      last.status = 'error'
    }
    saveTurns()
    scrollBottom()
  } catch {}
}

function maybeAttachRun() {
  if (!expanded.value || sending.value || !runtime.isRunning) return
  const rid = String(runtime.run?.id || '')
  if (!rid || rid === attachedRunId) return
  const last = turns.value[turns.value.length - 1]
  if (!last || last.status !== 'running') return
  attachedRunId = rid
  activeRunId.value = rid
  rememberRun(rid)
  void followRun(rid, last).finally(() => {
    attachedRunId = ''
    activeRunId.value = ''
    void runtime.refresh()
  })
}

async function send() {
  const text = draft.value.trim()
  if (!text || sending.value || runtime.isRunning) return
  if (!(await ensureSession())) return
  let needStatic = true
  try { needStatic = !localStorage.getItem(staticSentKey(sessionKey.value)) } catch {}
  const message = [text, needStatic ? agentContext() : agentContextDynamic()]
    .filter(Boolean)
    .join('\n\n')
  const turn: FloatTurn = { q: text, a: '', status: 'running', ts: Date.now() }
  turns.value.push(turn)
  saveTurns()
  draft.value = ''
  sending.value = true
  stickToBottom.value = true
  resizeComposer()
  scrollBottom(true)

  let runId = ''
  try {
    const raw: any = await dshApi.dshRunStart({
      scope: 'agent',
      key: sessionKey.value,
      message,
      session_id: sessionSid.value || undefined,
    })
    const started = raw?.data ?? raw
    runId = String(started?.run_id || '')
    if (!runId) throw new Error('起任务失败：后端没有返回 run_id')
    turn.runId = runId
    activeRunId.value = runId
    rememberRun(runId)
    if (needStatic) {
      try { localStorage.setItem(staticSentKey(sessionKey.value), '1') } catch {}
    }
    await followRun(runId, turn)
  } catch (e: any) {
    const message = String(e?.message || '调用失败').slice(0, 200)
    turn.a = `[失败] ${message}`
    turn.status = 'error'
    forgetRun()
    loadError.value = message
    saveTurns()
  } finally {
    sending.value = false
    activeRunId.value = ''
    activeAbort.value = null
    resizeComposer()
    scrollBottom()
    void runtime.refresh()
  }
}

async function stopRun() {
  const rid = activeRunId.value || String(runtime.run?.id || '')
  if (rid) {
    try { await dshApi.dshRunStop(rid) } catch {}
  }
  activeAbort.value?.abort()
  const running = [...turns.value].reverse().find((turn) => turn.status === 'running')
  if (running) {
    running.a = running.a || '[已停止]'
    running.status = 'stopped'
    saveTurns()
  }
  activeRunId.value = ''
  attachedRunId = ''
  forgetRun()
  sending.value = false
  void runtime.refresh()
}

async function loadProfile() {
  try {
    const r: any = await agentApi.getProfile()
    const url = String(r?.data?.profile?.avatar_url || '')
    if (url) {
      avatar.value = url
      avatarError.value = false
    }
  } catch {}
}

watch(() => runtime.visible, (visible) => {
  if (!visible) expanded.value = false
})

watch(() => runtime.run?.id, () => {
  if (expanded.value) maybeAttachRun()
})

onMounted(() => {
  runtime.start()
  initPosition()
  void loadProfile()
  window.addEventListener('resize', onResize)
  window.addEventListener('keydown', onKeydown)
})

onBeforeUnmount(() => {
  runtime.stop()
  activeAbort.value?.abort()
  window.removeEventListener('resize', onResize)
  window.removeEventListener('keydown', onKeydown)
  window.removeEventListener('pointermove', onDragMove)
  window.removeEventListener('pointerup', onDragEnd)
  window.removeEventListener('pointercancel', onDragEnd)
})
</script>

<style scoped>
.agent-orb-shell {
  position: fixed;
  z-index: 1990;
  width: 54px;
  height: 54px;
  pointer-events: none;
}

.agent-float-panel {
  position: absolute;
  z-index: 1;
  display: flex;
  flex-direction: column;
  min-height: 0;
  overflow: hidden;
  border: 1px solid var(--at-line-strong);
  border-radius: 14px;
  background: rgba(255, 253, 250, 0.97);
  box-shadow: 0 22px 54px rgba(27, 22, 32, 0.22), 0 2px 8px rgba(27, 22, 32, 0.08);
  pointer-events: auto;
  transform-origin: bottom right;
}
.agent-float-panel.anchor-x-left { transform-origin: bottom left; }
.agent-float-panel.anchor-y-top { transform-origin: top right; }
.agent-float-panel.anchor-x-left.anchor-y-top { transform-origin: top left; }

.float-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  flex: 0 0 auto;
  padding: 10px 12px;
  border-bottom: 1px solid var(--at-line);
  cursor: grab;
  user-select: none;
  touch-action: none;
}
.float-head:active { cursor: grabbing; }

.float-id {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}
.float-avatar {
  position: relative;
  display: grid;
  width: 30px;
  height: 30px;
  flex: 0 0 30px;
  place-items: center;
  overflow: hidden;
  border: 1px solid var(--at-line);
  border-radius: 50%;
  background: var(--at-paper-3);
  font-family: var(--at-serif);
  font-size: 17px;
}
.float-avatar img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: center 18%;
}
.float-avatar-dot {
  position: absolute;
  right: -1px;
  bottom: -1px;
  width: 8px;
  height: 8px;
  border: 2px solid var(--at-paper-2);
  border-radius: 50%;
  background: var(--at-muted);
}
.float-avatar-dot.is-running { background: var(--at-gold); }
.float-avatar-dot.is-done { background: #4f8f72; }
.float-avatar-dot.is-error,
.float-avatar-dot.is-stopped { background: #b45b5b; }
.float-avatar-dot.is-pending { background: #b45b5b; }

.float-name {
  display: flex;
  flex-direction: column;
  gap: 1px;
  min-width: 0;
  line-height: 1.2;
}
.float-name b {
  color: var(--at-ink);
  font-family: var(--at-serif);
  font-size: 13px;
  font-weight: 500;
  letter-spacing: .02em;
}
.float-name small {
  overflow: hidden;
  color: var(--at-muted);
  font-size: 9px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.float-head-actions {
  display: flex;
  align-items: center;
  gap: 6px;
  flex: 0 0 auto;
}
.float-state {
  padding: 3px 6px;
  border: 1px solid var(--at-line);
  border-radius: 2px;
  color: var(--at-muted);
  font-size: 9px;
  line-height: 1.2;
  white-space: nowrap;
}
.float-state.is-running { border-color: rgba(180, 145, 85, .32); color: #8a6b3f; }
.float-state.is-done { border-color: rgba(79, 143, 114, .3); color: #3f725a; }
.float-state.is-error,
.float-state.is-stopped { border-color: rgba(180, 91, 91, .3); color: #9b4c4c; }
.float-state.is-pending { border-color: rgba(180, 91, 91, .3); color: #9b4c4c; }

.float-collapse {
  display: grid;
  width: 24px;
  height: 24px;
  padding: 0;
  place-items: center;
  border: 1px solid var(--at-line);
  border-radius: 2px;
  background: var(--at-paper-2);
  color: var(--at-muted);
  font-size: 11px;
  cursor: pointer;
}
.float-collapse:hover { border-color: var(--at-gold); color: var(--at-ink); }

.float-body {
  flex: 1 1 auto;
  min-height: 0;
  padding: 12px;
  overflow-y: auto;
  overscroll-behavior: contain;
  scrollbar-width: thin;
}

.float-pending {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 10px;
  padding: 7px 9px;
  border: 1px solid rgba(180, 91, 91, .28);
  background: rgba(180, 91, 91, .06);
  color: #7f3f3f;
  font-size: 10px;
}
.float-pending span { display: inline-flex; align-items: center; gap: 6px; }
.float-pending i {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #b45b5b;
}
.float-pending button {
  padding: 0;
  border: 0;
  background: transparent;
  color: #9b4c4c;
  font-size: 10px;
  text-decoration: underline;
  text-underline-offset: 2px;
  cursor: pointer;
}

.float-empty {
  display: flex;
  flex-direction: column;
  gap: 5px;
  padding: 10px 2px 6px;
}
.float-empty p {
  margin: 0;
  color: var(--at-ink);
  font-family: var(--at-serif);
  font-size: 16px;
}
.float-empty span { color: var(--at-muted); font-size: 11px; line-height: 1.55; }
.float-hints {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
  margin-top: 8px;
}
.float-hints button {
  padding: 4px 7px;
  border: 1px solid var(--at-line);
  border-radius: 2px;
  background: transparent;
  color: var(--at-muted);
  font-size: 10px;
  cursor: pointer;
}
.float-hints button:hover { border-color: var(--at-gold); color: var(--at-ink); }

.float-turn {
  display: flex;
  flex-direction: column;
  gap: 5px;
  margin-bottom: 12px;
}
.float-q {
  align-self: flex-end;
  max-width: 88%;
  margin: 0;
  padding: 6px 9px;
  border: 1px solid var(--at-line);
  border-radius: 8px 8px 2px 8px;
  background: var(--at-paper-3);
  color: var(--at-ink-2);
  font-size: 11px;
  line-height: 1.45;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
.float-a {
  max-width: 94%;
  color: var(--at-ink-2);
  font-size: 11px;
  line-height: 1.62;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
.float-a.is-error,
.float-a.is-stopped { color: #9b4c4c; }
.float-a.is-running { min-height: 18px; color: var(--at-muted); }
.float-muted { color: var(--at-muted); font-size: 10px; }
.float-typing {
  display: inline-flex;
  gap: 3px;
  align-items: center;
  height: 18px;
}
.float-typing i {
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background: var(--at-gold);
  animation: float-typing 1.1s ease-in-out infinite;
}
.float-typing i:nth-child(2) { animation-delay: .15s; }
.float-typing i:nth-child(3) { animation-delay: .3s; }

.float-error {
  margin: 4px 0 0;
  color: #9b4c4c;
  font-size: 10px;
  line-height: 1.5;
}

.float-live {
  display: flex;
  align-items: center;
  gap: 7px;
  flex: 0 0 auto;
  padding: 7px 12px;
  border-top: 1px solid var(--at-line);
  color: var(--at-muted);
  font-size: 10px;
}
.float-live-text { flex: 1 1 auto; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.float-live-pulse {
  width: 6px;
  height: 6px;
  flex: 0 0 6px;
  border-radius: 50%;
  background: var(--at-gold);
  animation: float-live 1.4s ease-in-out infinite;
}
.float-stop {
  padding: 0;
  border: 0;
  background: transparent;
  color: #9b4c4c;
  font-size: 10px;
  text-decoration: underline;
  text-underline-offset: 2px;
  cursor: pointer;
}

.float-composer {
  display: flex;
  align-items: flex-end;
  gap: 7px;
  flex: 0 0 auto;
  padding: 9px 66px 9px 10px;
  border-top: 1px solid var(--at-line);
}
.float-composer textarea {
  flex: 1 1 auto;
  width: 100%;
  min-height: 38px;
  max-height: 96px;
  padding: 8px 9px;
  border: 1px solid var(--at-line);
  border-radius: 8px;
  background: var(--at-paper-2);
  color: var(--at-ink);
  font: 12px/1.45 var(--at-sans);
  resize: none;
  outline: none;
}
.float-composer textarea:focus { border-color: var(--at-gold); }
.float-composer textarea::placeholder { color: var(--at-muted); }
.float-send {
  display: grid;
  width: 32px;
  height: 32px;
  flex: 0 0 32px;
  place-items: center;
  border: 1px solid var(--at-line-strong);
  border-radius: 50%;
  background: var(--at-ink);
  color: var(--at-paper-2);
  font-size: 16px;
  line-height: 1;
  cursor: pointer;
}
.float-send:disabled { opacity: .35; cursor: not-allowed; }

.float-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex: 0 0 auto;
  padding: 0 66px 9px 12px;
}
.agent-float-panel.anchor-x-left .float-composer { padding-right: 10px; padding-left: 66px; }
.agent-float-panel.anchor-x-left .float-foot { padding-right: 12px; padding-left: 66px; }
.float-open {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 0;
  border: 0;
  background: transparent;
  color: var(--at-ink);
  font-size: 10px;
  text-decoration: underline;
  text-underline-offset: 3px;
  cursor: pointer;
}
.float-open:hover { color: var(--at-gold); }
.float-key {
  overflow: hidden;
  max-width: 54%;
  color: var(--at-muted);
  font-family: var(--at-mono);
  font-size: 8px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.agent-orb {
  position: absolute;
  right: 0;
  bottom: 0;
  z-index: 3;
  display: grid;
  width: 54px;
  height: 54px;
  padding: 0;
  place-items: center;
  border: 1px solid var(--at-line-strong);
  border-radius: 50%;
  background: var(--at-paper-2);
  box-shadow: 0 10px 30px rgba(27, 22, 32, 0.2);
  color: var(--at-ink);
  cursor: grab;
  pointer-events: auto;
  transition: border-color 0.18s, box-shadow 0.18s;
  touch-action: none;
}
.agent-orb:hover {
  border-color: var(--at-gold);
  box-shadow: 0 12px 34px rgba(27, 22, 32, 0.26);
}
.agent-orb:active { cursor: grabbing; }
.agent-orb:focus-visible {
  outline: 2px solid var(--at-gold);
  outline-offset: 3px;
}
.agent-orb img,
.orb-fallback {
  display: grid;
  width: 100%;
  height: 100%;
  border-radius: 50%;
  object-fit: cover;
  object-position: center 18%;
  place-items: center;
  overflow: hidden;
}
.orb-fallback {
  background: var(--at-paper-3);
  font-family: var(--at-serif);
  font-size: 24px;
}

.orb-dot {
  position: absolute;
  right: 3px;
  bottom: 4px;
  width: 8px;
  height: 8px;
  border: 2px solid var(--at-paper-2);
  border-radius: 50%;
  background: var(--at-muted);
}
.agent-orb.is-running .orb-dot { background: var(--at-gold); }
.agent-orb.is-done .orb-dot { background: #4f8f72; }
.agent-orb.is-error .orb-dot,
.agent-orb.is-stopped .orb-dot { background: #b45b5b; }
.agent-orb.is-pending .orb-dot { background: #b45b5b; }

.orb-pulse {
  position: absolute;
  inset: -4px;
  border: 1px solid var(--at-gold);
  border-radius: 50%;
  opacity: 0.65;
  animation: orb-pulse 1.6s ease-out infinite;
  pointer-events: none;
}
@keyframes orb-pulse {
  0% { transform: scale(0.92); opacity: 0.7; }
  70% { transform: scale(1.18); opacity: 0; }
  100% { transform: scale(1.18); opacity: 0; }
}

.orb-badge {
  position: absolute;
  top: -3px;
  right: -3px;
  min-width: 18px;
  height: 18px;
  padding: 0 5px;
  border: 2px solid var(--at-paper-2);
  border-radius: 9px;
  background: #b45b5b;
  color: #fff;
  font-family: var(--at-mono);
  font-size: 9px;
  line-height: 14px;
  text-align: center;
}

.orb-drag-hint {
  position: absolute;
  top: 2px;
  left: 5px;
  color: var(--at-muted);
  font-size: 9px;
  line-height: 1;
  opacity: 0;
  pointer-events: none;
  transition: opacity .15s;
}
.agent-orb:hover .orb-drag-hint { opacity: .55; }

@keyframes float-typing {
  0%, 60%, 100% { transform: translateY(0); opacity: .35; }
  30% { transform: translateY(-3px); opacity: .9; }
}
@keyframes float-live {
  0%, 100% { opacity: .35; }
  50% { opacity: 1; }
}

.agent-float-enter-active,
.agent-float-leave-active {
  transition: opacity .18s ease, transform .18s ease;
}
.agent-float-enter-from,
.agent-float-leave-to {
  opacity: 0;
  transform: translateY(6px) scale(.97);
}

@media (max-width: 760px) {
  .float-name small { display: none; }
  .float-state { display: none; }
}

@media (prefers-reduced-motion: reduce) {
  .orb-pulse,
  .float-typing i,
  .float-live-pulse { animation: none; }
  .agent-orb { transition: none; }
  .agent-float-enter-active,
  .agent-float-leave-active { transition: none; }
}
</style>
