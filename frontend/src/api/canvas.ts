import { http } from './http'

/** 自由画布：画布 CRUD + 节点生成（生成走 Atelier 后端 → L-Port 轻量执行接口）。 */
export const canvasApi = {
  list: () => http.get('/v1/canvas').then(r => r.data),
  create: (name: string) => http.post('/v1/canvas', { name }).then(r => r.data),
  get: (id: string) => http.get(`/v1/canvas/${id}`).then(r => r.data),
  save: (id: string, body: any) => http.put(`/v1/canvas/${id}`, body).then(r => r.data),
  remove: (id: string) => http.delete(`/v1/canvas/${id}`).then(r => r.data),
  upload: (file: File) => {
    const fd = new FormData()
    fd.append('file', file)
    return http.post('/v1/uploads', fd).then(r => r.data)
  },
  generate: (id: string, body: any) =>
    http.post(`/v1/canvas/${id}/generate`, body, { timeout: 60000 }).then(r => r.data),
  task: (id: string, taskId: string) =>
    http.get(`/v1/canvas/${id}/task/${taskId}`).then(r => r.data),
  saveAsset: (id: string, nodeId: string, body: any) =>
    http.post(`/v1/canvas/${id}/nodes/${nodeId}/save-asset`, body).then(r => r.data),
}
