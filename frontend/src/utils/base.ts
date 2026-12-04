/** 部署在子路径（如 /atelier/）时，站内跳转必须带 base，否则会跳到宿主根路径。 */
export const APP_BASE = (import.meta.env.BASE_URL || '/').replace(/\/$/, '')

export function withBase(path: string): string {
  const raw = path || '/'
  const p = raw.startsWith('/') ? raw : `/${raw}`
  if (!APP_BASE) return p
  if (p === APP_BASE || p.startsWith(`${APP_BASE}/`)) return p
  return `${APP_BASE}${p}`
}
