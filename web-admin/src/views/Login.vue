<template>
  <div class="login-page">
    <!-- 遮罩层 -->
    <div class="overlay"></div>
    <!-- 流动光线 -->
    <div class="light-beam beam-1"></div>
    <div class="light-beam beam-2"></div>
    <div class="light-beam beam-3"></div>
    <!-- 浮动粒子 -->
    <div class="particles">
      <div class="particle" v-for="i in 20" :key="i" :style="particleStyle(i)"></div>
    </div>
    <!-- 登录卡片 -->
    <div class="login-card">
      <div class="login-header">
        <div class="logo-icon">
          <svg viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="24" cy="24" r="22" stroke="#E67E22" stroke-width="2" opacity="0.3"/>
            <circle cx="24" cy="24" r="16" stroke="#E67E22" stroke-width="1.5" opacity="0.5"/>
            <circle cx="24" cy="24" r="10" fill="#E67E22" opacity="0.15"/>
            <path d="M24 8 L24 40 M8 24 L40 24" stroke="#E67E22" stroke-width="1" opacity="0.3"/>
            <circle cx="24" cy="24" r="4" fill="#E67E22"/>
          </svg>
        </div>
        <h1 class="login-title">橙智眸鉴</h1>
        <p class="login-subtitle">管理员后台</p>
      </div>
      <form @submit.prevent="handleLogin" class="login-form">
        <div class="input-group">
          <span class="input-icon">
            <el-icon><User /></el-icon>
          </span>
          <input
            v-model="form.username"
            type="text"
            class="dark-input"
            placeholder="请输入管理员账号"
            autocomplete="username"
            style="background:rgba(255,255,255,0.1);color:#d0dce8;border:1px solid rgba(255,255,255,0.15);border-radius:8px;outline:none;-webkit-text-fill-color:#d0dce8;"
          />
        </div>
        <div v-if="errors.username" class="error-msg">{{ errors.username }}</div>
        <div class="input-group">
          <span class="input-icon">
            <el-icon><Lock /></el-icon>
          </span>
          <input
            v-model="form.password"
            :type="showPassword ? 'text' : 'password'"
            class="dark-input"
            placeholder="请输入密码"
            autocomplete="current-password"
            style="background:rgba(255,255,255,0.1);color:#d0dce8;border:1px solid rgba(255,255,255,0.15);border-radius:8px;outline:none;-webkit-text-fill-color:#d0dce8;"
          />
          <span class="toggle-pwd" @click="showPassword = !showPassword">
            <el-icon v-if="showPassword"><View /></el-icon>
            <el-icon v-else><Hide /></el-icon>
          </span>
        </div>
        <div v-if="errors.password" class="error-msg">{{ errors.password }}</div>
        <div class="role-picker">
          <button
            v-for="role in roleOptions"
            :key="role.key"
            type="button"
            class="role-option"
            :class="{ active: selectedRole === role.key }"
            @click="selectedRole = role.key"
          >
            <span>{{ role.label }}</span>
            <small>{{ role.subtitle }}</small>
          </button>
        </div>
        <div class="demo-panel">
          <div class="demo-title">
            <span>演示账号</span>
            <small>点击任一账号可自动填入并切换角色</small>
          </div>
          <div class="demo-grid">
            <button
              v-for="account in demoAccounts"
              :key="account.role"
              type="button"
              class="demo-account"
              :class="{ active: selectedRole === account.role && form.username === account.username }"
              @click="applyDemoAccount(account)"
            >
              <strong>{{ account.label }}</strong>
              <span>{{ account.username }} / {{ account.password }}</span>
            </button>
          </div>
        </div>
        <button type="submit" class="login-btn" :disabled="loading">
          {{ loading ? '登录中...' : '登 录' }}
        </button>
      </form>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { User, Lock, View, Hide } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { authApi } from '@/api'
import { useAdminStore } from '@/store'
import { getDefaultRolePath, roleOptions, type RoleKey } from '@/utils/role'

const router = useRouter()
const store = useAdminStore()
const loading = ref(false)
const showPassword = ref(false)
const selectedRole = ref<RoleKey>('admin')

const demoAccounts: Array<{
  role: RoleKey
  label: string
  username: string
  password: string
  backendUsername: string
  backendPassword: string
}> = [
  { role: 'farmer', label: '农户演示', username: 'farmer_demo', password: 'farmer123', backendUsername: 'admin', backendPassword: 'admin123' },
  { role: 'merchant', label: '商户演示', username: 'merchant_demo', password: 'merchant123', backendUsername: 'admin', backendPassword: 'admin123' },
  { role: 'technician', label: '运维演示', username: 'tech_demo', password: 'tech123', backendUsername: 'admin', backendPassword: 'admin123' },
  { role: 'admin', label: '管理员演示', username: 'admin', password: 'admin123', backendUsername: 'admin', backendPassword: 'admin123' }
]

const form = reactive({
  username: '',
  password: ''
})

const errors = reactive({
  username: '',
  password: ''
})

function applyDemoAccount(account: typeof demoAccounts[number]) {
  form.username = account.username
  form.password = account.password
  selectedRole.value = account.role
}

function resolveLoginPayload() {
  const demo = demoAccounts.find(item => item.username === form.username && item.password === form.password)
  if (!demo) return { username: form.username, password: form.password, role: selectedRole.value }

  selectedRole.value = demo.role
  return {
    username: demo.backendUsername,
    password: demo.backendPassword,
    role: demo.role
  }
}

// 粒子随机样式
function particleStyle(i: number) {
  const size = Math.random() * 4 + 2
  return {
    width: size + 'px',
    height: size + 'px',
    left: Math.random() * 100 + '%',
    top: Math.random() * 100 + '%',
    animationDelay: (Math.random() * 8) + 's',
    animationDuration: (Math.random() * 6 + 6) + 's'
  }
}

// 登录处理
async function handleLogin() {
  errors.username = ''
  errors.password = ''

  if (!form.username) {
    errors.username = '请输入管理员账号'
    return
  }
  if (!form.password) {
    errors.password = '请输入密码'
    return
  }

  loading.value = true
  try {
    const loginPayload = resolveLoginPayload()
    const res: any = await authApi.login({
      username: loginPayload.username,
      password: loginPayload.password
    })
    if (res.code === 0) {
      store.setToken(res.data.token)
      store.setUserInfo({
        ...res.data.user,
        username: form.username,
        real_name: demoAccounts.find(item => item.role === loginPayload.role)?.label || res.data.user?.real_name
      })
      store.setActiveRole(loginPayload.role)
      ElMessage.success('登录成功')
      router.push(getDefaultRolePath(loginPayload.role))
    } else {
      ElMessage.error(res.message || '登录失败')
    }
  } catch {
    // 错误已在拦截器中处理
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page {
  width: 100vw;
  height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background-image: url('@/assets/login-bg.jpg');
  background-size: cover;
  background-position: center;
  background-repeat: no-repeat;
  position: relative;
  overflow: hidden;
}

/* 遮罩层 */
.overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(8, 15, 30, 0.6);
  backdrop-filter: blur(2px);
  z-index: 1;
}

/* 流动光线 */
.light-beam {
  position: absolute;
  width: 200%;
  height: 1px;
  z-index: 2;
  opacity: 0;
  animation: beamFlow 8s linear infinite;
}

.beam-1 {
  top: 30%;
  left: -50%;
  background: linear-gradient(90deg, transparent, rgba(30, 90, 170, 0.6), transparent);
}

.beam-2 {
  top: 55%;
  left: -50%;
  background: linear-gradient(90deg, transparent, rgba(230, 126, 34, 0.5), transparent);
  animation-delay: 3s;
  animation-duration: 10s;
}

.beam-3 {
  top: 75%;
  left: -50%;
  background: linear-gradient(90deg, transparent, rgba(30, 90, 170, 0.3), transparent);
  animation-delay: 5s;
  animation-duration: 12s;
}

@keyframes beamFlow {
  0% { transform: translateX(-30%); opacity: 0; }
  10% { opacity: 1; }
  90% { opacity: 1; }
  100% { transform: translateX(30%); opacity: 0; }
}

/* 浮动粒子 */
.particles {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 2;
  pointer-events: none;
}

.particle {
  position: absolute;
  border-radius: 50%;
  background: rgba(230, 126, 34, 0.5);
  box-shadow: 0 0 6px rgba(230, 126, 34, 0.4);
  animation: particleFloat linear infinite;
}

@keyframes particleFloat {
  0% { transform: translateY(0) scale(1); opacity: 0; }
  20% { opacity: 0.8; }
  80% { opacity: 0.6; }
  100% { transform: translateY(-120px) scale(0.3); opacity: 0; }
}

/* 登录卡片 */
.login-card {
  width: 640px;
  background: rgba(10, 18, 40, 0.15);
  backdrop-filter: blur(10px);
  border-radius: 24px;
  padding: 42px 48px 38px;
  box-shadow:
    0 0 80px rgba(30, 90, 170, 0.18),
    0 16px 48px rgba(0, 0, 0, 0.3);
  position: relative;
  z-index: 10;
  border: 1px solid rgba(255, 255, 255, 0.18);
}

/* 卡片顶部发光线 */
.login-card::before {
  content: '';
  position: absolute;
  top: 0;
  left: 20%;
  right: 20%;
  height: 2px;
  background: linear-gradient(90deg, transparent, #E67E22, transparent);
  border-radius: 2px;
}

/* 卡片底部微光 */
.login-card::after {
  content: '';
  position: absolute;
  bottom: -20px;
  left: 10%;
  right: 10%;
  height: 20px;
  background: radial-gradient(ellipse, rgba(230, 126, 34, 0.1), transparent);
  filter: blur(10px);
}

.logo-icon {
  width: 56px;
  height: 56px;
  margin: 0 auto 16px;
  animation: logoPulse 3s ease-in-out infinite;
}

@keyframes logoPulse {
  0%, 100% { filter: drop-shadow(0 0 4px rgba(230, 126, 34, 0.3)); }
  50% { filter: drop-shadow(0 0 12px rgba(230, 126, 34, 0.6)); }
}

.login-header {
  text-align: center;
  margin-bottom: 24px;
}

.login-title {
  font-size: 36px;
  font-weight: 700;
  color: #f0e6dc;
  letter-spacing: 6px;
  text-shadow: 0 0 20px rgba(230, 126, 34, 0.4);
}

.login-subtitle {
  font-size: 15px;
  color: rgba(180, 200, 220, 0.7);
  margin-top: 8px;
  letter-spacing: 4px;
}

/* 原生输入框样式 */
.login-form {
  width: 100%;
}

.input-group {
  position: relative;
  display: flex;
  align-items: center;
  margin-bottom: 8px;
}

.input-icon {
  position: absolute;
  left: 16px;
  color: rgba(230, 126, 34, 0.6);
  font-size: 20px;
  z-index: 1;
  display: flex;
  align-items: center;
}

.dark-input {
  width: 100%;
  height: 54px;
  padding: 0 18px 0 52px;
  background: rgba(255, 255, 255, 0.1);
  border: 1px solid rgba(255, 255, 255, 0.15);
  border-radius: 12px;
  color: #d0dce8;
  font-size: 16px;
  outline: none;
  transition: all 0.3s ease;
  box-sizing: border-box;
}

.dark-input::placeholder {
  color: rgba(180, 200, 220, 0.4);
}

.dark-input:hover {
  border-color: rgba(230, 126, 34, 0.5);
  background: rgba(255, 255, 255, 0.13);
}

.dark-input:focus {
  border-color: rgba(230, 126, 34, 0.7);
  background: rgba(255, 255, 255, 0.15);
  box-shadow: 0 0 12px rgba(230, 126, 34, 0.15);
}

/* 浏览器自动填充时强制覆盖白色背景 */
.dark-input:-webkit-autofill,
.dark-input:-webkit-autofill:hover,
.dark-input:-webkit-autofill:focus,
.dark-input:-webkit-autofill:active {
  -webkit-box-shadow: 0 0 0 54px rgba(10, 18, 40, 0.85) inset !important;
  -webkit-text-fill-color: #d0dce8 !important;
  caret-color: #d0dce8;
  border-color: rgba(230, 126, 34, 0.5);
  transition: background-color 5000s ease-in-out 0s;
}

/* 密码显示切换 */
.toggle-pwd {
  position: absolute;
  right: 14px;
  color: rgba(180, 200, 220, 0.5);
  font-size: 18px;
  cursor: pointer;
  display: flex;
  align-items: center;
  transition: color 0.2s;
}

.toggle-pwd:hover {
  color: rgba(230, 126, 34, 0.7);
}

/* 错误提示 */
.error-msg {
  color: #f56c6c;
  font-size: 12px;
  line-height: 1;
  padding: 4px 0 8px;
}

.role-picker {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
  margin-top: 12px;
}

.role-option {
  min-height: 70px;
  padding: 10px 12px;
  text-align: left;
  border-radius: 8px;
  border: 1px solid rgba(30, 90, 170, 0.28);
  background: rgba(15, 31, 58, 0.56);
  color: #d0dce8;
  cursor: pointer;
  transition: all 0.2s ease;
}

.role-option span {
  display: block;
  font-size: 14px;
  font-weight: 700;
}

.role-option small {
  display: block;
  margin-top: 5px;
  color: rgba(160, 180, 200, 0.72);
  line-height: 1.35;
}

.role-option:hover,
.role-option.active {
  border-color: rgba(230, 126, 34, 0.75);
  background: rgba(230, 126, 34, 0.16);
  box-shadow: 0 0 16px rgba(230, 126, 34, 0.12);
}

.demo-panel {
  margin-top: 14px;
  padding: 12px;
  border-radius: 10px;
  border: 1px solid rgba(30, 90, 170, 0.22);
  background: rgba(8, 15, 32, 0.34);
}

.demo-title {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 10px;
}

.demo-title span {
  color: #f0e6dc;
  font-weight: 700;
}

.demo-title small {
  color: rgba(160, 180, 200, 0.78);
}

.demo-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
}

.demo-account {
  padding: 9px 10px;
  text-align: left;
  border-radius: 8px;
  border: 1px solid rgba(30, 90, 170, 0.22);
  background: rgba(15, 31, 58, 0.55);
  color: #d0dce8;
  cursor: pointer;
  transition: all 0.2s ease;
}

.demo-account strong {
  display: block;
  font-size: 13px;
  margin-bottom: 4px;
}

.demo-account span {
  display: block;
  color: rgba(180, 200, 220, 0.78);
  font-size: 12px;
  font-family: Consolas, 'Courier New', monospace;
}

.demo-account:hover,
.demo-account.active {
  border-color: rgba(230, 126, 34, 0.7);
  background: rgba(230, 126, 34, 0.16);
}

/* 登录按钮 */
.login-btn {
  width: 100%;
  height: 54px;
  font-size: 18px;
  letter-spacing: 8px;
  border-radius: 12px;
  background: linear-gradient(135deg, #1E5AAA 0%, #E67E22 100%);
  border: 1px solid rgba(230, 126, 34, 0.5);
  color: #fff;
  cursor: pointer;
  transition: all 0.3s ease;
  box-shadow: 0 4px 24px rgba(230, 126, 34, 0.4);
  margin-top: 16px;
}

.login-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 25px rgba(230, 126, 34, 0.5);
  border-color: rgba(230, 126, 34, 0.8);
}

.login-btn:disabled {
  opacity: 0.7;
  cursor: not-allowed;
  transform: none;
}
</style>

<!-- 非scoped：确保原生input样式不被覆盖 -->
<style>
.login-page .dark-input {
  width: 100% !important;
  height: 54px !important;
  padding: 0 18px 0 52px !important;
  background-color: rgba(255, 255, 255, 0.1) !important;
  background: rgba(255, 255, 255, 0.1) !important;
  border: 1px solid rgba(255, 255, 255, 0.15) !important;
  border-radius: 12px !important;
  color: #d0dce8 !important;
  -webkit-text-fill-color: #d0dce8 !important;
  font-size: 16px !important;
  outline: none !important;
  box-sizing: border-box !important;
  -webkit-appearance: none !important;
  appearance: none !important;
}

.login-page .dark-input::placeholder {
  color: rgba(180, 200, 220, 0.4) !important;
  -webkit-text-fill-color: rgba(180, 200, 220, 0.4) !important;
}

.login-page .dark-input:hover {
  border-color: rgba(230, 126, 34, 0.5) !important;
  background-color: rgba(255, 255, 255, 0.13) !important;
  background: rgba(255, 255, 255, 0.13) !important;
}

.login-page .dark-input:focus {
  border-color: rgba(230, 126, 34, 0.7) !important;
  background-color: rgba(255, 255, 255, 0.15) !important;
  background: rgba(255, 255, 255, 0.15) !important;
  box-shadow: 0 0 12px rgba(230, 126, 34, 0.15) !important;
}
</style>
