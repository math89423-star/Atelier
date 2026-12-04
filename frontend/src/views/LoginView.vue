<template>
  <div class="auth-page">
    <div class="auth-aurora auth-aurora-a" />
    <div class="auth-aurora auth-aurora-b" />
    <div class="auth-card">
      <div class="auth-brand">
        <div class="auth-mark">A</div>
        <div>
          <div class="auth-logo">Atelier</div>
          <div class="auth-sub">ATL / 001 · 企画室</div>
        </div>
      </div>

      <div class="auth-copy">
        <h1>{{ mode === 'login' ? '回到工作台' : '接受邀请' }}</h1>
        <p>{{ mode === 'login' ? '登录后才能访问项目、Agent 与生成能力。' : '输入管理员发出的邀请码，建立你的账号。' }}</p>
      </div>

      <el-tabs v-model="mode" class="auth-tabs" stretch>
        <el-tab-pane label="登录" name="login" />
        <el-tab-pane label="邀请注册" name="register" />
      </el-tabs>

      <el-form v-if="mode === 'login'" class="auth-form" @submit.prevent="submitLogin">
        <el-form-item>
          <el-input v-model="username" size="large" placeholder="用户名" autocomplete="username" clearable />
        </el-form-item>
        <el-form-item>
          <el-input
            v-model="password" size="large" type="password" show-password
            placeholder="密码" autocomplete="current-password" @keyup.enter="submitLogin"
          />
        </el-form-item>
        <el-button class="auth-submit" type="primary" size="large" :loading="auth.loading" @click="submitLogin">
          进入 Atelier
        </el-button>
      </el-form>

      <el-form v-else class="auth-form" @submit.prevent="submitRegister">
        <el-form-item>
          <el-input v-model="inviteCode" size="large" placeholder="邀请码" autocomplete="off" />
        </el-form-item>
        <el-form-item>
          <el-input v-model="username" size="large" placeholder="用户名（3-32 位）" autocomplete="username" />
        </el-form-item>
        <el-form-item>
          <el-input
            v-model="password" size="large" type="password" show-password
            placeholder="密码（至少 8 位）" autocomplete="new-password"
          />
        </el-form-item>
        <el-button class="auth-submit" type="primary" size="large" :loading="auth.loading" @click="submitRegister">
          创建账号并进入
        </el-button>
      </el-form>

      <div class="auth-foot">
        <span>Atelier 只对接邀请账号；未登录请求会被 API 直接拒绝。</span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '../stores/auth'
import { withBase } from '../utils/base'

const auth = useAuthStore()
const route = useRoute()
const mode = ref<'login' | 'register'>('login')
const username = ref('')
const password = ref('')
const inviteCode = ref('')

function destination() {
  const raw = String(route.query.next || '/lobby')
  return raw.startsWith('/') && !raw.startsWith('//') ? raw : '/lobby'
}

function afterLogin() {
  const next = auth.mustChangePassword ? '/account?force=1' : destination()
  // 整页跳转让 App 在已登录 Cookie 下重新初始化项目与健康状态。
  window.location.replace(withBase(next))
}

async function submitLogin() {
  if (!username.value.trim() || !password.value) {
    ElMessage.warning('请输入用户名和密码')
    return
  }
  try {
    await auth.login(username.value.trim(), password.value)
    afterLogin()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.msg || '登录失败')
  }
}

async function submitRegister() {
  if (!inviteCode.value.trim() || !username.value.trim() || !password.value) {
    ElMessage.warning('邀请码、用户名和密码都要填')
    return
  }
  try {
    await auth.register(inviteCode.value.trim(), username.value.trim(), password.value)
    ElMessage.success('账号已创建')
    afterLogin()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.msg || '注册失败')
  }
}
</script>

<style scoped>
.auth-page {
  min-height: 100vh;
  display: grid;
  place-items: center;
  padding: 28px;
  box-sizing: border-box;
  background:
    radial-gradient(1200px 700px at 18% 10%, rgba(255, 95, 159, 0.16), transparent 60%),
    radial-gradient(900px 620px at 84% 88%, rgba(93, 216, 255, 0.12), transparent 58%),
    #070a10;
  position: relative;
  overflow: hidden;
}
.auth-aurora {
  position: absolute;
  border-radius: 999px;
  filter: blur(70px);
  opacity: 0.42;
  pointer-events: none;
}
.auth-aurora-a { width: 380px; height: 380px; left: -120px; top: -80px; background: #ff5f9f; }
.auth-aurora-b { width: 420px; height: 420px; right: -150px; bottom: -120px; background: #5dd8ff; opacity: 0.2; }
.auth-card {
  width: min(440px, 100%);
  position: relative;
  z-index: 1;
  padding: 30px 30px 22px;
  border-radius: 22px;
  border: 1px solid rgba(255, 255, 255, 0.11);
  background: linear-gradient(180deg, rgba(18, 24, 36, 0.94), rgba(10, 14, 22, 0.97));
  box-shadow: 0 30px 90px -36px rgba(0, 0, 0, 0.9), inset 0 1px 0 rgba(255, 255, 255, 0.06);
  backdrop-filter: blur(16px);
}
.auth-brand { display: flex; align-items: center; gap: 12px; }
.auth-mark {
  width: 42px; height: 42px; border-radius: 12px; display: grid; place-items: center;
  color: #fff; font-weight: 800; font-size: 18px;
  background: linear-gradient(135deg, #ff77ad 0%, #ff5f9f 52%, #5dd8ff 132%);
  box-shadow: 0 12px 28px -14px rgba(255, 95, 159, 0.9);
}
.auth-logo { color: #fff; font-weight: 750; letter-spacing: 0.04em; }
.auth-sub { color: rgba(255, 255, 255, 0.38); font-size: 11px; margin-top: 2px; letter-spacing: 0.12em; }
.auth-copy { margin: 26px 0 14px; }
.auth-copy h1 { margin: 0; color: #fff; font-size: 24px; letter-spacing: 0.02em; }
.auth-copy p { margin: 8px 0 0; color: rgba(255, 255, 255, 0.48); font-size: 12.5px; line-height: 1.7; }
.auth-tabs { margin-bottom: 10px; }
.auth-form { margin-top: 4px; }
.auth-submit { width: 100%; margin-top: 4px; }
.auth-foot {
  margin-top: 18px; padding-top: 14px; border-top: 1px solid rgba(255, 255, 255, 0.07);
  color: rgba(255, 255, 255, 0.32); font-size: 11px; line-height: 1.6;
}
:deep(.el-tabs__item) { color: rgba(255, 255, 255, 0.55); }
:deep(.el-tabs__item.is-active) { color: #ff8ab8; }
:deep(.el-tabs__active-bar) { background: #ff5f9f; }
:deep(.el-tabs__nav-wrap::after) { background: rgba(255, 255, 255, 0.07); }
/* 全局 atelier.css 里有 `html body .el-input__wrapper.is-focus`（浅色纸底 + 紫边），
   权重高于 scoped 的 :deep(.el-input__wrapper)，会让登录框一聚焦就变白底、白字不可见。
   这里用 .auth-form 前缀把权重提到 (0,4,0) 以上，聚焦/悬停/自动填充都按深色处理。 */
.auth-form :deep(.el-input__wrapper),
.auth-form :deep(.el-input__wrapper:hover) {
  background: rgba(255, 255, 255, 0.045);
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.09);
}
.auth-form :deep(.el-input__wrapper.is-focus) {
  background: rgba(255, 255, 255, 0.07);
  box-shadow: inset 0 0 0 1px rgba(255, 138, 184, 0.62);
}
.auth-form :deep(.el-input__inner) {
  color: #fff;
  -webkit-text-fill-color: #fff;
  caret-color: #fff;
}
.auth-form :deep(.el-input__inner::placeholder) { color: rgba(255, 255, 255, 0.3); }
.auth-form :deep(.el-input__inner:-webkit-autofill),
.auth-form :deep(.el-input__inner:-webkit-autofill:hover),
.auth-form :deep(.el-input__inner:-webkit-autofill:focus) {
  -webkit-box-shadow: 0 0 0 1000px #111722 inset;
  -webkit-text-fill-color: #fff;
  caret-color: #fff;
  transition: background-color 9999s ease-in-out 0s;
}
.auth-form :deep(.el-input__suffix-inner .el-icon) { color: rgba(255, 255, 255, 0.45); }
</style>
