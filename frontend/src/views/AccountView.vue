<template>
  <div class="account-page">
    <div class="account-head">
      <div>
        <div class="eyebrow">ATL / ACCOUNT</div>
        <h1>账号与成员</h1>
        <p>登录态、密码与多用户权限都在这里管理。成员不能使用 Agent、工具与全局设置。</p>
      </div>
      <div class="head-actions">
        <el-button plain @click="router.push('/lobby')">返回工作台</el-button>
        <el-button plain @click="auth.logout()">退出登录</el-button>
      </div>
    </div>

    <el-alert
      v-if="auth.mustChangePassword"
      class="force-tip" type="warning" :closable="false" show-icon
      title="首次登录必须先修改初始密码"
      description="改密前其他 API 会被后端拒绝；改完会留在当前页。"
    />

    <div class="account-grid">
      <el-card class="panel" shadow="never">
        <template #header><div class="panel-title">当前账号</div></template>
        <div class="profile-row">
          <div class="avatar">{{ (auth.user?.username || '?').slice(0, 1).toUpperCase() }}</div>
          <div>
            <div class="profile-name">{{ auth.user?.username }}</div>
            <div class="profile-meta">
              <el-tag size="small" :type="auth.isAdmin ? 'danger' : 'info'" effect="dark">
                {{ auth.isAdmin ? '管理员' : '成员' }}
              </el-tag>
              <span>{{ auth.user?.id }}</span>
            </div>
          </div>
        </div>
        <div class="hint">
          管理员可使用 Agent、安装技能、修改模型与密钥；成员只能访问自己被授权的项目。
        </div>
      </el-card>

      <el-card class="panel" shadow="never">
        <template #header><div class="panel-title">修改密码</div></template>
        <el-form label-position="top" @submit.prevent="changePassword">
          <el-form-item label="当前密码">
            <el-input v-model="pwd.current" type="password" show-password autocomplete="current-password" />
          </el-form-item>
          <el-form-item label="新密码（至少 8 位）">
            <el-input v-model="pwd.next" type="password" show-password autocomplete="new-password" />
          </el-form-item>
          <el-form-item label="再输一次">
            <el-input v-model="pwd.confirm" type="password" show-password autocomplete="new-password" @keyup.enter="changePassword" />
          </el-form-item>
          <el-button type="primary" :loading="pwd.loading" @click="changePassword">保存新密码</el-button>
        </el-form>
      </el-card>
    </div>

    <template v-if="auth.isAdmin">
      <el-card class="panel members" shadow="never">
        <template #header>
          <div class="panel-head">
            <div class="panel-title">成员账号</div>
            <div class="panel-actions">
              <el-button size="small" @click="loadInvites">刷新邀请</el-button>
              <el-button size="small" type="primary" @click="createInvite">生成邀请码</el-button>
            </div>
          </div>
        </template>

        <div class="invite-strip" v-if="invites.length">
          <div v-for="inv in invites.slice(0, 5)" :key="inv.created_at" class="invite-row">
            <code>{{ inv.code || '（已隐藏，生成时复制）' }}</code>
            <span>{{ inv.role === 'admin' ? '管理员' : '成员' }} · {{ inv.used ? '已使用' : (inv.expired ? '已过期' : '未使用') }}</span>
            <el-button v-if="inv.code" link type="primary" @click="copy(inv.code)">复制</el-button>
          </div>
        </div>

        <div class="table-scroll">
          <el-table :data="users" size="small" class="user-table">
            <el-table-column prop="username" label="用户名" min-width="140" />
            <el-table-column label="角色" width="110">
              <template #default="{ row }">
                <el-tag size="small" :type="row.role === 'admin' ? 'danger' : 'info'">
                  {{ row.role === 'admin' ? '管理员' : '成员' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="状态" width="90">
              <template #default="{ row }">
                <span :class="row.disabled ? 'state-off' : 'state-on'">{{ row.disabled ? '停用' : '正常' }}</span>
              </template>
            </el-table-column>
            <el-table-column label="操作" min-width="260">
              <template #default="{ row }">
                <el-button link type="primary" @click="toggleUser(row)">{{ row.disabled ? '启用' : '停用' }}</el-button>
                <el-button link type="primary" @click="resetPassword(row)">重置密码</el-button>
                <el-button v-if="row.id !== auth.user?.id" link type="danger" @click="removeUser(row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
        </div>

        <div class="create-user">
          <div class="create-title">直接创建账号</div>
          <el-input v-model="newUser.username" placeholder="用户名" class="create-input" />
          <el-input v-model="newUser.password" placeholder="初始密码（≥8位）" class="create-input" show-password />
          <el-select v-model="newUser.role" class="create-role">
            <el-option label="成员" value="member" />
            <el-option label="管理员" value="admin" />
          </el-select>
          <el-button type="primary" :loading="newUser.loading" @click="createUser">创建</el-button>
        </div>
      </el-card>
    </template>
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { http } from '../api/http'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

const users = ref<any[]>([])
const invites = ref<any[]>([])
const pwd = reactive({ current: '', next: '', confirm: '', loading: false })
const newUser = reactive({ username: '', password: '', role: 'member', loading: false })

async function loadUsers() {
  if (!auth.isAdmin) return
  try {
    const r = await http.get('/v1/auth/users')
    users.value = r.data?.data?.users || []
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.msg || '用户列表加载失败')
  }
}

async function loadInvites() {
  if (!auth.isAdmin) return
  try {
    const r = await http.get('/v1/auth/invites')
    invites.value = r.data?.data?.invites || []
  } catch {}
}

async function changePassword() {
  if (!pwd.current || !pwd.next) return ElMessage.warning('请填写当前密码与新密码')
  if (pwd.next.length < 8) return ElMessage.warning('新密码至少 8 位')
  if (pwd.next !== pwd.confirm) return ElMessage.warning('两次输入的新密码不一致')
  pwd.loading = true
  try {
    await auth.changePassword(pwd.current, pwd.next)
    pwd.current = pwd.next = pwd.confirm = ''
    ElMessage.success('密码已更新')
    if (route.query.force) await router.replace('/lobby')
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.msg || '改密失败')
  } finally {
    pwd.loading = false
  }
}

async function createUser() {
  if (!newUser.username.trim() || !newUser.password) return ElMessage.warning('用户名与初始密码都要填')
  newUser.loading = true
  try {
    await http.post('/v1/auth/users', {
      username: newUser.username.trim(),
      password: newUser.password,
      role: newUser.role,
      must_change_password: true,
    })
    ElMessage.success('账号已创建，首次登录会要求改密')
    newUser.username = newUser.password = ''
    await loadUsers()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.msg || '创建失败')
  } finally {
    newUser.loading = false
  }
}

async function toggleUser(row: any) {
  try {
    await http.patch(`/v1/auth/users/${row.id}`, { disabled: !row.disabled })
    await loadUsers()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.msg || '操作失败')
  }
}

async function resetPassword(row: any) {
  try {
    const { value } = await ElMessageBox.prompt(`为 ${row.username} 设置新密码（至少 8 位）`, '重置密码', {
      inputType: 'password', inputPlaceholder: '新密码',
      inputValidator: (v: string) => (v && v.length >= 8) || '至少 8 位',
    })
    await http.patch(`/v1/auth/users/${row.id}`, { password: value })
    ElMessage.success('密码已重置，该用户所有会话已失效')
  } catch (e: any) {
    if (e !== 'cancel' && e !== 'close') ElMessage.error(e?.response?.data?.msg || '重置失败')
  }
}

async function removeUser(row: any) {
  try {
    await ElMessageBox.confirm(`删除账号 ${row.username}？该用户的所有会话会立即失效。`, '删除账号', { type: 'warning' })
    await http.delete(`/v1/auth/users/${row.id}`)
    await loadUsers()
  } catch (e: any) {
    if (e !== 'cancel' && e !== 'close') ElMessage.error(e?.response?.data?.msg || '删除失败')
  }
}

async function createInvite() {
  try {
    const r = await http.post('/v1/auth/invites', { role: 'member', ttl_hours: 72 })
    const code = r.data?.data?.code
    if (code) {
      await copy(code)
      ElMessage.success('邀请码已复制，72 小时内有效')
    }
    await loadInvites()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.msg || '生成失败')
  }
}

async function copy(text: string) {
  try {
    await navigator.clipboard.writeText(text)
  } catch {
    ElMessage.info(text)
  }
}

onMounted(async () => {
  if (!auth.loaded) await auth.fetchMe()
  await Promise.all([loadUsers(), loadInvites()])
})
</script>

<style scoped>
.account-page {
  height: 100%;
  overflow: auto;
  padding: 28px 30px 60px;
  box-sizing: border-box;
  color: var(--suli-text, #e9edf5);
  background: radial-gradient(900px 500px at 82% 0%, rgba(255, 95, 159, 0.08), transparent 60%), #080b12;
}
.account-head { display: flex; justify-content: space-between; gap: 20px; align-items: flex-start; max-width: 1180px; margin: 0 auto 20px; }
.eyebrow { color: #ff7dae; font-size: 10px; letter-spacing: 0.2em; font-weight: 700; }
.account-head h1 { margin: 6px 0 5px; font-size: 24px; color: #fff; }
.account-head p { margin: 0; color: rgba(255, 255, 255, 0.44); font-size: 12.5px; line-height: 1.7; }
.head-actions { display: flex; gap: 8px; }
.force-tip { max-width: 1180px; margin: 0 auto 18px; }
.account-grid { max-width: 1180px; margin: 0 auto; display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 16px; }
.panel { background: rgba(15, 20, 31, 0.82); border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 14px; }
.members { max-width: 1180px; margin: 16px auto 0; }
.panel-title { color: #fff; font-weight: 650; font-size: 14px; }
.panel-head { display: flex; justify-content: space-between; align-items: center; gap: 12px; }
.panel-actions { display: flex; gap: 8px; }
.profile-row { display: flex; align-items: center; gap: 14px; }
.avatar { width: 46px; height: 46px; border-radius: 13px; display: grid; place-items: center; font-weight: 800; color: #fff; background: linear-gradient(135deg, #ff77ad, #5dd8ff); }
.profile-name { font-size: 18px; font-weight: 700; color: #fff; }
.profile-meta { margin-top: 5px; display: flex; align-items: center; gap: 9px; color: rgba(255, 255, 255, 0.35); font-size: 11px; }
.hint { margin-top: 16px; color: rgba(255, 255, 255, 0.4); font-size: 12px; line-height: 1.7; }
.invite-strip { margin-bottom: 12px; display: grid; gap: 6px; }
.invite-row { display: flex; align-items: center; gap: 10px; padding: 8px 10px; border-radius: 8px; background: rgba(255, 255, 255, 0.035); font-size: 12px; color: rgba(255, 255, 255, 0.55); }
.invite-row code { color: #ff9ac2; font-size: 12px; }
.table-scroll { max-width: 100%; overflow-x: auto; -webkit-overflow-scrolling: touch; }
.user-table { --el-table-bg-color: transparent; --el-table-tr-bg-color: transparent; --el-table-header-bg-color: rgba(255, 255, 255, 0.03); --el-table-border-color: rgba(255, 255, 255, 0.07); --el-table-text-color: rgba(255, 255, 255, 0.72); --el-table-header-text-color: rgba(255, 255, 255, 0.42); }
.account-page :deep(.el-card) { --el-card-bg-color: transparent; }
.account-page :deep(.el-card__header) { border-bottom-color: rgba(255, 255, 255, 0.08); }
.account-page :deep(.el-input__wrapper),
.account-page :deep(.el-select__wrapper) { background: rgba(255, 255, 255, 0.06); box-shadow: 0 0 0 1px rgba(255, 255, 255, 0.12) inset; }
.account-page :deep(.el-select__wrapper.is-focused) { background: rgba(255, 255, 255, 0.09); box-shadow: 0 0 0 1px rgba(255, 125, 174, 0.6) inset; }
.account-page :deep(.el-select__selected-item),
.account-page :deep(.el-select__placeholder.is-transparent) { color: #fff; }
.account-page :deep(.el-select__caret) { color: rgba(255, 255, 255, 0.45); }
.account-page :deep(.el-input__wrapper.is-focus) { background: rgba(255, 255, 255, 0.09); box-shadow: 0 0 0 1px rgba(255, 125, 174, 0.6) inset; }
.account-page :deep(.el-input__inner) { color: #fff; -webkit-text-fill-color: #fff; caret-color: #fff; }
.account-page :deep(.el-input__inner::placeholder) { color: rgba(255, 255, 255, 0.32); }
.account-page :deep(.el-input__suffix .el-icon) { color: rgba(255, 255, 255, 0.45); }
.account-page .head-actions :deep(.el-button),
.account-page :deep(.el-card__header .el-button:not(.el-button--primary)) { background: rgba(255, 255, 255, 0.07); border-color: rgba(255, 255, 255, 0.14); color: #fff; }
.account-page .head-actions :deep(.el-button:hover),
.account-page :deep(.el-card__header .el-button:not(.el-button--primary):hover) { background: rgba(255, 255, 255, 0.12); border-color: rgba(255, 255, 255, 0.22); color: #fff; }
.state-on { color: #7ee2a8; }
.state-off { color: #ff8b8b; }
.create-user { margin-top: 16px; display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
.create-title { width: 100%; color: rgba(255, 255, 255, 0.55); font-size: 12px; }
.create-input { width: 220px; }
.create-role { width: 110px; }
@media (max-width: 860px) {
  .account-grid { grid-template-columns: 1fr; }
  .account-page { padding: 18px clamp(12px, 3.4vw, 16px) calc(50px + env(safe-area-inset-bottom)); }
  .account-head { flex-direction: column; }
  .head-actions { width: 100%; flex-wrap: wrap; }
  .head-actions .el-button { flex: 1 1 auto; margin-left: 0; }
  .panel-head { flex-wrap: wrap; }
  .panel-actions { width: 100%; flex-wrap: wrap; }
  .panel-actions .el-button { flex: 1 1 auto; margin-left: 0; }
  .invite-row { flex-wrap: wrap; row-gap: 4px; }
  .create-input { width: 100%; flex: 1 1 140px; }
  .create-role { flex: 0 0 110px; }
  .create-user .el-button { flex: 1 1 auto; }
  .account-page :deep(.el-card__header) { padding: 12px; }
  .account-page :deep(.el-card__body) { padding: 14px 12px; }
  .user-table { min-width: 560px; }
}
</style>
