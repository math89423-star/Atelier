import { http } from './http'

export type OrderStatus =
  | 'waiting'
  | 'submitted'
  | 'queued'
  | 'running'
  | 'paused'
  | 'completed'
  | 'failed'
  | 'cancelled'

export interface A2AOrderTask {
  Task_ID?: string
  Task_Description?: string
  Task_Doc?: string
  Task_Sources?: Array<{ url?: string; name?: string; mime?: string; note?: string }>
  task_id?: string
  status?: string
  image_url?: string
  error?: string
  gpu_id?: number | string | null
  started_at?: string
  completed_at?: string
  elapsed_sec?: number
  progress?: A2AOrderProgress
}

export interface A2AOrderProgress {
  mode: 'none' | 'indeterminate' | 'determinate'
  percent: number | null
  node: string
  label: string
}

export interface A2AOrderEvent {
  id?: number
  job_id?: string
  event_type: string
  payload?: Record<string, any>
  created_at: string
  seq?: number
}

export interface A2AOrder {
  job_id: string
  task_id?: string
  task_ref?: string
  quote_id?: string
  plan_id: string
  plan_revision?: string
  raw_status?: string
  status: OrderStatus
  status_label?: string
  status_tone?: 'warn' | 'danger' | 'info' | 'active' | 'ok' | 'muted'
  status_reason?: string
  feasibility?: string
  title: string
  project_id: string
  project_name: string
  plan_title: string
  origin?: Record<string, string>
  template_id?: string
  workflow_name?: string
  engine?: string
  route?: string
  width?: number | null
  height?: number | null
  estimated_time_sec?: number | null
  estimated_cost?: { amount?: number; currency?: string }
  prompt_preview?: string
  quote?: Record<string, any>
  capacity?: Record<string, any>
  task: A2AOrderTask
  task_order?: A2AOrderTask
  artifact?: { url?: string }
  image_url?: string
  error?: string
  progress?: A2AOrderProgress
  last_event?: { type: string; at: string; message: string } | null
  created_at: string
  updated_at: string
  events?: A2AOrderEvent[]
}

export interface OrderCounts {
  waiting: number
  submitted: number
  queued: number
  running: number
  paused: number
  completed: number
  failed: number
  cancelled: number
  active: number
  executing: number
  all: number
  recent_completed: number
}

export interface OrdersPayload {
  items: A2AOrder[]
  counts: OrderCounts
  total: number
  limit: number
  offset: number
  server_time: string
}

interface Envelope<T> {
  code: number
  msg?: string
  data: T
}

export async function fetchOrders(params: {
  status?: string
  project_id?: string
  q?: string
  limit?: number
  offset?: number
} = {}): Promise<OrdersPayload> {
  const response = await http.get<Envelope<OrdersPayload>>('/v1/art/production/orders', {
    params: { ...params, limit: params.limit || 100, offset: params.offset || 0 },
  })
  if (response.data?.code !== 0) throw new Error(response.data?.msg || '任务单加载失败')
  return response.data.data
}

export async function fetchOrder(jobId: string): Promise<A2AOrder> {
  const response = await http.get<Envelope<A2AOrder>>(
    `/v1/art/production/orders/${encodeURIComponent(jobId)}`,
  )
  if (response.data?.code !== 0) throw new Error(response.data?.msg || '任务单详情加载失败')
  return response.data.data
}
