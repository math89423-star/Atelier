import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { dshApi } from '../api/dsh'
import { agentApi } from '../api/agent'

const ACK_KEY = 'atelier.agent.orb.ack'
export const AGENT_FOCUS_KEY = 'atelier.agent.focus'
const FOCUS_KEY = AGENT_FOCUS_KEY
const DONE_WINDOW_MS = 15 * 60 * 1000
const POLL_MS = 3000

export type AgentRunViewStatus = 'idle' | 'running' | 'done' | 'error' | 'stopped'

interface AgentRunRow {
  id?: string
  key?: string
  status?: string
  started_at?: number
  ended_at?: number
  n?: number
  answer?: string
  err?: string
}

function readAck() {
  try { return localStorage.getItem(ACK_KEY) || '' } catch { return '' }
}

function writeAck(id: string) {
  try { if (id) localStorage.setItem(ACK_KEY, id) } catch {}
}

function rowsOf(raw: any): AgentRunRow[] {
  const data = raw?.data ?? raw
  if (Array.isArray(data)) return data
  if (Array.isArray(data?.runs)) return data.runs
  return []
}

function asStatus(value?: string): AgentRunViewStatus {
  if (value === 'running' || value === 'done' || value === 'error' || value === 'stopped') return value
  return 'idle'
}

export const useAgentRuntimeStore = defineStore('agentRuntime', () => {
  const run = ref<AgentRunRow | null>(null)
  const status = ref<AgentRunViewStatus>('idle')
  const pending = ref(0)
  const visible = ref(false)
  const refreshing = ref(false)
  let timer: number | undefined

  const isRunning = computed(() => status.value === 'running')

  const caption = computed(() => {
    if (pending.value > 0) return `${pending.value} 个待确认`
    if (status.value === 'running') return '正在思考'
    if (status.value === 'done') return '已完成'
    if (status.value === 'error') return '运行失败'
    if (status.value === 'stopped') return '已停止'
    return '回到 Agent'
  })

  const title = computed(() => {
    if (pending.value > 0) return `莉露有 ${pending.value} 个待确认操作，点击回到 Agent`
    if (status.value === 'running') return '莉露正在思考，点击回到 Agent'
    if (status.value === 'done') return '莉露已完成，点击查看结果'
    if (status.value === 'error') return '莉露运行失败，点击查看'
    if (status.value === 'stopped') return '莉露已停止，点击查看'
    return '回到 Agent'
  })

  async function refresh() {
    if (refreshing.value) return
    refreshing.value = true
    try {
      const [runsRaw, approvalsRaw] = await Promise.all([
        dshApi.dshRuns({ scope: 'agent', limit: 8 }),
        agentApi.listApprovals({ status: 'pending', limit: 20 }),
      ])
      const rows = rowsOf(runsRaw)
      const next = rows.find((r) => r.status === 'running') || rows[0] || null
      const approvalData = approvalsRaw?.data ?? approvalsRaw ?? {}
      const approvalCount = Number(
        approvalData?.count ?? (Array.isArray(approvalData?.approvals) ? approvalData.approvals.length : 0),
      )
      pending.value = Number.isFinite(approvalCount) ? approvalCount : 0
      run.value = next
      status.value = asStatus(next?.status)
      const ended = Number(next?.ended_at || next?.started_at || 0)
      const recent = ended > 0 && Date.now() - ended < DONE_WINDOW_MS
      const unread = !!next?.id && next.id !== readAck()
      visible.value = pending.value > 0 || (
        !!next && (
          next.status === 'running' ||
          (unread && recent && (next.status === 'done' || next.status === 'error' || next.status === 'stopped'))
        )
      )
    } catch {
      // 网络短暂失败时保留上一次状态，下一次轮询再修正。
    } finally {
      refreshing.value = false
    }
  }

  function start() {
    if (timer) return
    void refresh()
    timer = window.setInterval(() => void refresh(), POLL_MS)
  }

  function stop() {
    if (timer) window.clearInterval(timer)
    timer = undefined
  }

  function acknowledge() {
    if (run.value?.id && status.value !== 'running') writeAck(run.value.id)
    if (status.value !== 'running') visible.value = pending.value > 0
  }

  function focusRun() {
    try {
      if (run.value?.key) localStorage.setItem(FOCUS_KEY, String(run.value.key))
    } catch {}
    if (status.value !== 'running') acknowledge()
  }

  return {
    run, status, pending, visible, refreshing, isRunning, caption, title,
    start, stop, refresh, acknowledge, focusRun,
  }
})
