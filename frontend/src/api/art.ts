import { http } from './http'

/** 单图创作（art plan）：方案 CRUD → 直投 L-Port 收件箱 → 各引擎提示词回传收口。 */
export const artPlanApi = {
  /** 方案列表（投影：不含提示词正文，只给状态与计数）。 */
  listPlans: () => http.get('/v1/art/plans').then(r => r.data),
  /** 方案详情（带 prompts / blueprint）。 */
  getPlan: (id: string) => http.get(`/v1/art/plans/${id}`).then(r => r.data),
  /** 按镜取图像提示词：{shot_id: {plan_id, engines, prompts, tier}}。 */
  plansByShot: (episode_id: string) => http.get('/v1/art/plans/by-shot', { params: { episode_id } }).then(r => r.data),
  /** 方案轻量状态（回传等待轮询：不含提示词正文）。 */
  planStatus: (id: string) => http.get(`/v1/art/plans/${id}/status`).then(r => r.data),
  /** 建/改方案（agent 讨论定稿后也调这里落库）。 */
  savePlan: (body: any) => http.post('/v1/art/plans', body).then(r => r.data),
  deletePlan: (id: string) => http.delete(`/v1/art/plans/${id}`).then(r => r.data),
  /** 直投 L-Port：写收件箱 suli_packages/<pkg>/（包型 art_plan），回 package_id。 */
  pushToLport: (plan_id: string) => http.post('/v1/art/push-lport', { plan_id }).then(r => r.data),
  /** 回程收口（L-Port 调；本仓页面用不到，留作审计/自测）。 */
  importPrompts: (body: any) => http.post('/v1/art/prompts/import', body).then(r => r.data),
  /** A2A：最新待确认制作单（Agent 聊天页确认卡；只读账本，可按方案限定）。 */
  pendingProduction: (plan_id = '') => http.get('/v1/art/production/pending', { params: plan_id ? { plan_id } : {} }).then(r => r.data),
  /** 生成任务单并交给 L-Port；能不能执行由对方判断，这里只交单。 */
  submitProduction: (id: string, body: any = {}) => http.post(`/v1/art/plans/${id}/production/submit`, body, { timeout: 60000 }).then(r => r.data),
  /** A2A：读该方案最新生产工单（含容量、任务、成图、回执）。 */
  productionStatus: (id: string) => http.get(`/v1/art/plans/${id}/production`).then(r => r.data),
  /** A2A：按工单号读生产状态。 */
  productionByJob: (jobId: string) => http.get(`/v1/art/production/${jobId}`).then(r => r.data),
  /** A2A：制作单历史（只读账本）。 */
  productionJobs: (planId: string, limit = 10) => http.get('/v1/art/production/jobs', { params: { plan_id: planId, limit } }).then(r => r.data),
  /** A2A：取消最新生产工单。 */
  cancelProduction: (taskId: string) => http.post(`/v1/art/production/tasks/${taskId}/cancel`).then(r => r.data),
  pauseProduction: (taskId: string) => http.post(`/v1/art/production/tasks/${taskId}/pause`).then(r => r.data),
  resumeProduction: (taskId: string) => http.post(`/v1/art/production/tasks/${taskId}/resume`).then(r => r.data),
  retryProduction: (taskId: string) => http.post(`/v1/art/production/tasks/${taskId}/retry`, {}, { timeout: 60000 }).then(r => r.data),
  /** 漫画页序列（页条）：带 page 上下文的方案，按页序升序。 */
  listComics: (episode_id = '') => http.get('/v1/art/comics', { params: { episode_id } }).then(r => r.data),
  studioBox: (project_id: string, kind: 'single' | 'comic') => http.get('/v1/art/studio/box', { params: { project_id, kind } }).then(r => r.data),
  saveStudioBox: (body: any) => http.put('/v1/art/studio/box', body).then(r => r.data),
  listStudioBoxes: (kind: 'single' | 'comic') => http.get('/v1/art/studio/boxes', { params: { kind } }).then(r => r.data),
  /** 挂本页成图（漫画页）：传图落 uploads 并写进方案的 page.image。 */
  uploadPlanImage: (id: string, f: File) => { const fd = new FormData(); fd.append('file', f); return http.post(`/v1/art/plans/${id}/image`, fd).then(r => r.data) },
  /** 撤掉本页成图（文件仍留在 uploads）。 */
  deletePlanImage: (id: string) => http.delete(`/v1/art/plans/${id}/image`).then(r => r.data),
  /** 读本集漫画剧本（页/格分条）。 */
  getComicScript: (episode_id: string) => http.get('/v1/art/comic-script', { params: { episode_id } }).then(r => r.data),
  /** 存本集漫画剧本（整体覆盖）。 */
  saveComicScript: (body: any) => http.post('/v1/art/comic-script', body).then(r => r.data),
  /** 从本集大纲转成漫画剧本（冷启动）。 */
  comicScriptFromOutline: (body: any) => http.post('/v1/art/comic-script/from-outline', body).then(r => r.data),
  /** 拆格：一条剧本 = 一个方案（页序/格序/上一格链自动排好）。 */
  splitComicScript: (body: any) => http.post('/v1/art/comic-script/split', body).then(r => r.data),
  /** 收 L-Port 整页分镜回传（comic_page_diverge 的 panel_plan）→ 落成漫画剧本。 */
  importComicPlan: (body: any) => http.post('/v1/art/comic-plan/import', body).then(r => r.data),
  /** 读项目整页版面（页尺寸/框线/留白/每格矩形）。 */
  getComicLayout: (project_id: string) => http.get('/v1/art/comic-layout', { params: { project_id } }).then(r => r.data),
  /** 存项目整页版面（自动保存/锁定都走这里）。 */
  saveComicLayout: (body: any) => http.put('/v1/art/comic-layout', body).then(r => r.data),
  /** 锁定后的版面 → 当前集剧本：补格 + 写入 panel_id/aspect。 */
  applyComicLayout: (body: any) => http.post('/v1/art/comic-layout/apply', body).then(r => r.data),
}
