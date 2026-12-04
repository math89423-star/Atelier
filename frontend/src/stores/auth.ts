import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { http, setCsrfToken } from '../api/http'
import { withBase } from '../utils/base'

export type AuthUser = {
  id: string
  username: string
  role: 'admin' | 'member'
  disabled?: boolean
  must_change_password?: boolean
}

export const useAuthStore = defineStore('auth', () => {
  const user = ref<AuthUser | null>(null)
  const csrf = ref('')
  const loaded = ref(false)
  const loading = ref(false)

  const isAdmin = computed(() => user.value?.role === 'admin')
  const mustChangePassword = computed(() => Boolean(user.value?.must_change_password))

  function apply(payload: any) {
    const nextUser = payload?.user || null
    user.value = nextUser
    csrf.value = payload?.csrf_token || ''
    setCsrfToken(csrf.value)
  }

  function clear() {
    user.value = null
    csrf.value = ''
    setCsrfToken('')
  }

  async function fetchMe() {
    try {
      const r = await http.get('/v1/auth/me', { skipAuthRedirect: true } as any)
      apply(r.data?.data)
    } catch {
      clear()
    } finally {
      loaded.value = true
    }
  }

  async function login(username: string, password: string) {
    loading.value = true
    try {
      const r = await http.post('/v1/auth/login', { username, password })
      apply(r.data?.data)
      loaded.value = true
      return r.data?.data?.user as AuthUser
    } finally {
      loading.value = false
    }
  }

  async function register(code: string, username: string, password: string) {
    loading.value = true
    try {
      const r = await http.post('/v1/auth/register', { code, username, password })
      apply(r.data?.data)
      loaded.value = true
      return r.data?.data?.user as AuthUser
    } finally {
      loading.value = false
    }
  }

  async function logout() {
    try {
      await http.post('/v1/auth/logout')
    } catch {}
    clear()
    window.location.replace(withBase('/login'))
  }

  async function changePassword(currentPassword: string, newPassword: string) {
    const r = await http.post('/v1/auth/change-password', {
      current_password: currentPassword,
      new_password: newPassword,
    })
    apply(r.data?.data)
  }

  return {
    user, csrf, loaded, loading, isAdmin, mustChangePassword,
    apply, clear, fetchMe, login, register, logout, changePassword,
  }
})
