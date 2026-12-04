import { http } from './http'
import { withBase } from '../utils/base'

export interface AgentArtifact {
  id: string
  type: string
  type_label?: string
  title: string
  summary: string
  project_id?: string
  episode_id?: string
  status?: string
  updated_at?: number
  branch_label?: string
  refine_url?: string
  payload?: Record<string, any>
}

export interface AgentProfile {
  name: string
  latin_name: string
  short_name: string
  avatar: string
  avatar_url: string
  role: string
  origin: string
  self_ref: string
  address: string
  language: string
  appearance: string
  personality: string
  tone: string
  system_prompt: string
}

export const DEFAULT_AGENT_PROFILE: AgentProfile = {
  name: '莉露恩',
  latin_name: 'Lilune',
  short_name: '莉露',
  avatar: '莉',
  avatar_url: withBase('/agent-lilune.png'),
  role: 'Atelier 艺术总监 / Agent',
  origin: '百合庭院',
  self_ref: '我',
  address: '你（需要强调职责时称「制作人」）',
  language: '简体中文为主，必要术语保留英文',
  appearance: '',
  personality: '',
  tone: '',
  system_prompt: '',
}

/** Agent 工具网关：房间审批卡只读摘要；approve / reject 用 approval_id 或一次性 token。 */
export const agentApi = {
  listTools: () => http.get('/v1/agent/tools').then(r => r.data),
  getProfile: () => http.get('/v1/agent/profile').then(r => {
    const data = r.data
    const profile = data?.data?.profile
    if (profile?.avatar_url && String(profile.avatar_url).startsWith('/agent-')) {
      profile.avatar_url = withBase(profile.avatar_url)
    }
    return data
  }),
  listArtifacts: (params: {
    project_id?: string
    episode_id?: string
    type?: string
    limit?: number
    include_unscoped?: boolean
  } = {}) => http.get('/v1/agent/artifacts', { params }).then(r => r.data),
  getArtifact: (id: string) =>
    http.get(`/v1/agent/artifacts/${encodeURIComponent(id)}`).then(r => r.data),
  getMode: (projectId: string) =>
    http.get('/v1/agent/mode', { params: { project_id: projectId } }).then(r => r.data),
  setMode: (projectId: string, mode: 'ideation' | 'production') =>
    http.post('/v1/agent/mode', { project_id: projectId, mode }).then(r => r.data),
  listApprovals: (params: { status?: string; project_id?: string; limit?: number } = {}) =>
    http.get('/v1/agent/approvals', { params }).then(r => r.data),
  getApproval: (ref: string) =>
    http.get(`/v1/agent/approvals/${encodeURIComponent(ref)}`).then(r => r.data),
  decideApproval: (ref: string, decision: 'approve' | 'reject') =>
    http.post(`/v1/agent/approvals/${encodeURIComponent(ref)}`, { decision }, { timeout: 60000 }).then(r => r.data),
  audit: (params: { tool?: string; limit?: number } = {}) =>
    http.get('/v1/agent/audit', { params }).then(r => r.data),
}
