<template>
  <div class="role-select-page">
    <div class="role-shell">
      <div class="role-header">
        <div>
          <p class="eyebrow">橙智眸鉴 Web 多角色中心</p>
          <h1>选择本次工作台</h1>
          <p>同一套 AI 检测、历史记录、报告导出能力，按农户、商户、技术运维和平台管理重新组织业务流程。</p>
        </div>
        <el-button plain @click="logout">
          <el-icon><SwitchButton /></el-icon>
          退出登录
        </el-button>
      </div>

      <div class="role-grid">
        <button
          v-for="role in roleOptions"
          :key="role.key"
          class="role-card"
          :class="{ active: store.activeRole === role.key }"
          type="button"
          @click="enterRole(role.key)"
        >
          <span class="role-icon">
            <el-icon>
              <component :is="iconMap[role.key]" />
            </el-icon>
          </span>
          <strong>{{ role.label }}</strong>
          <span>{{ role.subtitle }}</span>
          <em>{{ role.defaultPath }}</em>
        </button>
      </div>

      <el-alert
        class="role-note"
        type="info"
        :closable="false"
        show-icon
        title="说明：当前后端仍使用管理员认证令牌，工作台角色用于 Web 端菜单、路由和业务视图隔离。"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { useRouter } from 'vue-router'
import { useAdminStore } from '@/store'
import { getDefaultRolePath, roleOptions, type RoleKey } from '@/utils/role'

const router = useRouter()
const store = useAdminStore()

const iconMap: Record<RoleKey, string> = {
  farmer: 'Place',
  merchant: 'Goods',
  technician: 'Cpu',
  admin: 'DataAnalysis'
}

function enterRole(role: RoleKey) {
  store.setActiveRole(role)
  router.push(getDefaultRolePath(role))
}

function logout() {
  store.logout()
  router.push('/login')
}
</script>

<style scoped>
.role-select-page {
  min-height: 100vh;
  background:
    linear-gradient(135deg, rgba(10, 22, 40, 0.94), rgba(15, 31, 58, 0.88)),
    url('@/assets/login-bg.jpg') center/cover no-repeat;
  color: var(--text-primary);
  padding: 48px;
}

.role-shell {
  max-width: 1120px;
  margin: 0 auto;
}

.role-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 24px;
  margin-bottom: 28px;
}

.eyebrow {
  color: #f0b36b;
  font-weight: 700;
  margin-bottom: 10px;
}

.role-header h1 {
  font-size: 34px;
  line-height: 1.2;
  margin-bottom: 10px;
}

.role-header p:last-child {
  max-width: 760px;
  color: var(--text-regular);
  line-height: 1.8;
}

.role-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
}

.role-card {
  min-height: 230px;
  padding: 24px;
  text-align: left;
  border: 1px solid rgba(30, 90, 170, 0.24);
  border-radius: 8px;
  background: rgba(15, 31, 58, 0.86);
  color: var(--text-primary);
  cursor: pointer;
  transition: all 0.2s ease;
}

.role-card:hover,
.role-card.active {
  transform: translateY(-3px);
  border-color: rgba(230, 126, 34, 0.72);
  box-shadow: 0 12px 32px rgba(0, 0, 0, 0.25), 0 0 20px rgba(230, 126, 34, 0.12);
}

.role-icon {
  width: 48px;
  height: 48px;
  border-radius: 8px;
  background: linear-gradient(135deg, #1E5AAA, #E67E22);
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 24px;
  margin-bottom: 22px;
}

.role-card strong {
  display: block;
  font-size: 20px;
  margin-bottom: 10px;
}

.role-card span:not(.role-icon) {
  display: block;
  color: var(--text-regular);
  line-height: 1.65;
  min-height: 48px;
}

.role-card em {
  display: inline-block;
  margin-top: 22px;
  font-style: normal;
  color: var(--text-secondary);
  font-size: 12px;
}

.role-note {
  margin-top: 20px;
}

@media (max-width: 1100px) {
  .role-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>
