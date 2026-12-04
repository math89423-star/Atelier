import type { RouteLocationNormalizedLoaded } from 'vue-router'
import { useAppStore } from '../stores/app'
import { withBase } from './base'

const BRAND = 'Atelier'
const FALLBACK_ICON = withBase('/brand/atelier-favicon-32.png')
const FALLBACK_TOUCH_ICON = withBase('/brand/atelier-favicon-180.png')

/** 项目页、项目深链和 Agent 页都认当前项目；大厅/设置只认页面本身。 */
function projectFor(route: RouteLocationNormalizedLoaded) {
  const store = useAppStore()
  const routePid = String(route.params.pid || '').trim()
  const pid = routePid || (route.meta.projectScoped || route.path === '/agent' ? store.projectId : '')
  if (!pid) return null
  return ((store.projects || []) as any[]).find((p) => p.id === pid) || null
}

function pageLabel(route: RouteLocationNormalizedLoaded) {
  return String(route.meta.title || '工作台').trim() || '工作台'
}

function iconType(href: string) {
  const lower = href.toLowerCase().split('?')[0]
  if (lower.endsWith('.svg')) return 'image/svg+xml'
  if (lower.endsWith('.png')) return 'image/png'
  if (lower.endsWith('.jpg') || lower.endsWith('.jpeg')) return 'image/jpeg'
  if (lower.endsWith('.webp')) return 'image/webp'
  if (lower.endsWith('.ico')) return 'image/x-icon'
  return ''
}

function setFavicon(href: string) {
  const head = document.head
  let icon = head.querySelector<HTMLLinkElement>('link#app-favicon')
  if (!icon) {
    icon = document.createElement('link')
    icon.id = 'app-favicon'
    icon.rel = 'icon'
    head.appendChild(icon)
  }
  icon.type = iconType(href)
  icon.sizes = href === FALLBACK_ICON ? '32x32' : 'any'
  icon.href = href

  let touch = head.querySelector<HTMLLinkElement>('link#app-touch-icon')
  if (!touch) {
    touch = document.createElement('link')
    touch.id = 'app-touch-icon'
    touch.rel = 'apple-touch-icon'
    head.appendChild(touch)
  }
  touch.sizes = '180x180'
  touch.href = href === FALLBACK_ICON ? FALLBACK_TOUCH_ICON : href
}

/**
 * 浏览器标签页身份：项目名优先，图标优先用项目封面；没有封面时回退到 Atelier 品牌图标。
 * 不写死在路由 afterEach 里，项目异步加载、改名、切项目时也要跟着更新。
 */
export function syncPageIdentity(route: RouteLocationNormalizedLoaded) {
  const project = projectFor(route)
  const name = String(project?.name || '').trim()
  document.title = name ? `${name} · ${BRAND}` : `${pageLabel(route)} · ${BRAND}`

  const cover = String(project?.cover_url || '').trim()
  const icon = cover || FALLBACK_ICON
  setFavicon(icon)

  if (cover) {
    const probe = new Image()
    probe.onerror = () => {
      // 封面失效时不要让标签页挂着破图；回退品牌图标。
      if (document.querySelector<HTMLLinkElement>('link#app-favicon')?.getAttribute('href') === cover) {
        setFavicon(FALLBACK_ICON)
      }
    }
    probe.src = cover
  }
}
