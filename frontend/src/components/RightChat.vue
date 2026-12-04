<template>
  <div class="right">
    <div class="head">
      <span class="agent-title"><span class="agent-dot"></span>Agent</span>
      <span style="flex:1" />
      <span v-if="compacting" class="sub-pill">压缩中…</span>
      <el-button size="small" text circle title="会话历史" @click="histOpen = true"><el-icon><Clock /></el-icon></el-button>
      <el-button size="small" text :disabled="compacting" @click="clearCurrent(false)">清空</el-button>
      <el-button size="small" text :disabled="!turns.length || loading || compacting" @click="compactCurrent(false)">压缩</el-button>
      <el-button size="small" circle class="agent-btn" @click="store.toggleRight()">›</el-button>
    </div>
    <div class="agent-sub">
      <span class="sub-pill">上下文 {{ pageKindLabel }} {{ pageKeyDisplay || '未选' }}</span>
      <span class="sub-pill">会话 {{ curSessionLabel }}</span>
      <span class="sub-pill">skill {{ enabledSkillCount ? `${enabledSkillCount}已载` : '载入中…' }}</span>
    </div>
    <div v-if="loadingList" style="margin-top:8px"><div class="skeleton" style="height:32px" /></div>

    <!-- 消息区：居中滚动（常驻占位把输入框压到底；无会话时内部留空） -->
    <div ref="turnBox" class="turns">
      <div v-if="!turns.length && !loading" class="chat-idle">
        <span class="idle-mark"></span>
        <span class="idle-label">无对话</span>
        <span class="idle-code">AGENT / STANDBY</span>
      </div>
      <template v-else>
        <div v-for="(t, i) in turns" :key="i" class="turn">
          <div class="bubble-row from-user">
            <div class="bubble user-b">
              <MarkdownView class="q-md" :content="t.q" />
              <div v-if="t.files && t.files.length" class="files files-end">
                <el-image
                  v-for="(f, j) in t.files.filter((x: Att) => x.kind === 'image')"
                  :key="'i' + j"
                  :src="f.url"
                  :preview-src-list="t.files.filter((x: Att) => x.kind === 'image').map((x: Att) => x.url)"
                  class="thumb"
                  fit="cover"
                  hide-on-click-modal
                />
                <a
                  v-for="(f, j) in t.files.filter((x: Att) => x.kind !== 'image')"
                  :key="'f' + j"
                  :href="f.url"
                  target="_blank"
                  rel="noopener"
                  class="file-chip"
                ><el-icon style="vertical-align:-2px;margin-right:2px"><Paperclip /></el-icon>{{ f.name }}</a>
              </div>
            </div>
          </div>
          <div class="bubble-row from-agent">
            <div class="bubble agent-b">
              <div v-if="!t.a" class="a thinking">思考中…</div>
              <MarkdownView v-else class="a-md" :content="displayAnswer(t)" />
          <PlanChangeCard
            v-if="changeCard[i]"
            :plan-id="changeCard[i].planId"
            :rows="changeCard[i].rows"
            show-approve
            @approve="onApprovePlan(i)"
            @reject="onRejectPlan(i)"
          />
          <div v-if="canApply(t)" class="turn-apply">
            <template v-if="!probe[i]">
              <span class="apply-hint">{{ applyHint(t) }}</span>
              <el-button size="small" type="primary" @click="probeCentral(t, i)" :loading="probingIdx === i"><el-icon style="margin-right:4px"><Check /></el-icon>接受并填充中央</el-button>
            </template>
            <template v-else>
              <span class="apply-hint">{{ probeText(probe[i]) }}</span>
              <el-button size="small" type="primary" @click="applyTurnToCentral(t, i)" :loading="applyingIdx === i">确认填充</el-button>
              <el-button size="small" @click="cancelProbe(i)">取消</el-button>
            </template>
          </div>
          <div v-if="applyMsg[i]" class="apply-msg">{{ applyMsg[i] }}</div>
              <div v-if="t.a" class="msg-actions">
                <el-button text size="small" @click="quoteText(displayAnswer(t))">引用</el-button>
                <el-button text size="small" @click="copyText(displayAnswer(t))">复制</el-button>
                <el-button text size="small" @click="delTurn(i)">删除</el-button>
              </div>
            </div>
          </div>
        </div>
      </template>
      <div v-if="loading" class="run-card suli-card">
        <div class="run-head">
          <span class="run-pulse" />
          <b>运行中</b>
          <span class="suli-muted tnum" style="font-size:12px">{{ progress || '已发车…' }}</span>
        </div>
        <div class="run-acts">
          <div v-for="(a, i) in acts" :key="i" class="run-act">
            <span class="run-dot" :class="a.kind" />
            <span class="run-label">{{ a.label }}</span>
            <span class="run-time tnum">{{ secAgo(a.t) }}</span>
          </div>
        </div>
      </div>
    </div>

    <!-- 输入区：沉底 -->
    <div class="composer">
      <div v-if="pending.length" class="pending">
        <div v-for="(f, i) in pending" :key="i" class="pend-chip">
          <img v-if="f.kind === 'image'" :src="f.url" class="pend-thumb" />
          <span v-else-if="f.kind === 'video'" class="pend-file" title="参考视频"><el-icon><VideoCamera /></el-icon></span>
          <span v-else class="pend-file"><el-icon><Paperclip /></el-icon></span>
          <span class="pend-name">{{ f.name }}{{ f.dur ? ` · ${Math.round(f.dur)}s` : '' }}</span>
          <el-button v-if="f.kind === 'video'" size="small" type="primary" @click="extractFrames(f)" :loading="framing === f.path">抽帧</el-button>
          <el-button size="small" text circle @click="pending.splice(i, 1)"><el-icon><Close /></el-icon></el-button>
        </div>
      </div>
      <div class="input-row">
        <div v-if="slashOpen" class="slash-menu">
          <button
            v-for="(c, i) in slashFiltered"
            :key="c.cmd"
            type="button"
            :class="['slash-item', { active: i === slashIndex }]"
            @mousedown.prevent="pickSlash(i)"
          >
            <span class="slash-cmd">{{ c.cmd }}</span>
            <span class="slash-hint">{{ c.hint }}</span>
          </button>
        </div>
        <IntentEditor v-model="msg" :refs="mentionRefs" class="chat-intent" @keydown.capture="onComposerKey" />
      </div>
      <div class="toolbar">
        <div class="tools">
          <el-button circle size="small" @click="imgInput?.click()" :loading="uploading" title="上传图片"><el-icon><Picture /></el-icon></el-button>
          <el-button circle size="small" @click="vidInput?.click()" :loading="uploading" title="上传参考视频（≤300MB，可抽帧）"><el-icon><VideoCamera /></el-icon></el-button>
          <el-button circle size="small" @click="fileInput?.click()" :loading="uploading" title="上传文件"><el-icon><Paperclip /></el-icon></el-button>
          <AgentEffortChip />
        </div>
        <span class="tip suli-muted">Enter 发送 · Shift+Enter 换行</span>
        <el-button v-if="loading" type="danger" round size="small" @click="stop"><el-icon style="margin-right:4px"><CircleClose /></el-icon>停止</el-button>
        <el-button v-else type="primary" round size="small" @click="send" :disabled="(!msg.trim() && !pending.length) || compacting">发送</el-button>
      </div>
      <input ref="imgInput" type="file" accept="image/*" multiple hidden @change="onPick($event, 'image')" />
      <input ref="vidInput" type="file" accept="video/*" multiple hidden @change="onPick($event, 'video')" />
      <input ref="fileInput" type="file" multiple hidden @change="onPick($event, 'file')" />
    </div>

    <!-- 会话历史抽屉（照参考：标题左 + 导出/清空/关闭右，空态居中一行字） -->
    <div v-if="histOpen" class="hist-mask" @click="histOpen = false" />
    <div class="hist-drawer" :class="{ open: histOpen }">
      <div class="hist-head">
        <b>会话历史</b>
        <span style="flex:1" />
        <el-button size="small" text circle title="导出全部会话" @click="exportAll"><el-icon><Download /></el-icon></el-button>
        <el-button size="small" text circle title="清空全部会话" @click="clearAll"><el-icon><Delete /></el-icon></el-button>
        <el-button size="small" text circle title="关闭" @click="histOpen = false"><el-icon><Close /></el-icon></el-button>
      </div>
      <div class="hist-tools">
        <el-input v-model="histKw" size="small" placeholder="搜索会话" clearable style="flex:1;min-width:0">
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
        <el-button size="small" type="primary" @click="newChatSession(); histOpen = false"><el-icon style="margin-right:2px"><Plus /></el-icon>新建会话</el-button>
      </div>
      <div class="suli-muted" style="font-size:11px;padding:0 12px 6px">{{ histHint }}</div>
      <div class="hist-list">
        <div v-if="!filteredSessions.length" class="hist-empty">
          暂无会话，点「新建会话」开一条
        </div>
        <div
          v-for="s in filteredSessions" :key="s.scope + ':' + s.key"
          class="suli-card hist-item" :class="{ active: curKey === s.key && curScope === s.scope }"
          @click="pickAndClose(s)"
        >
          <div class="hist-top">
              <span class="dot" :class="s.dsh_session_id ? 'on' : 'off'" />
              <b class="hist-key">{{ sessionLabel(s) }}</b>
              <span style="flex:1" />
              <el-button size="small" text circle title="重命名该会话" @click.stop="renameSession(s)"><el-icon><EditPen /></el-icon></el-button>
              <el-button size="small" text circle title="导出该会话" @click.stop="exportOne(s)"><el-icon><Download /></el-icon></el-button>
              <el-button size="small" text circle title="删除该会话" @click.stop="delSession(s)"><el-icon><Close /></el-icon></el-button>
            </div>
            <div class="hist-meta tnum">会话 · {{ rel(s.last_active) }} · {{ fmtTime(s.last_active) }}</div>
            <div v-if="sessionTitle(s)" class="hist-title">{{ sessionTitle(s) }}</div>
        </div>
      </div>
    </div>
  </div>
</template>
<script setup lang="ts">
import { ref, computed, onMounted, watch, nextTick } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { api } from '../api/client'
import { Close, Check, Paperclip, Picture, CircleClose, Clock, Plus, Download, Delete, Search, VideoCamera, EditPen } from '@element-plus/icons-vue'
import MarkdownView from './MarkdownView.vue'
import PlanChangeCard from './PlanChangeCard.vue'
import AgentEffortChip from './AgentEffortChip.vue'
import IntentEditor from './studio/IntentEditor.vue'
import { diffPlanRows } from '../utils/planDiff'
import { useAppStore } from '../stores/app'
import { useUiStore } from '../stores/ui'
import { useStudioStore } from '../stores/studio'

interface Att { name: string; url: string; path: string; kind: 'image' | 'file' | 'video'; dur?: number; size?: number }
interface Turn { q: string; a: string; files?: Att[]; applied?: boolean }

const store = useAppStore()
const studio = useStudioStore()
const ui = useUiStore()
const route = useRoute()
// 会话：统一 chat 域，一个普通会话列表；页面只作为每轮上下文，不再决定会话 key。
const curScope = ref('chat')
const sessions = ref<any[]>([])
const titles = ref<Record<string, string>>({})
const curKey = ref('')
const curSid = ref('')
const msg = ref('')
const slashCommands = [
  { cmd: '/clear', hint: '清空当前会话' },
  { cmd: '/compact', hint: '压缩历史为摘要' },
]
const slashFiltered = computed(() => {
  const v = msg.value.trim().toLowerCase()
  if (!v.startsWith('/')) return [] as any[]
  const q = v.slice(1)
  return slashCommands.filter(c => c.cmd.slice(1).startsWith(q))
})
const slashOpen = computed(() => slashFiltered.value.length > 0 && !loading.value)
const slashIndex = ref(0)
watch(slashFiltered, () => { slashIndex.value = 0 })
function pickSlash(i: number) {
  const c = slashFiltered.value[i] as any
  if (!c) return
  msg.value = c.cmd
  void send()
}
function onComposerKey(e: KeyboardEvent) {
  if ((e as any).defaultPrevented) return
  try {
    const mentionVisible = !!document.querySelector('.right .mention-popup')
    if (mentionVisible && (e.key === 'Enter' || e.key === 'ArrowDown' || e.key === 'ArrowUp' || e.key === 'Tab')) return
  } catch {}
  if (slashOpen.value) {
    if (e.key === 'ArrowDown') { e.preventDefault(); slashIndex.value = Math.min(slashFiltered.value.length - 1, slashIndex.value + 1); return }
    if (e.key === 'ArrowUp') { e.preventDefault(); slashIndex.value = Math.max(0, slashIndex.value - 1); return }
    if (e.key === 'Enter' || e.key === 'Tab') {
      if (e.shiftKey && e.key === 'Enter') return
      e.preventDefault()
      pickSlash(slashIndex.value)
      return
    }
    if (e.key === 'Escape') { e.preventDefault(); msg.value = ''; return }
  }
  if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); void send() }
}
// 页面上下文：只告诉 agent「这一页正在改什么」，不再作为会话隔离键。
//   有对象 → 带方案原文 / 集号 / 参考素材；没对象 → 不硬塞上下文。
type AgentCtx = 'plan' | 'episode' | 'none'
interface AgentAnchor { scope: string; kind: string; ctx: AgentCtx }
const ANCHORS: Record<string, AgentAnchor> = {
  '/studio':        { scope: 'art',     kind: '项目', ctx: 'plan' },
  '/script':        { scope: 'episode', kind: '本集', ctx: 'episode' },
  '/script/story':  { scope: 'episode', kind: '本集', ctx: 'episode' },
  '/script/board':  { scope: 'episode', kind: '本集', ctx: 'episode' },
  '/script/director': { scope: 'episode', kind: '本集', ctx: 'episode' },
  '/director':      { scope: 'episode', kind: '本集', ctx: 'episode' },
  '/board':         { scope: 'episode', kind: '本集', ctx: 'episode' },
  '/story':         { scope: 'episode', kind: '本集', ctx: 'episode' },
  '/character':     { scope: 'page',    kind: '本页', ctx: 'none' },
  '/video':         { scope: 'video',   kind: '本片', ctx: 'none' },
  '/art':           { scope: 'page',    kind: '本页', ctx: 'none' },
  '/settings':      { scope: 'page',    kind: '本页', ctx: 'none' },
  '/':              { scope: 'page',    kind: '本页', ctx: 'none' },
}
const anchor = computed<AgentAnchor>(() => ANCHORS[route.path] || ANCHORS['/'])
const pageScope = computed(() => anchor.value.scope)
const pageKey = computed(() => {
  const a = anchor.value
  if (a.scope === 'art') return studio.planId || store.projectId || ''
  if (a.scope === 'episode') return store.episodeId || ''
  if (a.scope === 'video') return ui.videoAnchor || ''
  return String(route.meta?.title || route.path || 'page')
})
const pageKeyDisplay = computed(() => {
  if (anchor.value.scope === 'art' && pageKey.value) {
    const row = ((store.projects || []).find((p: any) => p.id === pageKey.value) as any)
    if (row?.name) return row.name
  }
  return pageKey.value || ''
})
const pageKindLabel = computed(() => anchor.value.kind)
// 给 agent 看什么：方案原文 / 集号 / 参考片 / 什么都不给（工具页与设置页不塞剧集上下文）
const pageContext = computed(() => {
  const a = anchor.value
  if (a.ctx === 'plan') return studio.contextBlock()
  if (a.ctx === 'episode') {
    const k = pageKey.value
    return /^EP-/.test(k) ? `集号：${k}` : ''
  }
  if (a.scope === 'video') {
    const k = pageKey.value
    return k ? `参考片：${k}` : ''
  }
  return ''
})
// Agent 运行模型：白名单与后端对齐；每次发送按当前选择生效

function findSession(scope: string, key: string) {
  return sessions.value.find(s => s.scope === scope && s.key === key)
}
function sortSessions(rows: any[]) {
  return [...rows].sort((a, b) => (b.last_active || b.created_at || 0) - (a.last_active || a.created_at || 0))
}
function sessionLabel(s: any): string {
  const key = String(s?.key || '')
  if (!key) return '未命名会话'
  if (key === 'default') return '默认会话'
  return key
}
function sessionTitle(s: any): string {
  const title = String(titles.value[`${s?.scope || 'chat'}:${s?.key || ''}`] || '').trim()
  return title && title !== sessionLabel(s) ? title : ''
}
const curSessionLabel = computed(() => {
  const s = findSession('chat', curKey.value)
  return s ? sessionLabel(s) : (curKey.value ? curKey.value : '未选')
})
// 会话历史抽屉（右侧滑入，标题左 + 导出/清空/关闭右）
const histOpen = ref(false)
const histKw = ref('')
const histHint = '全局会话列表：可新建、切换、改名、删除；页面只作为下一轮上下文'
const filteredSessions = computed(() => {
  const kw = histKw.value.trim().toLowerCase()
  const rows = sortSessions(sessions.value)
  if (!kw) return rows
  return rows.filter(s => {
    const title = titles.value[`${s.scope || 'chat'}:${s.key || ''}`] || ''
    return `${s.key || ''} ${sessionLabel(s)} ${title}`.toLowerCase().includes(kw)
  })
})
function fmtTime(ts: number) {
  if (!ts) return '--'
  const d = new Date(ts)
  const p = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`
}
function downloadJson(name: string, obj: any) {
  const blob = new Blob([JSON.stringify(obj, null, 2)], { type: 'application/json' })
  const a = document.createElement('a')
  a.href = URL.createObjectURL(blob)
  a.download = name
  a.click()
  setTimeout(() => URL.revokeObjectURL(a.href), 5000)
}
function exportAll() {
  if (!sessions.value.length) return ElMessage.warning('暂无历史会话')
  downloadJson(`dsh-sessions-${Date.now()}.json`, sessions.value)
  ElMessage.success(`已导出 ${sessions.value.length} 个会话`)
}
function exportOne(s: any) {
  let turns: any[] = []
  try { turns = JSON.parse(localStorage.getItem(`dsh-turns:${s.scope}:${s.key}`) || '[]') } catch { turns = [] }
  downloadJson(`dsh-${s.key}.json`, { ...s, turns })
  ElMessage.success(`已导出 ${s.key}`)
}
async function clearAll() {
  if (!sessions.value.length) return ElMessage.warning('暂无历史会话')
  try {
    await ElMessageBox.confirm(`清空全部 ${sessions.value.length} 个会话？本地聊天记录一起删。`, '清空会话历史', { type: 'warning', confirmButtonText: '清空', cancelButtonText: '取消' })
  } catch { return }
  if (loading.value) await stop()
  for (const s of [...sessions.value]) {
    try { await api.dshDeleteSession(s.scope, s.key) } catch {}
    for (const prefix of ['dsh-turns', 'dsh-run', 'dsh-compact']) {
      try { localStorage.removeItem(`${prefix}:${s.scope || 'chat'}:${s.key}`) } catch {}
    }
  }
  sessions.value = []
  curKey.value = ''
  curSid.value = ''
  curScope.value = 'chat'
  turns.value = []
  pendingCompact.value = ''
  ElMessage.success('已清空')
}
const turns = ref<Turn[]>([])
const loading = ref(false)
const loadingList = ref(false)
const progress = ref('')
const pending = ref<Att[]>([])
const mentionRefs = computed(() => {
  const a = (studio.refImages || []).map(r => ({ name: r.name || '', path: r.path || '', url: r.url || '' }))
  const b = pending.value.filter(f => f.kind === 'image').map(f => ({ name: f.name || '', path: f.path || '', url: f.url || '' }))
  const seen = new Set<string>()
  const out: any[] = []
  for (const r of [...a, ...b]) {
    if (!r.name || !r.path) continue
    const k = r.name
    if (seen.has(k)) continue
    seen.add(k)
    out.push(r)
  }
  return out
})
const uploading = ref(false)
const aborter = ref<AbortController | null>(null)
const acts = ref<{ label: string; kind: string; t: number }[]>([])   // 实时动作流（进度卡）
const nowTs = ref(Date.now())
const turnBox = ref<HTMLElement | null>(null)
const imgInput = ref<HTMLInputElement | null>(null)
const vidInput = ref<HTMLInputElement | null>(null)
const fileInput = ref<HTMLInputElement | null>(null)
const applyingIdx = ref(-1)
const probingIdx = ref(-1)
const probe = ref<Record<number, any>>({})
const applyMsg = ref<Record<number, string>>({})
// 方案变更卡：回合结束后 agent 改了方案就挂在那一轮下面
const changeCard = ref<Record<number, { planId: string; rows: any[] }>>({})

// ── 方案变更对比（单图创作页）──────────────────────────────────────────────
// 发消息前抓一份服务端方案快照，回合结束再拉一次比对：变了就出变更卡，
// 并通知方案页重拉表单（agent 挂的参考图、改的约束当场可见）。
let planBefore: any = null
let planIdsBefore: string[] = []

async function snapPlan() {
  planBefore = null
  planIdsBefore = []
  if (pageScope.value !== 'art') return
  try {
    const r: any = await api.listPlans()
    planIdsBefore = (r?.data || []).map((x: any) => String(x?.id || ''))
  } catch { planIdsBefore = [] }
  const id = studio.planId
  if (!id) return
  try {
    const r: any = await api.getPlan(id)
    planBefore = r?.data || null
  } catch { planBefore = null }
}

/** 回合结束后核方案：变了 → 右栏出变更卡 + 通知方案页。 */
async function checkPlanChange(idx: number) {
  if (pageScope.value !== 'art') return
  const id = planBefore?.id || studio.planId
  // 原来没有方案（agent 自己新建了一个）：按方案列表找新出现的
  if (!id) {
    try {
      const r: any = await api.listPlans()
      const rows: any[] = r?.data || []
      const fresh = rows.find(x => x?.id && !planIdsBefore.includes(String(x.id)))
      if (!fresh) return
      const d: any = (await api.getPlan(fresh.id))?.data
      const rr = diffPlanRows({}, d)
      if (!rr.length) return
      changeCard.value = { ...changeCard.value, [idx]: { planId: fresh.id, rows: rr } }
      studio.setRemoteChange({ planId: fresh.id, rows: rr, created: true })
    } catch { /* 后端未起就静默 */ }
    return
  }
  let after: any = null
  try { after = (await api.getPlan(id))?.data || null } catch { return }
  if (!after) return
  // 基准：回合前快照（只算这一轮 agent 改了什么）；没有快照（重连/刷新）才用后端留的改前快照
  const rows = planBefore
    ? diffPlanRows(planBefore, after)
    : (after.prev ? diffPlanRows(after.prev, after) : [])
  if (!rows.length) return
  changeCard.value = { ...changeCard.value, [idx]: { planId: id, rows } }
  studio.setRemoteChange({ planId: id, rows })
}
async function onApprovePlan(idx: number) {
  const card = changeCard.value[idx] as any
  const next = { ...changeCard.value }
  delete next[idx]
  changeCard.value = next
  studio.setRemoteChange(null)
  try {
    const r: any = await api.getPlan(card?.planId || '')
    const cur = r?.data || r
    if (cur?.id) await api.savePlan({ id: cur.id, title: cur.title, intent_text: cur.intent_text, engines: cur.engines, ref_images: cur.ref_images, note: cur.note, tier: cur.tier, page_mode: cur.page_mode, source: 'ui' })
  } catch {}
  ElMessage.success('已批准')
}
async function onRejectPlan(idx: number) {
  const card = changeCard.value[idx] as any
  try {
    await ElMessageBox.confirm('打回这轮改盘？', '打回', { type: 'warning', confirmButtonText: '打回', cancelButtonText: '取消' })
  } catch { return }
  try {
    const r: any = await api.getPlan(card?.planId || '')
    const cur = r?.data || r
    const prev = cur?.prev
    if (prev) {
      await api.savePlan({ id: cur.id, title: prev.title, intent_text: prev.intent_text, engines: prev.engines, ref_images: prev.ref_images, note: prev.note, tier: prev.tier, page_mode: prev.page_mode, source: 'ui' })
      ElMessage.success('已打回')
    } else {
      ElMessage.warning('无可回退的改前快照')
    }
  } catch (e: any) {
    ElMessage.error((e?.response?.data?.msg || e?.message || '打回失败').slice(0, 200))
  }
  const next = { ...changeCard.value }
  delete next[idx]
  changeCard.value = next
  studio.setRemoteChange(null)
}

function rel(ts: number) {
  if (!ts) return '未开始'
  const s = Math.floor((Date.now() - ts) / 1000)
  if (s < 60) return '刚刚'
  if (s < 3600) return Math.floor(s / 60) + '分钟前'
  if (s < 86400) return Math.floor(s / 3600) + '小时前'
  return Math.floor(s / 86400) + '天前'
}
function secAgo(ts: number) {
  const s = Math.max(0, Math.floor((nowTs.value - ts) / 1000))
  return s < 60 ? `${s}s 前` : `${Math.floor(s / 60)}m${s % 60}s 前`
}
function actKind(label: string) {
  if (label.startsWith('调用')) return 'tool'
  if (label.startsWith('返回')) return 'result'
  if (label.startsWith('出稿')) return 'write'
  if (label.startsWith('思考')) return 'think'
  return 'step'
}
function pushAct(label: string) {
  if (!label) return
  const kind = actKind(label)
  const list = acts.value.slice()
  const last = list[list.length - 1]
  // 流式动作（思考 / 正文片段）原地刷新同一行，别把日志刷成一片“思考”
  if (last && last.kind === kind && (kind === 'think' || kind === 'write')) {
    list[list.length - 1] = { label, kind, t: Date.now() }
  } else if (last && last.label === label) {
    list[list.length - 1] = { label, kind, t: Date.now() }
  } else {
    list.push({ label, kind, t: Date.now() })
  }
  acts.value = list.slice(-8)
}
function histKey() { return `dsh-turns:${curScope.value}:${curKey.value || 'new'}` }
function loadLocal() { try { turns.value = JSON.parse(localStorage.getItem(histKey()) || '[]') } catch { turns.value = [] }; loadPendingCompact() }
function saveLocal() { try { localStorage.setItem(histKey(), JSON.stringify(turns.value.slice(-30))) } catch {} }
function fillAAt(i: number, a: string) { if (turns.value[i]) { turns.value[i].a = a; saveLocal() } }
// 长任务持久化：run 由后端持有，这里只记"本会话正在跟随哪个 run"，刷新后据此重连
function runStoreKey() { return `dsh-run:${curScope.value}:${curKey.value || 'new'}` }
function rememberRun(rid: string) { try { localStorage.setItem(runStoreKey(), rid) } catch {} }
function forgetRun() { try { localStorage.removeItem(runStoreKey()) } catch {} }
function savedRun() { try { return localStorage.getItem(runStoreKey()) || '' } catch { return '' } }
function scrollBottom() {
  nextTick(() => {
    const el = turnBox.value
    if (el) el.scrollTop = el.scrollHeight
  })
}

// 接受并填充中央：唯一开关是 LLM 自己打的落盘标记 `APPLY: EP-xxx`（见 AGENTS.md 落盘标记节）。
// 前端不再猜关键词（已删硬编码词表），没标记一律不给入口；点了还会验盘，空盘拦下。
const APPLY_RE = /(?:^|\n)\s*(?:APPLY|FILL|填充)\s*[:：]\s*(EP-[A-Za-z0-9\u4e00-\u9fa5_-]+)/i
function extractApplyMark(t: Turn): string {
  const m = (t.a || '').match(APPLY_RE)
  return m ? m[1] : ''
}
function displayAnswer(t: Turn): string {
  // 展示时藏掉标记行（单独一行 APPLY: EP-xxx），复制/引用也用藏后的
  return (t.a || '').replace(/^\s*(?:APPLY|FILL|填充)\s*[:：]\s*EP-[^\s]+\s*$/gim, '').replace(/\n{3,}/g, '\n\n').trim()
}
function extractShots(t: Turn): string[] {
  const m = (t.a || '').match(/SHOT-[A-Za-z0-9_-]+/g)
  return m ? [...new Set(m)] : []
}
function detectTargetEpisode(t: Turn): string {
  const mark = extractApplyMark(t)
  if (mark) return mark
  if (/^EP-/.test(curKey.value)) return curKey.value
  return store.episodeId
}
function canApply(t: Turn) {
  if (!t.a) return false
  if (t.applied) return false
  if (/^(\[失败\]|\[已停止\])/.test(t.a.trim())) return false
  return !!extractApplyMark(t)
}
function applyHint(t: Turn) {
  const target = detectTargetEpisode(t)
  const shots = extractShots(t)
  const switchNote = target !== store.episodeId ? `（中央将从 ${store.episodeId} 切换）` : ''
  const shotNote = shots.length ? ` · 文中${shots.length}镜 ${shots.slice(0, 2).join('、')}${shots.length > 2 ? '…' : ''}` : ''
  return `将填充 ${target}${shotNote}${switchNote}`
}
function probeText(p: any) {
  const same = p.target === store.episodeId
  return `磁盘 ${p.target}：${p.rows.length}镜${p.oChars ? `＋大纲${p.oChars}字` : ''}${p.sChars ? `＋底稿${p.sChars}字` : ''}${p.imgNote}${same ? ' → 刷新中央' : ` → 中央将从 ${store.episodeId} 切换`}`
}
function cancelProbe(i: number) { probe.value[i] = null }
// 第一步：验盘——把目标集的落盘现状摆出来批（diff 预览），空盘直接拦下
async function probeCentral(t: Turn, i: number) {
  const target = detectTargetEpisode(t)
  if (!target) return ElMessage.warning('找不到目标集号')
  probingIdx.value = i
  try {
    const [sR, oR, scR] = await Promise.all([
      api.listShots(target),
      api.getOutline(target).catch(() => null),
      api.getScreenplay(target).catch(() => null),
    ])
    const rows = ((sR as any)?.data ?? sR ?? []) as any[]
    const oChars = ((((oR as any)?.data?.outline_md) || '') as string).length
    const sChars = ((((scR as any)?.data?.screenplay_md) || '') as string).length
    if (!rows.length && !oChars && !sChars) {
      ElMessage.warning(`目标 ${target} 暂无落盘内容（无镜、无大纲、无底稿）`)
      return
    }
    const oImg = ((((oR as any)?.data?.outline_image) || '') as string)
    const firstImg = (rows[0] as any)?.images?.[0]?.name || ''
    probe.value[i] = { target, rows, oChars, sChars, imgNote: (oImg || firstImg) ? ` · 首帧 ${oImg || firstImg}` : '' }
    scrollBottom()
  } catch {
    ElMessage.error('读取落盘失败，后端未起？')
  } finally {
    probingIdx.value = -1
  }
}
async function applyTurnToCentral(t: Turn, i: number) {
  const target = detectTargetEpisode(t)
  if (!target) return ElMessage.warning('找不到目标集号')
  applyingIdx.value = i
  try {
    // 有验盘结果就直接用，不再拉第二遍
    let rows: any[] = []
    let oChars = 0
    let imgNote = ''
    const p = probe.value[i]
    if (p && p.target === target && Array.isArray(p.rows)) {
      rows = p.rows
      oChars = p.oChars || 0
      imgNote = p.imgNote || ''
    } else {
      const [sR, oR] = await Promise.all([
        api.listShots(target),
        api.getOutline(target).catch(() => null),
      ])
      rows = ((sR as any)?.data ?? sR ?? []) as any[]
      oChars = ((((oR as any)?.data?.outline_md) || '') as string).length
      if (!rows.length && !oChars) {
        ElMessage.warning(`目标 ${target} 暂无落盘内容（无镜、无大纲），未切换中央`)
        return
      }
      const oImg = ((((oR as any)?.data?.outline_image) || '') as string)
      const firstImg = (rows[0] as any)?.images?.[0]?.name || ''
      imgNote = (oImg || firstImg) ? ` · 首帧 ${oImg || firstImg}` : ''
    }
    store.episodeId = target
    store.shots = Array.isArray(rows) ? rows : []
    store.touchSaved()
    store.requestCentralApply(target)
    t.applied = true
    probe.value[i] = null
    saveLocal()
    applyMsg.value[i] = `已填充 ${target}：${store.shots.length}镜${oChars ? `＋大纲${oChars}字` : ''}${imgNote}，中央已同步`
    ElMessage.success(`中央已填充：${target} ${store.shots.length}镜${imgNote}`)
    scrollBottom()
  } catch {
    ElMessage.error('填充失败，后端未起？')
  } finally {
    applyingIdx.value = -1
  }
}
async function reload() {
  loadingList.value = true
  try {
    const r = await api.dshSessions('chat')
    sessions.value = sortSessions(((r.data as any[]) || []).filter(s => (s.scope || 'chat') === 'chat'))
    try {
      const t = await api.dshSessionTitles()
      titles.value = ((t as any)?.data ?? t ?? {}) as Record<string, string>
    } catch { titles.value = {} }
    // 当前选中哪条就保留哪条；没有选中（或已被删）则落到最近一条。
    if (curKey.value && findSession('chat', curKey.value)) {
      selectChat(curKey.value, false)
    } else if (sessions.value[0]) {
      selectChat(sessions.value[0].key, false)
    } else {
      curScope.value = 'chat'
      curKey.value = ''
      curSid.value = ''
      loadLocal()
    }
    scrollBottom()
  } catch { ElMessage.error('后端未起') }
  finally { loadingList.value = false }
}
const skills = ref<any[]>([])
const enabledSkillCount = computed(() => skills.value.filter((s) => s?.enabled !== false).length)
async function loadSkills() {
  try {
    const r = await api.dshSkills()
    skills.value = ((r as any)?.data?.skills ?? (r as any)?.skills ?? []) as any[]
  } catch { skills.value = [] }
}
function selectChat(key: string, resume = true) {
  curScope.value = 'chat'
  curKey.value = key
  curSid.value = (findSession('chat', key) || {}).dsh_session_id || ''
  loadLocal()
  scrollBottom()
  if (resume) void resumeIfAny()
}
function sanitizeSessionKey(v: string): string {
  return String(v || '').trim().replace(/[\\/:*?"<>|]/g, '-').replace(/\s+/g, ' ').slice(0, 60) || '新会话'
}
function uniqueSessionKey(base: string): string {
  const exists = (k: string) => sessions.value.some(s => (s.scope || 'chat') === 'chat' && s.key === k)
  if (!exists(base)) return base
  let n = 2
  while (exists(`${base} ${n}`)) n++
  return `${base} ${n}`
}
function defaultSessionKey(): string {
  const d = new Date()
  const p = (n: number) => String(n).padStart(2, '0')
  return `会话 ${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`
}
async function newChatSession() {
  if (loading.value) return ElMessage.warning('当前会话正在运行，完成或停止后再新建')
  let name = ''
  try {
    const r: any = await ElMessageBox.prompt('给这条会话起个名字，之后在历史里好找。', '新建会话', {
      inputValue: defaultSessionKey(),
      confirmButtonText: '创建',
      cancelButtonText: '取消',
      inputValidator: (v: string) => !!String(v || '').trim() || '名称不能为空',
    })
    name = String(r?.value || '')
  } catch { return }
  const key = uniqueSessionKey(sanitizeSessionKey(name))
  try {
    await api.dshEnsure('chat', key)
    await reload()
    selectChat(key, false)
    focusComposer()
    ElMessage.success('已新建会话')
  } catch (e: any) {
    ElMessage.error((e?.response?.data?.msg || e?.message || '新建会话失败，后端未起？').slice(0, 200))
  }
}
function moveLocalBucket(prefix: string, oldKey: string, newKey: string) {
  const from = `${prefix}:chat:${oldKey}`
  const to = `${prefix}:chat:${newKey}`
  try {
    const v = localStorage.getItem(from)
    if (v !== null) {
      localStorage.setItem(to, v)
      localStorage.removeItem(from)
    }
  } catch {}
}
async function renameSession(s: any) {
  if (loading.value) return ElMessage.warning('当前会话正在运行，完成或停止后再改名')
  let name = ''
  try {
    const r: any = await ElMessageBox.prompt('会话名称只影响列表显示，不会改变对话内容。', '重命名会话', {
      inputValue: s?.key || '',
      confirmButtonText: '保存',
      cancelButtonText: '取消',
      inputValidator: (v: string) => !!String(v || '').trim() || '名称不能为空',
    })
    name = String(r?.value || '')
  } catch { return }
  const oldKey = String(s?.key || '')
  const newKey = sanitizeSessionKey(name)
  if (!oldKey || newKey === oldKey) return
  try {
    await api.dshRename('chat', oldKey, newKey)
  } catch (e: any) {
    return ElMessage.error((e?.response?.data?.msg || e?.message || '改名失败').slice(0, 200))
  }
  moveLocalBucket('dsh-turns', oldKey, newKey)
  moveLocalBucket('dsh-run', oldKey, newKey)
  moveLocalBucket('dsh-compact', oldKey, newKey)
  if (curKey.value === oldKey) {
    curKey.value = newKey
    curSid.value = s?.dsh_session_id || ''
    loadLocal()
  }
  await reload()
  ElMessage.success('会话已改名')
}
async function ensureChatSession(): Promise<boolean> {
  if (curKey.value && findSession('chat', curKey.value)) {
    curScope.value = 'chat'
    return true
  }
  // 清空当前会话后保留同一个 key，下一条消息仍落回这条会话。
  if (curKey.value) {
    try {
      await api.dshEnsure('chat', curKey.value)
      await reload()
      if (findSession('chat', curKey.value)) return true
    } catch {}
  }
  if (sessions.value[0]) {
    selectChat(sessions.value[0].key, false)
    return true
  }
  try {
    await api.dshEnsure('chat', 'default')
    await reload()
    if (findSession('chat', 'default')) {
      selectChat('default', false)
      return true
    }
  } catch {}
  ElMessage.error('新建会话失败，后端未起？')
  return false
}
function pick(s: any): boolean {
  if (loading.value) {
    ElMessage.warning('当前会话正在运行，先停止或等完成再切换')
    return false
  }
  if (!s?.key) return false
  selectChat(String(s.key))
  // 点卡即进入该对话：聚焦输入框，可直接继续聊
  focusComposer()
  return true
}
function pickAndClose(s: any) {
  if (pick(s)) histOpen.value = false
}

// 单轮操作：引用进输入框 / 复制 / 删除整轮（一问一答一起删）
function focusComposer() {
  nextTick(() => {
    const ta = document.querySelector('.right .chat-intent .intent-editor') as HTMLElement | null
    ta?.focus()
  })
}
function quoteText(s: string) {
  if (!s) return
  const q = s.split('\n').map(l => `> ${l}`).join('\n')
  msg.value = msg.value ? msg.value.replace(/\s+$/, '') + `\n${q}\n` : `${q}\n`
  focusComposer()
}
async function copyText(s: string) {
  if (!s) return
  try {
    await navigator.clipboard.writeText(s)
    ElMessage.success('已复制')
  } catch {
    try {
      const ta = document.createElement('textarea')
      ta.value = s
      document.body.appendChild(ta)
      ta.select()
      document.execCommand('copy')
      ta.remove()
      ElMessage.success('已复制')
    } catch { ElMessage.error('复制失败') }
  }
}
function delTurn(i: number) {
  turns.value.splice(i, 1)
  // 索引键的状态（验盘/回执/变更卡）一起清，免得错位挂到别的轮
  probe.value = {}
  applyMsg.value = {}
  changeCard.value = {}
  saveLocal()
}

// 普通会话列表：不按项目/集号隔离，删除后可落回最近一条。

async function delSession(s: any) {
  if (loading.value && s.key === curKey.value) await stop()
  let remoteOk = true
  try {
    await api.dshDeleteSession('chat', s.key)
  } catch {
    remoteOk = false
  }
  // 本地秒删：先清掉，不让卡片卡死
  for (const prefix of ['dsh-turns', 'dsh-run', 'dsh-compact']) {
    try { localStorage.removeItem(`${prefix}:chat:${s.key}`) } catch {}
  }
  sessions.value = sessions.value.filter(x => !(x.key === s.key && (x.scope || 'chat') === 'chat'))
  if (curKey.value === s.key) {
    const next = sessions.value[0]
    if (next) selectChat(next.key)
    else {
      curKey.value = ''
      curSid.value = ''
      turns.value = []
      scrollBottom()
    }
  }
  ElMessage.success(remoteOk ? '会话已删除' : '本地已删除（后端待重启同步，刷新后若重现请重启后端）')
}

const pendingCompact = ref('')
const compacting = ref(false)
function compactStoreKey() { return `dsh-compact:${curScope.value}:${curKey.value || 'new'}` }
function loadPendingCompact() { try { pendingCompact.value = localStorage.getItem(compactStoreKey()) || '' } catch { pendingCompact.value = '' } }
function savePendingCompact(v: string) { pendingCompact.value = v; try { if (v) localStorage.setItem(compactStoreKey(), v); else localStorage.removeItem(compactStoreKey()) } catch {} }

async function clearCurrent(skipConfirm = false) {
  if (!skipConfirm) {
    try { await ElMessageBox.confirm('清空当前会话？', '清空', { type: 'warning', confirmButtonText: '清空', cancelButtonText: '取消' }) } catch { return }
  }
  if (loading.value) await stop()
  const scope = 'chat', key = curKey.value
  if (!key) return ElMessage.warning('当前没有会话')
  try { await api.dshDeleteSession(scope, key) } catch {}
  try { localStorage.removeItem(`dsh-turns:${scope}:${key}`) } catch {}
  savePendingCompact('')
  sessions.value = sessions.value.filter(x => !(x.key === key && (x.scope || 'chat') === scope))
  curSid.value = ''
  curKey.value = key
  curScope.value = scope
  turns.value = []
  saveLocal()
  scrollBottom()
  ElMessage.success('已清空')
}

async function compactCurrent(skipConfirm = false) {
  if (!turns.value.length) return ElMessage.warning('暂无对话')
  if (loading.value || compacting.value) return
  if (!skipConfirm) {
    try { await ElMessageBox.confirm('压缩当前会话？', '压缩', { type: 'warning', confirmButtonText: '压缩', cancelButtonText: '取消' }) } catch { return }
  }
  compacting.value = true
  try {
    const transcript = turns.value.map(t => `用户：${t.q}\n助手：${t.a || ''}`).join('\n\n').slice(-8000)
    const r: any = await api.dshCompact(curScope.value, curKey.value, transcript)
    const summary = ((r?.data?.summary || r?.summary || '') as string).trim()
    if (!summary) throw new Error('摘要为空')
    try { await api.dshDeleteSession(curScope.value, curKey.value) } catch {}
    sessions.value = sessions.value.filter(x => !(x.key === curKey.value && (x.scope || '') === curScope.value))
    curSid.value = ''
    turns.value = [{ q: '压缩摘要', a: summary }]
    savePendingCompact(summary)
    saveLocal()
    scrollBottom()
    ElMessage.success('已压缩')
  } catch (e: any) {
    ElMessage.error((e?.response?.data?.msg || e?.message || '压缩失败').slice(0, 200))
  } finally { compacting.value = false }
}

async function stop() {
  // 显式停止＝杀后端 run（唯一会杀进程的入口）。先断本地跟随，UI 立刻响应。
  const rid = savedRun()
  aborter.value?.abort()
  if (rid) { try { await api.dshRunStop(rid) } catch {} }
  forgetRun()
  const last = turns.value[turns.value.length - 1]
  if (last && !last.a) { last.a = '[已停止]'; saveLocal() }
  loading.value = false
  progress.value = ''
}

async function onPick(e: Event, kind: 'image' | 'file' | 'video') {
  const input = e.target as HTMLInputElement
  const files = Array.from(input.files || [])
  input.value = ''
  if (!files.length) return
  // 上传上限：图片 10MB / 文件 20MB / 参考视频 300MB（与后端抽帧上限对齐）
  const limit = kind === 'image' ? 10 * 1024 * 1024 : kind === 'video' ? 300 * 1024 * 1024 : 20 * 1024 * 1024
  uploading.value = true
  try {
    for (const f of files) {
      if (kind === 'image' && !f.type.startsWith('image/')) continue
      if (kind === 'video' && !f.type.startsWith('video/')) continue
      if (f.size > limit) { ElMessage.warning(`${f.name} 超过${Math.round(limit / 1024 / 1024)}MB，已跳过`); continue }
      const d = await api.uploadFile(f)
      const row = d?.data || d
      const att: Att = { name: f.name, url: row.url, path: row.path, kind, size: f.size }
      if (kind === 'video') att.dur = await probeVideoDur(f)
      pending.value.push(att)
    }
  } catch {
    ElMessage.error('上传失败，后端未起？')
  } finally {
    uploading.value = false
  }
}

function probeVideoDur(f: File): Promise<number> {
  return new Promise(resolve => {
    try {
      const url = URL.createObjectURL(f)
      const v = document.createElement('video')
      v.preload = 'metadata'
      v.onloadedmetadata = () => { const d = v.duration || 0; URL.revokeObjectURL(url); resolve(d) }
      v.onerror = () => { URL.revokeObjectURL(url); resolve(0) }
      v.src = url
      setTimeout(() => resolve(0), 8000)
    } catch { resolve(0) }
  })
}

// 参考视频抽帧：调 video-frames，关键帧引用拼进输入框，agent 直接看图找灵感
const framing = ref('')
async function extractFrames(f: Att) {
  if (framing.value) return
  framing.value = f.path
  try {
    const r: any = await api.videoFrames({ path: f.path, max_frames: 12 })
    const d = r?.data ?? r
    const frames = (d?.frames ?? []) as any[]
    if (!frames.length) { ElMessage.warning('没抽出关键帧'); return }
    const refs = frames.map(x => `@data/uploads/${x.name}`).join('\n')
    msg.value = msg.value ? msg.value.replace(/\s+$/, '') + `\n${refs}\n` : `${refs}\n`
    ElMessage.success(`已抽 ${frames.length} 帧（片长${d?.duration_s ?? '?'}s），引用已填入输入框`)
    focusComposer()
  } catch (e: any) {
    ElMessage.error((e?.response?.data?.msg || e?.message || '抽帧失败').slice(0, 120))
  } finally {
    framing.value = ''
  }
}

async function send() {
  const text = msg.value.trim()
  if (text === '/clear') { msg.value = ''; void clearCurrent(true); return }
  if (text === '/compact') { msg.value = ''; void compactCurrent(true); return }
  if (text.startsWith('/')) {
    const c = slashCommands.find(x => x.cmd.slice(1).startsWith(text.slice(1).toLowerCase()))
    if (c) { msg.value = ''; if (c.cmd === '/clear') void clearCurrent(true); else void compactCurrent(true); return }
    return ElMessage.warning('未知指令')
  }
  if ((!text && !pending.value.length) || loading.value) return
  // 普通会话：没有选中历史就新建默认；页面上下文只拼进本轮消息，不改变会话 key。
  if (!(await ensureChatSession())) return
  // 附件以后端 cwd 为基准的 @path 引用拼进消息，dsh 侧可直接读取；分镜域默认带上集号，防 agent 从图片文件名猜集号
  const uploadRef = (p: string) => {
    const base = String(p || '').trim().replace(/\\/g, '/').replace(/^\/+/, '').replace(/^data\/uploads\//, '')
    return base ? `@data/uploads/${base}` : ''
  }
  const pendRefs = pending.value.map(f => uploadRef(f.path)).filter(Boolean)
  const pendPaths = new Set(pending.value.map(f => String(f.path || '').replace(/\\/g, '/').replace(/^\/+/, '').replace(/^data\/uploads\//, '')))
  const mentionPaths = (mentionRefs.value || [])
    .filter((r: any) => {
      const base = String(r.path || '').trim().replace(/\\/g, '/').replace(/^\/+/, '').replace(/^data\/uploads\//, '')
      return r.name && text.includes('@' + r.name) && base && !pendPaths.has(base)
    })
    .map((r: any) => `@${r.name} 对应 ${uploadRef(r.path)}`)
  const refs = [...pendRefs, ...mentionPaths].join('\n')
  // 页面感知：给 agent 看这一页的对象（方案原文 / 集号 / 什么都不给）
  const ctx = pageContext.value
  const sumPart = pendingCompact.value ? `【历史摘要】\n${pendingCompact.value}` : ''
  const q = [sumPart, ctx, text, refs].filter(Boolean).join('\n')
  savePendingCompact('')
  const files = pending.value.slice()
  msg.value = ''
  pending.value = []
  // 先行落屏：用户消息与附件立刻可见，不等回包
  turns.value.push({ q: text || '(附件)', a: '', files })
  saveLocal()
  const idx = turns.value.length - 1
  loading.value = true
  progress.value = '运行中…'
  scrollBottom()
  // 方案快照先抓：这轮 agent 改了什么，回合结束靠它算差
  await snapPlan()
  const ac = new AbortController()
  let runId = ''
  try {
    // 起 run：任务由后端线程持有，切页/刷新只会断"跟随"，不再杀掉这一轮
    const st: any = await api.dshRunStart({ scope: curScope.value, key: curKey.value, message: q, session_id: curSid.value || undefined })
    runId = st?.data?.run_id || ''
    if (!runId) throw new Error('起任务失败：' + JSON.stringify(st).slice(0, 140))
    rememberRun(runId)
    const r = await followRun(runId, 0, idx, ac)
    if (r.done) {
      forgetRun()
      if (r.done.session_id && r.done.session_id !== curSid.value) { curSid.value = r.done.session_id; await reload() }
      fillAAt(idx, r.done.answer || '(空回包)')
      if (r.done.retried) ElMessage.info('上一轮被拒答，已自动重试并替换结果')
      void checkPlanChange(idx)
    } else if (r.aborted) {
      // 断开跟随（切页/刷新）：任务在后端继续跑，run_id 已记住，回来会自动重连
    } else if (r.stoppedFlag) {
      forgetRun()
      fillAAt(idx, '[已停止]')
      void checkPlanChange(idx)
    } else {
      // 流断了（切页/刷新/网络）：去问 run 的真实状态——任务可能还在跑，也可能已经跑完
      let st: any = null
      try { st = (await api.dshRunState(runId))?.data } catch {}
      if (st && st.status !== 'running') { forgetRun(); applyFinished(st) }
      else { rememberRun(runId) }   // 保留 run_id，回来/刷新后自动重连
      void checkPlanChange(idx)
    }
  } catch (e: any) {
    forgetRun()
    const m = (e?.message || '调用失败').slice(0, 200)
    fillAAt(idx, '[失败] ' + m)
    ElMessage.error(m.slice(0, 120))
    void checkPlanChange(idx)
  } finally {
    loading.value = false
    progress.value = ''
    aborter.value = null
  }
  scrollBottom()
}

/** 跟随一个后端 run：进度文案 + 事件计数 + 断线即返回（不杀任务）。 */
async function followRun(runId: string, from: number, idx: number, ac: AbortController, tag = '') {
  const t0 = Date.now()
  let evCount = 0
  let evAt = Date.now()
  let done: any = null
  let errMsg = ''
  let stoppedFlag = false
  let aborted = false
  let streamErr = ''
  // 事件计数由 tick 统一渲染（历史 bug：tick 每秒覆盖 SSE 处理器写的文案，
  // 长任务永远只显示"运行中…Ns"，看着像卡死；写 3 分钟剧本单步静默可超 100s，属正常）
  acts.value = []
  const tick = setInterval(() => {
    nowTs.value = Date.now()
    const s = Math.floor((Date.now() - t0) / 1000)
    if (idx >= 0 && turns.value[idx]?.a) return
    if (!evCount) {
      if (s >= 8) progress.value = `运行中…${tag}${s}s`
      return
    }
    progress.value = `运行中…${tag} 事件 ${evCount} · ${s}s`
  }, 1000)
  loading.value = true
  progress.value = `运行中…${tag}`
  aborter.value = ac
  try {
    await api.dshRunFollow(runId, from, (ev, d) => {
      if (ev === 'dsh') { evCount = d?.n || evCount; evAt = Date.now(); pushAct(d?.label || '') }
      else if (ev === 'retry') progress.value = d?.msg || '检测到拒答，自动重试中…'
      else if (ev === 'done') done = d
      else if (ev === 'error') { errMsg = d?.msg || '调用失败'; stoppedFlag = !!d?.stopped }
    }, ac.signal)
  } catch (e: any) {
    // 连接类失败（切页 abort / 刷新 network error / nginx 断）都不再当成任务失败：
    // run 在后端，调用方会去问 run 的真实状态再决定怎么显示
    if (ac.signal.aborted) aborted = true
    else streamErr = (e?.message || '流中断').slice(0, 200)
  } finally {
    clearInterval(tick)
    progress.value = ''
  }
  return { done, errMsg, stoppedFlag, aborted, streamErr }
}

/** 把已完成/中断的 run 结果补回最后一轮气泡（刷新、切页回来后走这里）。 */
function applyFinished(st: any) {
  const last = turns.value[turns.value.length - 1]
  if (!last) return
  // 空答案 or 之前的"[失败] …"占位才覆盖；真答案/已停止不动
  if (last.a && !last.a.startsWith('[失败]')) return
  if (st.status === 'done') last.a = st.answer || '(空回包)'
  else if (st.status === 'stopped') last.a = '[已停止]'
  else last.a = '[失败] ' + String(st.err || '流中断').slice(0, 200)
  saveLocal()
  scrollBottom()
}

/** 重连：页面加载/切回会话时，把后端还在跑（或刚跑完）的那一轮接回气泡。 */
async function resumeIfAny() {
  if (loading.value) return
  let rid = savedRun()
  if (!rid) {
    // 本地游标丢了（新标签页/换设备）：按会话键问后端还有没有在跑的 run
    try {
      const arr: any[] = ((await api.dshRuns({ scope: curScope.value, key: curKey.value, limit: 3 }))?.data) || []
      const running = arr.find(x => x && x.status === 'running')
      if (running) rid = running.id
      else if (arr[0]) { applyFinished(arr[0]); return }
      if (!rid) return
    } catch { return }
  }
  let st: any = null
  try { st = (await api.dshRunState(rid))?.data } catch { forgetRun(); return }
  if (!st) { forgetRun(); return }
  if (st.status !== 'running') { forgetRun(); applyFinished(st); return }
  rememberRun(rid)
  const idx = Math.max(0, turns.value.length - 1)
  const ac = new AbortController()
  await snapPlan()
  const r = await followRun(rid, 0, idx, ac, '（已重连）')
  if (r.aborted) return
  if (r.done) {
    forgetRun()
    if (r.done.session_id && r.done.session_id !== curSid.value) { curSid.value = r.done.session_id; await reload() }
    fillAAt(idx, r.done.answer || '(空回包)')
    void checkPlanChange(idx)
  } else if (r.stoppedFlag) { forgetRun(); fillAAt(idx, '[已停止]') }
  else { forgetRun(); fillAAt(idx, '[失败] ' + String(r.errMsg || '流中断').slice(0, 200)) }
}
onMounted(async () => {
  await loadSkills()
  await reload()
  // 页面切换不再换会话；首屏只把已选会话的未完成后端 run 接回来。
  if (curKey.value) await resumeIfAny()
})
</script>
<style scoped>
.right{width:368px;box-sizing:border-box;background:linear-gradient(180deg,rgba(255,95,159,.055) 0%,rgba(10,14,22,.97) 24%,rgba(7,10,16,.99) 100%);border-left:1px solid var(--studio-line);padding:12px;display:flex;flex-direction:column;height:100vh;max-height:100vh;overflow:hidden;flex-shrink:0;position:relative;font-family:var(--suli-font);color:var(--studio-ink)}
.head{display:flex;align-items:center;gap:8px;padding:10px 12px;border-radius:14px;background:#fff;border:1px solid #ffe4ef;box-shadow:0 6px 16px rgba(255,167,198,.10)}
.agent-title{font-size:15px;font-weight:800;color:#ff5d9e;letter-spacing:.03em;display:inline-flex;align-items:center;gap:7px}
.agent-dot{width:9px;height:9px;border-radius:999px;background:linear-gradient(135deg,#ff7ab0,#ff5d9e);box-shadow:0 0 0 4px rgba(255,93,158,.14)}
.agent-btn{border-radius:999px;border:1px solid #ffd1e8 !important;background:#fff5f9 !important;color:#ff5d9e !important;box-shadow:0 4px 10px rgba(255,167,198,.14)}
.agent-btn:hover{border-color:#ff9ec4 !important;background:#fff0f6 !important;transform:translateY(-1px);box-shadow:0 8px 14px rgba(255,120,170,.18)}
.agent-sub{display:flex;gap:8px;margin-top:10px;align-items:center;flex-wrap:wrap}
.sub-pill{font-size:12px;font-weight:700;color:#ff5d9e;background:#fff;border:1px solid #ffd1e8;border-radius:999px;padding:4px 11px;box-shadow:0 4px 10px rgba(255,167,198,.10)}
.hint{font-size:12px;color:var(--suli-text-2);margin:6px 0}
.run-card{margin:6px 0;padding:8px 10px;display:flex;flex-direction:column;gap:6px}
.run-head{display:flex;align-items:center;gap:6px;flex-wrap:wrap}
.run-pulse{width:8px;height:8px;border-radius:50%;background:var(--suli-primary);box-shadow:0 0 0 0 rgba(251,114,153,.6);animation:runpulse 1.6s infinite}
@keyframes runpulse{0%{box-shadow:0 0 0 0 rgba(251,114,153,.55)}70%{box-shadow:0 0 0 8px rgba(251,114,153,0)}100%{box-shadow:0 0 0 0 rgba(251,114,153,0)}}
.run-acts{display:flex;flex-direction:column;gap:2px;max-height:150px;overflow:auto}
.run-act{display:flex;align-items:baseline;gap:6px;font-size:12px;line-height:1.6}
.run-dot{width:6px;height:6px;border-radius:50%;flex:0 0 6px;background:var(--suli-border-hover)}
.run-dot.tool{background:var(--suli-accent)}
.run-dot.result{background:var(--suli-text-3)}
.run-dot.write{background:var(--suli-primary)}
.run-dot.think{background:var(--suli-gold)}
.run-label{flex:1;min-width:0;color:var(--suli-text-2);word-break:break-all}
.run-time{color:var(--suli-text-3);flex:0 0 auto}
.run-foot{font-size:11px;line-height:1.6}
.cur-card{margin-top:8px;padding:10px 12px;cursor:pointer}
.cur-card:hover{border-color:var(--suli-primary)}
.cur-title{display:flex;gap:6px;align-items:center;font-size:12px;color:var(--suli-primary);font-weight:700}
.cur-ico{font-size:14px}
.cur-count{margin-left:auto;font-weight:400;color:var(--suli-text-3);font-size:11px}
.cur-key{margin-top:2px;font-size:14px;font-weight:800;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
/* 会话历史抽屉：盖住右侧面板，照参考（标题左＋三按钮右，空态居中） */
.hist-mask{position:absolute;inset:0;background:rgba(0,0,0,.35);z-index:40}
.hist-drawer{position:absolute;top:0;right:0;bottom:0;width:min(360px,100%);background:var(--suli-surface);border-left:1px solid var(--suli-border);box-shadow:var(--suli-shadow);z-index:41;display:flex;flex-direction:column;transform:translateX(100%);transition:transform .22s ease}
.hist-drawer.open{transform:translateX(0)}
.hist-head{display:flex;gap:2px;align-items:center;padding:12px 12px 8px;font-size:15px}
.hist-tools{display:flex;gap:8px;align-items:center;padding:0 12px 8px}
.hist-list{flex:1;overflow-y:auto;padding:4px 12px 12px;display:flex;flex-direction:column;gap:8px}
.hist-empty{text-align:center;color:var(--suli-text-3);font-size:13px;margin-top:48px}
.hist-item{padding:10px 12px;cursor:pointer}
.hist-item:hover{border-color:var(--suli-primary)}
.hist-item.active{border-color:var(--suli-primary)}
.hist-top{display:flex;gap:4px;align-items:center;min-width:0}
.dot{width:8px;height:8px;border-radius:50%;flex-shrink:0}
.dot.on{background:var(--suli-success,#2da44e)}
.dot.off{background:var(--suli-text-3,#a3a3a3)}
.hist-key{font-size:13px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:190px}
.hist-meta{margin-top:4px;font-size:11px;color:var(--suli-text-2)}
.hist-title{margin-top:2px;font-size:11px;line-height:1.45;color:var(--suli-text-3);display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.hist-rename{display:flex;gap:6px;align-items:center}
.turns{flex:1;overflow-y:auto;overflow-x:hidden;overscroll-behavior:contain;margin-top:8px;display:flex;flex-direction:column;gap:8px;min-height:0}
.turn{display:flex;flex-direction:column;gap:8px}
.bubble-row{display:block}
.bubble-row.from-user{text-align:right}
.bubble-row.from-agent{text-align:left}
.bubble{display:inline-block;vertical-align:top;max-width:88%;padding:9px 11px;font-size:12px;white-space:pre-wrap;word-break:break-word;text-align:left;box-sizing:border-box}
.user-b{background:var(--suli-primary);color:#fff;border-radius:14px 4px 14px 14px}
.agent-b{background:var(--suli-surface);border:1px solid var(--suli-border);border-radius:4px 14px 14px 14px;color:var(--suli-text)}
.q{font-weight:600}
.user-b .md-view{color:#fff}
.user-b .md-view :deep(p),
.user-b .md-view :deep(li),
.user-b .md-view :deep(h1),
.user-b .md-view :deep(h2),
.user-b .md-view :deep(h3),
.user-b .md-view :deep(h4),
.user-b .md-view :deep(blockquote),
.user-b .md-view :deep(td),
.user-b .md-view :deep(th){color:#fff}
.user-b .md-view :deep(a){color:#fff;text-decoration:underline}
.user-b .md-view :deep(code){background:rgba(255,255,255,.22);color:#fff}
.user-b .md-view :deep(pre){background:rgba(0,0,0,.22)}
.user-b .md-view :deep(pre code){background:none}
.user-b .md-view :deep(blockquote){border-left-color:rgba(255,255,255,.6);background:rgba(255,255,255,.12)}
.user-b .md-view :deep(table),
.user-b .md-view :deep(th),
.user-b .md-view :deep(td){border-color:rgba(255,255,255,.45)}
.user-b .md-view :deep(.md-img){border-color:rgba(255,255,255,.5)}
.a{margin-top:0}
.a.thinking{font-size:12px;color:var(--suli-text-3,#a3a3a3)}
.agent-b .md-view{font-size:12.5px}
.files.files-end{justify-content:flex-end}
.msg-actions{display:flex;gap:0;margin-top:6px}
.from-user .msg-actions{justify-content:flex-end}
.msg-actions .el-button{font-size:11px;padding:3px 9px;min-height:0;color:var(--suli-primary,#FB7299);background:rgba(251,114,153,.1);border-radius:8px;box-shadow:0 1px 5px rgba(251,114,153,.35)}
.msg-actions .el-button:hover{background:rgba(251,114,153,.2)}
.user-b .file-chip{color:#fff;border-color:rgba(255,255,255,.5);background:transparent}
.turn-apply{margin-top:8px;display:flex;gap:8px;align-items:center;flex-wrap:wrap;border-top:1px dashed var(--suli-border);padding-top:8px}
.apply-hint{flex:1;font-size:11px;color:var(--suli-text-2);min-width:140px}
.apply-msg{margin-top:6px;font-size:11px;color:var(--suli-success,#2da44e)}
.files{margin-top:6px;display:flex;gap:6px;flex-wrap:wrap;align-items:center}
.thumb{width:72px;height:72px;border-radius:8px;border:1px solid var(--suli-border)}
.thumb :deep(img){object-fit:cover}
.file-chip{font-size:12px;color:var(--suli-text);text-decoration:none;border:1px solid var(--suli-border);border-radius:8px;padding:4px 8px;background:var(--suli-bg-2,#f4f4f5)}
.file-chip:hover{border-color:var(--suli-primary)}
.composer{flex-shrink:0;border-top:1px solid var(--suli-border);margin-top:auto;padding-top:8px;margin-bottom:12px;background:var(--suli-surface)}
.pending{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:8px}
.pend-chip{display:flex;align-items:center;gap:4px;border:1px solid var(--suli-border);border-radius:8px;padding:2px 4px 2px 2px;background:var(--suli-bg-2,#f4f4f5);max-width:100%}
.pend-thumb{width:32px;height:32px;border-radius:6px;object-fit:cover}
.pend-file{font-size:16px;padding:0 4px}
.pend-name{font-size:12px;max-width:140px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.input-row{display:flex;flex-direction:column;gap:6px;position:relative}
.msg-input{flex:1}
.chat-intent :deep(.intent-editor){height:auto;min-height:88px;max-height:200px}
.chat-intent :deep(.textarea-wrap){width:100%}
.slash-menu{position:absolute;left:0;right:0;bottom:100%;margin-bottom:6px;background:#fff;border:1px solid #ffd1e8;border-radius:14px;box-shadow:0 12px 24px rgba(255,120,170,.16);padding:6px;z-index:40;display:flex;flex-direction:column;gap:4px}
.slash-item{display:flex;align-items:center;gap:10px;width:100%;border:none;background:transparent;border-radius:10px;padding:8px 10px;cursor:pointer;text-align:left}
.slash-item:hover,.slash-item.active{background:#fff0f6}
.slash-cmd{font-weight:800;color:#ff5d9e;font-size:13px;letter-spacing:.02em}
.slash-hint{font-size:12px;color:#b97a91}
.toolbar{display:flex;align-items:center;gap:6px;margin-top:8px}
.tools{display:flex;gap:6px}
.tip{flex:1;text-align:center;font-size:11px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}

/* Studio console overrides */
.right::before{content:"";position:absolute;left:0;top:0;bottom:0;width:1px;background:linear-gradient(180deg,rgba(255,95,159,.35),rgba(88,215,255,.14) 45%,transparent 92%);pointer-events:none}
.head{padding:2px 2px 10px;border-radius:0;background:transparent;border:none;border-bottom:1px solid var(--studio-line);box-shadow:none}
.agent-title{font-size:11px;font-weight:700;color:var(--studio-ink);letter-spacing:.16em;text-transform:uppercase}
.agent-dot{width:6px;height:6px;background:var(--studio-pink);box-shadow:0 0 0 3px rgba(255,95,159,.1),0 0 12px rgba(255,95,159,.72)}
.agent-btn{border-radius:6px;border:1px solid var(--studio-line)!important;background:rgba(255,255,255,.035)!important;color:var(--studio-ink-2)!important;box-shadow:none}
.agent-btn:hover{border-color:rgba(255,95,159,.3)!important;background:rgba(255,95,159,.08)!important;color:var(--studio-pink-2)!important;transform:none;box-shadow:none}
.agent-sub{gap:6px;margin-top:9px}
.sub-pill{font-size:10px;font-weight:600;color:var(--studio-ink-2);background:rgba(255,255,255,.035);border:1px solid var(--studio-line);border-radius:5px;padding:3px 8px;box-shadow:none;letter-spacing:.02em}
.turns{margin-top:10px;gap:10px}
.bubble{font-size:12px;line-height:1.65;padding:9px 11px}
.user-b{background:linear-gradient(135deg,rgba(255,95,159,.96),rgba(216,62,124,.94));border:1px solid rgba(255,255,255,.13);border-radius:10px 3px 10px 10px;box-shadow:0 8px 24px -18px rgba(255,95,159,.8)}
.agent-b{background:rgba(255,255,255,.035);border:1px solid var(--studio-line);border-radius:3px 10px 10px 10px;color:var(--studio-ink)}
.agent-b .md-view{color:var(--studio-ink-2)}
.agent-b .md-view :deep(h1),.agent-b .md-view :deep(h2),.agent-b .md-view :deep(h3),.agent-b .md-view :deep(h4){color:var(--studio-ink)}
.msg-actions .el-button{color:var(--studio-ink-3);background:transparent;border-radius:4px;box-shadow:none;padding:2px 7px}
.msg-actions .el-button:hover{color:var(--studio-pink-2);background:rgba(255,95,159,.07)}
.turn-apply{border-top-color:var(--studio-line)}
.apply-hint{color:var(--studio-ink-3)}
.apply-msg{color:var(--studio-green)}
.files .thumb{border-color:var(--studio-line)}
.file-chip{color:var(--studio-ink-2);border-color:var(--studio-line);background:rgba(255,255,255,.035);border-radius:5px}
.file-chip:hover{border-color:rgba(255,95,159,.3)}
.composer{background:transparent;border-top-color:var(--studio-line);margin-bottom:0;padding-top:9px}
.pending .pend-chip{border-color:var(--studio-line);background:rgba(255,255,255,.035);border-radius:5px}
.pend-thumb{border-radius:4px}
.slash-menu{background:#10151f;border-color:var(--studio-line);border-radius:8px;box-shadow:0 22px 50px -24px #000;padding:4px}
.slash-item{border-radius:5px;padding:8px 9px}
.slash-item:hover,.slash-item.active{background:rgba(255,95,159,.09)}
.slash-cmd{color:var(--studio-pink-2)}
.slash-hint{color:var(--studio-ink-3)}
.run-card{background:rgba(255,255,255,.03);border-color:var(--studio-line)}
.run-pulse{background:var(--studio-pink);box-shadow:0 0 0 0 rgba(255,95,159,.55)}
.run-label{color:var(--studio-ink-2)}
.hist-drawer{background:#0d121b;border-left-color:var(--studio-line)}
.hist-mask{background:rgba(2,4,8,.6)}
.hist-item{background:rgba(255,255,255,.035);border:1px solid var(--studio-line);border-radius:6px}
.hist-item:hover,.hist-item.active{border-color:rgba(255,95,159,.3)}
.hist-key{color:var(--studio-ink)}
.hist-meta{color:var(--studio-ink-3)}
.tip{color:var(--studio-ink-3)}
.chat-idle{height:100%;min-height:320px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:10px;color:var(--studio-ink-3)}
.idle-mark{width:44px;height:44px;border:1px solid var(--studio-line);border-radius:10px;position:relative;background:rgba(255,255,255,.025)}
.idle-mark::before,.idle-mark::after{content:"";position:absolute;background:rgba(255,95,159,.34)}
.idle-mark::before{left:50%;top:10px;bottom:10px;width:1px}
.idle-mark::after{top:50%;left:10px;right:10px;height:1px}
.idle-label{font-size:12px;color:var(--studio-ink-2);letter-spacing:.08em}
.idle-code{font-family:var(--suli-mono);font-size:9px;letter-spacing:.16em;color:var(--studio-ink-3)}

/* ── Sakura Atelier：右侧 Agent 改成一张会呼吸的白瓷便笺 ── */
.right {
  width: 360px;
  padding: 16px;
  border-left: 1px solid rgba(232, 198, 212, 0.62);
  background:
    linear-gradient(180deg, #fffdfd 0%, #ffffff 38%, #fffbfc 100%);
  box-shadow: -22px 0 54px -46px rgba(137, 78, 97, 0.4);
}
.right::before {
  background: linear-gradient(180deg, rgba(245, 111, 159, 0.3), rgba(255, 193, 211, 0.12) 46%, transparent 92%);
}
.head {
  padding: 2px 2px 12px;
  border-bottom: 1px solid rgba(232, 198, 212, 0.62);
}
.agent-title { color: var(--studio-ink); font-size: 11px; letter-spacing: .16em; }
.agent-dot { background: var(--studio-pink); box-shadow: 0 0 0 3px rgba(245, 111, 159, 0.12), 0 0 14px rgba(245, 111, 159, 0.42); animation: agentBreathe 3.2s ease-in-out infinite; }
.agent-btn { border-radius: 9px; border: 1px solid rgba(232, 198, 212, 0.7) !important; background: rgba(255, 255, 255, 0.78) !important; color: var(--studio-ink-2) !important; box-shadow: 0 6px 14px -12px rgba(137, 78, 97, 0.4) !important; }
.agent-btn:hover { border-color: rgba(245, 111, 159, 0.34) !important; background: #fff2f7 !important; color: var(--studio-pink-2) !important; transform: translateY(-1px); }
.agent-sub { gap: 8px; margin-top: 11px; }
.sub-pill { font-size: 11px; font-weight: 650; color: var(--studio-pink-2); background: rgba(255, 255, 255, 0.9); border: 1px solid rgba(232, 198, 212, 0.64); border-radius: 999px; padding: 4px 10px; box-shadow: 0 5px 12px -10px rgba(137, 78, 97, 0.34); letter-spacing: .01em; }
.turns { margin-top: 12px; gap: 12px; }
.bubble { padding: 10px 12px; font-size: 12px; }
.user-b {
  background: linear-gradient(135deg, #ff9ab9 0%, #f56f9f 56%, #e45d8e 100%);
  border: 1px solid rgba(255, 255, 255, 0.42);
  border-radius: 14px 4px 14px 14px;
  box-shadow: 0 10px 24px -20px rgba(226, 79, 127, 0.7);
}
.agent-b {
  background: #ffffff;
  border: 1px solid rgba(232, 198, 212, 0.68);
  border-radius: 4px 14px 14px 14px;
  color: var(--studio-ink);
  box-shadow: 0 7px 18px -16px rgba(137, 78, 97, 0.34);
}
.agent-b .md-view { color: var(--studio-ink-2); }
.agent-b .md-view :deep(h1), .agent-b .md-view :deep(h2), .agent-b .md-view :deep(h3), .agent-b .md-view :deep(h4) { color: var(--studio-ink); }
.msg-actions .el-button { color: var(--studio-pink-2); background: #fff2f7; border-radius: 8px; box-shadow: 0 4px 10px -10px rgba(245, 111, 159, 0.46); padding: 2px 8px; }
.msg-actions .el-button:hover { color: var(--studio-pink-2); background: #ffe9f1; }
.turn-apply { border-top-color: var(--studio-line); }
.apply-hint { color: var(--studio-ink-3); }
.apply-msg { color: var(--studio-green); }
.files .thumb { border-color: var(--studio-line); border-radius: 10px; }
.file-chip { color: var(--studio-ink-2); border-color: var(--studio-line); background: #fff9fb; border-radius: 8px; }
.file-chip:hover { border-color: rgba(245, 111, 159, 0.34); }
.composer { background: transparent; border-top: 1px solid rgba(232, 198, 212, 0.58); padding-top: 10px; }
.pending .pend-chip { border-color: var(--studio-line); background: #fff9fb; border-radius: 8px; }
.slash-menu { background: #fffdfd; border-color: rgba(232, 198, 212, 0.7); border-radius: 14px; box-shadow: 0 22px 48px -28px rgba(137, 78, 97, 0.4); padding: 6px; }
.slash-item { border-radius: 8px; padding: 8px 9px; }
.slash-item:hover, .slash-item.active { background: #fff1f6; }
.slash-cmd { color: var(--studio-pink-2); }
.slash-hint { color: var(--studio-ink-3); }
.run-card { background: #fff7fa; border: 1px solid var(--studio-line); }
.run-pulse { background: var(--studio-pink); box-shadow: 0 0 0 0 rgba(245, 111, 159, 0.5); }
.run-label { color: var(--studio-ink-2); }
.hist-drawer { background: #fffdfd; border-left-color: var(--studio-line); box-shadow: -24px 0 60px -40px rgba(137, 78, 97, 0.46); }
.hist-mask { background: rgba(66, 42, 51, 0.24); backdrop-filter: blur(2px); }
.hist-item { background: #fff; border: 1px solid rgba(232, 198, 212, 0.62); border-radius: 12px; }
.hist-item:hover, .hist-item.active { border-color: rgba(245, 111, 159, 0.36); box-shadow: 0 8px 20px -18px rgba(245, 111, 159, 0.34); }
.hist-key { color: var(--studio-ink); }
.hist-meta { color: var(--studio-ink-3); }
.tip { color: var(--studio-ink-3); }
.chat-idle { color: var(--studio-ink-3); }
.idle-mark {
  width: 58px; height: 58px;
  border: 1px solid rgba(232, 198, 212, 0.74);
  border-radius: 18px;
  background: radial-gradient(circle at 30% 20%, rgba(255, 178, 202, 0.24), transparent 68%), rgba(255, 255, 255, 0.9);
  box-shadow: 0 14px 30px -26px rgba(137, 78, 97, 0.48);
  animation: idleBreathe 4.2s ease-in-out infinite;
}
.idle-mark::before, .idle-mark::after { background: rgba(245, 111, 159, 0.34); }
.idle-label { font-size: 12px; color: var(--studio-ink-2); letter-spacing: .1em; }
.idle-code { font-size: 9px; color: var(--studio-ink-3); }

@keyframes agentBreathe {
  0%, 100% { opacity: .72; transform: scale(.88); }
  50% { opacity: 1; transform: scale(1.12); }
}
@keyframes idleBreathe {
  0%, 100% { transform: translateY(0) scale(.98); box-shadow: 0 14px 30px -26px rgba(137, 78, 97, 0.4); }
  50% { transform: translateY(-3px) scale(1.02); box-shadow: 0 20px 38px -28px rgba(245, 111, 159, 0.42); }
}

/* ── Atelier：右侧 Agent 是一页纸，不是白瓷卡 ── */
.right {
  width: 352px;
  padding: 14px 14px 12px;
  border-left: 1px solid var(--at-line);
  background: var(--at-paper-2) !important;
  box-shadow: none !important;
  color: var(--at-ink);
}
.right::before { display: none; }
.head {
  padding: 2px 2px 11px;
  border-bottom: 1px solid var(--at-line);
  background: transparent;
  box-shadow: none;
}
.agent-title { font-family: var(--at-mono); font-size: 9.5px; font-weight: 500; letter-spacing: .14em; color: var(--at-ink-2); }
.agent-dot { width: 5px; height: 5px; border-radius: 50%; background: var(--at-iris); box-shadow: none; animation: none; }
.agent-btn { border-radius: 1px; border: 1px solid var(--at-line) !important; background: transparent !important; color: var(--at-ink-2) !important; box-shadow: none !important; }
.agent-btn:hover { border-color: var(--at-ink) !important; background: var(--at-paper-3) !important; color: var(--at-ink) !important; transform: none; }
.sub-pill { font-family: var(--at-mono); font-size: 8.5px; font-weight: 500; letter-spacing: .04em; color: var(--at-muted); background: transparent; border: 1px solid var(--at-line); border-radius: 1px; padding: 2px 6px; box-shadow: none; }
.turns { margin-top: 10px; gap: 10px; }
.bubble { border-radius: 2px; font-size: 12px; padding: 9px 11px; }
.user-b { background: var(--at-ink); border: 1px solid var(--at-ink); color: var(--at-paper-2); box-shadow: none; }
.agent-b { background: var(--at-paper-2); border: 1px solid var(--at-line); color: var(--at-ink); box-shadow: none; }
.agent-b .md-view { color: var(--at-ink-2); }
.msg-actions .el-button { color: var(--at-ink-2); background: var(--at-paper-3); border-radius: 1px; box-shadow: none; }
.msg-actions .el-button:hover { color: var(--at-ink); background: #eee7de; }
.files .thumb { border-radius: 1px; border-color: var(--at-line); }
.file-chip { border-radius: 1px; border-color: var(--at-line); background: var(--at-paper-3); color: var(--at-ink-2); }
.file-chip:hover { border-color: var(--at-line-strong); }
.composer { background: transparent; border-top: 1px solid var(--at-line); padding-top: 10px; }
.composer .el-button { border-radius: 2px !important; box-shadow: none; }
.pending .pend-chip { border-radius: 1px; border-color: var(--at-line); background: var(--at-paper-3); }
.pend-thumb { border-radius: 1px; }
.slash-menu { border-radius: 1px; background: var(--at-paper-2); border-color: var(--at-line-strong); box-shadow: 0 12px 30px -24px rgba(27, 22, 32, .45); padding: 4px; }
.slash-item { border-radius: 1px; padding: 8px 9px; }
.slash-item:hover, .slash-item.active { background: var(--at-paper-3); }
.slash-cmd { color: var(--at-iris); }
.run-card { background: var(--at-paper-2); border-color: var(--at-line); }
.run-pulse { background: var(--at-iris); box-shadow: none; }
.hist-drawer { background: var(--at-paper-2); border-left-color: var(--at-line); box-shadow: -12px 0 30px -24px rgba(27, 22, 32, .4); }
.hist-mask { background: rgba(27, 22, 32, .2); backdrop-filter: none; }
.hist-item { background: var(--at-paper-2); border: 1px solid var(--at-line); border-radius: 1px; }
.hist-item:hover, .hist-item.active { border-color: var(--at-line-strong); box-shadow: none; }
.chat-idle { min-height: 240px; gap: 8px; color: var(--at-muted); }
.idle-mark {
  width: 34px; height: 34px;
  border: 1px solid var(--at-line-strong);
  border-radius: 2px;
  background: transparent;
  box-shadow: none;
  animation: none;
}
.idle-mark::before, .idle-mark::after { background: var(--at-line); }
.idle-label { font-family: var(--at-mono); font-size: 9px; color: var(--at-muted); letter-spacing: .1em; }
.idle-code { font-family: var(--at-mono); font-size: 8px; color: var(--at-muted); letter-spacing: .14em; }
@media (max-width: 1100px) {
  .right { width: 320px; }
}
@media (max-width: 900px) {
  .right { width: 100%; height: auto; max-height: none; border-left: 0; border-top: 1px solid var(--at-line); }
}
</style>
