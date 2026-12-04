import axios from 'axios'
import { withBase } from '../utils/base'

// baseURL 三种来源，优先级从高到低：
//   1. VITE_API_BASE（构建时注入，APK / 手机端用）
//   2. '/api'（默认，开发时走 Vite 代理 → 127.0.0.1:5001）
// APK 构建示例：
//   VITE_API_BASE=http://<局域网IP>:5001/api npm run build
const baseURL = (import.meta.env.VITE_API_BASE as string | undefined) || '/api'

let csrfToken = ''

export function setCsrfToken(token: string) {
  csrfToken = token || ''
}

export function getCsrfToken() {
  return csrfToken
}

export const http = axios.create({ baseURL, timeout: 15000, withCredentials: true })

http.interceptors.request.use((config) => {
  const method = String(config.method || 'get').toLowerCase()
  if (!['get', 'head', 'options'].includes(method) && csrfToken) {
    config.headers = config.headers || {}
    ;(config.headers as any)['X-CSRF-Token'] = csrfToken
  }
  return config
})

http.interceptors.response.use(
  (resp) => resp,
  (error) => {
    const status = error?.response?.status
    const body = error?.response?.data || {}
    const cfg = error?.config || {}
    const url = String(cfg.url || '')
    const skip = Boolean(cfg.skipAuthRedirect) || /\/auth\/(me|login|register|config)$/.test(url)
    if (status === 401 && !skip) {
      setCsrfToken('')
      const loginPath = withBase('/login')
      if (!window.location.pathname.startsWith(loginPath)) {
        const next = encodeURIComponent(window.location.pathname + window.location.search)
        window.location.replace(`${loginPath}?next=${next}`)
      }
    }
    if (status === 403 && body?.code === 4031) {
      const accountPath = withBase('/account')
      if (!window.location.pathname.startsWith(accountPath)) {
        window.location.replace(`${accountPath}?force=1`)
      }
    }
    return Promise.reject(error)
  },
)
