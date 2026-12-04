import { http } from './http'

/** SSE 解析（`event:`/`data:` 帧）：/stream 与 /runs/<id>/stream 共用 */
async function readSSE(res: Response, onEvent: (ev: string, data: any) => void): Promise<void> {
  const reader = res.body!.getReader()
  const dec = new TextDecoder()
  let buf = ''
  let evName = ''
  const pump = async (): Promise<void> => {
    const { done, value } = await reader.read()
    if (done) return
    buf += dec.decode(value, { stream: true })
    let idx: number
    while ((idx = buf.indexOf('\n\n')) >= 0) {
      const frame = buf.slice(0, idx)
      buf = buf.slice(idx + 2)
      let data = ''
      for (const line of frame.split('\n')) {
        if (line.startsWith('event:')) evName = line.slice(6).trim()
        else if (line.startsWith('data:')) data += line.slice(5).trim()
        // `: ping` 心跳注释行直接忽略
      }
      if (evName && data) {
        try { onEvent(evName, JSON.parse(data)) } catch { onEvent(evName, { raw: data }) }
        evName = ''
      }
    }
    return pump()
  }
  await pump()
}

async function openSSE(url: string, init: RequestInit, onEvent: (ev: string, data: any) => void): Promise<void> {
  let res: Response
  try {
    res = await fetch(url, init)
  } catch (e: any) {
    throw new Error('stream fetch failed: ' + (e?.message || e))
  }
  if (!res.ok || !res.body) {
    let body = ''
    try { body = await res.text() } catch {}
    throw new Error('stream HTTP ' + res.status + (body ? ' ' + body.slice(0, 200) : ''))
  }
  await readSSE(res, onEvent)
}

export const dshApi = {
  dshSessions: (scope = '') => http.get('/v1/dsh/sessions', { params: scope ? { scope } : {} }).then(r => r.data),
  /** 每条会话的一句话标题（辨识历史内容用） */
  dshSessionTitles: () => http.get('/v1/dsh/sessions/titles').then(r => r.data),
  dshEnsure: (scope: string, key: string) => http.post('/v1/dsh/sessions', { scope, key }).then(r => r.data),
  // 单会话收敛：一集一会话，默认 scope=episode key=episodeId，不再按角色/故事分域建会话
  dshEnsureEpisode: (episodeId: string) => http.post('/v1/dsh/sessions', { scope: 'episode', key: episodeId }).then(r => r.data),
  dshSkills: () => http.get('/v1/dsh/skills').then(r => r.data),
  dshSetSkillEnabled: (name: string, enabled: boolean) =>
    http.post(`/v1/dsh/skills/${encodeURIComponent(name)}/enabled`, { enabled }).then(r => r.data),
  dshInstallSkill: (file: File, domain = 'imported') => {
    const form = new FormData()
    form.append('file', file)
    form.append('domain', domain)
    return http.post('/v1/dsh/skills/install', form, { timeout: 120000 }).then(r => r.data)
  },
  dshUninstallSkill: (name: string) =>
    http.delete(`/v1/dsh/skills/${encodeURIComponent(name)}`).then(r => r.data),

  dshPlugins: () => http.get('/v1/dsh/plugins', { timeout: 90000 }).then(r => r.data),
  dshSetPluginEnabled: (entryId: string, enabled: boolean) =>
    http.post(`/v1/dsh/plugins/${encodeURIComponent(entryId)}/enabled`, { enabled }, { timeout: 90000 }).then(r => r.data),
  dshInstallPlugin: (spec: string) =>
    http.post('/v1/dsh/plugins/install', { spec }, { timeout: 300000 }).then(r => r.data),
  dshRemovePluginBundle: (name: string) =>
    http.delete(`/v1/dsh/plugins/bundle/${encodeURIComponent(name)}`, { timeout: 300000 }).then(r => r.data),

  /** Agent 长期记忆：列表、新建、编辑、置顶、删除（写操作由后端转 dsh-ltm，维护 FTS） */
  dshMemory: (limit = 200) => http.get('/v1/dsh/memory', { params: { limit } }).then(r => r.data),
  dshMemoryCreate: (p: { text: string; tags?: string[]; pinned?: boolean }) =>
    http.post('/v1/dsh/memory', p).then(r => r.data),
  dshMemoryUpdate: (id: number, patch: { text?: string; tags?: string[]; pinned?: boolean; expected_revision?: number }) =>
    http.patch(`/v1/dsh/memory/${id}`, patch).then(r => r.data),
  dshMemoryDelete: (id: number, expectedRevision?: number) =>
    http.delete(`/v1/dsh/memory/${id}`, { data: { expected_revision: expectedRevision } }).then(r => r.data),
  dshDeleteSession: (scope: string, key: string) => http.delete('/v1/dsh/sessions', { data: { scope, key }, params: { scope, key } }).then(r => r.data),
  dshCompact: (scope: string, key: string, transcript: string) => http.post('/v1/dsh/sessions/compact', { scope, key, transcript }, { timeout: 200000 }).then(r => r.data),
  dshRename: (scope: string, key: string, new_key: string) => http.put('/v1/dsh/sessions/rename', { scope, key, new_key }).then(r => r.data),
  /** 会话换组：历史跟着 dsh_session_id 走，可逆（用于角色页继承旧集历史） */
  dshMoveSession: (from: { scope: string; key: string }, to: { scope: string; key: string }) =>
    http.post('/v1/dsh/sessions/move', { from_scope: from.scope, from_key: from.key, to_scope: to.scope, to_key: to.key }).then(r => r.data),
  dshRun: (p: { scope: string; key: string; message: string; session_id?: string }) => http.post('/v1/dsh/run', p, { timeout: 200000 }).then(r => r.data),

  // —— 长任务持久化（run 由后端持有，客户端只跟随）——
  dshRunStart: (p: { scope: string; key: string; message: string; session_id?: string; model?: string }) =>
    http.post('/v1/dsh/run/start', p).then(r => r.data),
  dshRuns: (params: { scope?: string; key?: string; limit?: number } = {}) =>
    http.get('/v1/dsh/runs', { params }).then(r => r.data),
  dshRunState: (runId: string) => http.get(`/v1/dsh/runs/${runId}`).then(r => r.data),
  dshRunStop: (runId: string) => http.post(`/v1/dsh/runs/${runId}/stop`).then(r => r.data),
  /** 跟随 run：`from` 是回放游标（事件序号）；断线只断跟随，后端继续跑 */
  dshRunFollow: (runId: string, from: number, onEvent: (ev: string, data: any) => void, signal?: AbortSignal) =>
    openSSE(`${import.meta.env.VITE_API_BASE || '/api'}/v1/dsh/runs/${encodeURIComponent(runId)}/stream?from=${from}`, { method: 'GET', signal }, onEvent),

  /** 起 run 后原地跟随（断线不再杀任务） */
  dshRunStream: (p: { scope: string; key: string; message: string; session_id?: string; model?: string }, onEvent: (ev: string, data: any) => void, signal?: AbortSignal) =>
    openSSE(`${import.meta.env.VITE_API_BASE || '/api'}/v1/dsh/stream`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(p), signal,
    }, onEvent),
}
