<template>
  <div class="layout">
    <aside class="sidebar" :class="{ collapsed: isCollapsed }">
      <div class="sidebar-logo">
        <span v-show="!isCollapsed" class="logo-text">橙智眸鉴</span>
        <span v-show="isCollapsed" class="logo-text-mini">橙</span>
      </div>

      <el-menu
        :default-active="currentRoute"
        :collapse="isCollapsed"
        background-color="#0C1A32"
        text-color="#8BA4C0"
        active-text-color="#FFFFFF"
        router
        :collapse-transition="false"
      >
        <template v-for="item in menus" :key="item.path">
          <el-sub-menu v-if="item.children?.length" :index="item.path">
            <template #title>
              <el-icon><component :is="item.icon" /></el-icon>
              <span>{{ item.title }}</span>
            </template>
            <el-menu-item v-for="child in item.children" :key="child.path" :index="child.path">
              <el-icon><component :is="child.icon" /></el-icon>
              <template #title>{{ child.title }}</template>
            </el-menu-item>
          </el-sub-menu>
          <el-menu-item v-else :index="item.path">
            <el-icon><component :is="item.icon" /></el-icon>
            <template #title>{{ item.title }}</template>
          </el-menu-item>
        </template>
      </el-menu>
    </aside>

    <div class="main-area">
      <header class="top-bar">
        <div class="top-left">
          <el-icon class="collapse-btn" @click="isCollapsed = !isCollapsed">
            <Fold v-if="!isCollapsed" />
            <Expand v-else />
          </el-icon>
          <span class="system-name">橙智眸鉴 — 赣南脐橙 AI 视觉检测平台</span>
          <el-tag class="role-tag" effect="dark">{{ activeRoleLabel }}</el-tag>
        </div>
        <div class="top-right">
          <el-button size="small" plain @click="router.push('/role-select')">
            <el-icon><Switch /></el-icon>
            切换工作台
          </el-button>
          <el-badge :value="3" :max="99" class="notify-badge">
            <el-icon :size="20" class="top-icon"><Bell /></el-icon>
          </el-badge>
          <el-dropdown @command="handleCommand">
            <span class="admin-info">
              <el-icon><UserFilled /></el-icon>
              <span class="admin-name">{{ adminName }}</span>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="role-select">切换工作台</el-dropdown-item>
                <el-dropdown-item command="logout">退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </header>

      <main class="content-area">
        <div class="content-wrapper">
          <router-view />
        </div>
      </main>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAdminStore } from '@/store'
import { roleLabels, roleMenus } from '@/utils/role'

const route = useRoute()
const router = useRouter()
const store = useAdminStore()
const isCollapsed = ref(false)

const currentRoute = computed(() => route.path)
const menus = computed(() => roleMenus[store.activeRole] || roleMenus.admin)
const activeRoleLabel = computed(() => roleLabels[store.activeRole] || '平台管理端')
const adminName = computed(() => store.userInfo?.username || store.userInfo?.real_name || '管理员')

function handleCommand(command: string) {
  if (command === 'logout') {
    store.logout()
    router.push('/login')
  }
  if (command === 'role-select') {
    router.push('/role-select')
  }
}
</script>

<style scoped>
.layout {
  width: 100%;
  height: 100vh;
  display: flex;
  overflow: hidden;
}

.sidebar {
  width: var(--sidebar-width);
  height: 100vh;
  background: #0C1A32;
  display: flex;
  flex-direction: column;
  transition: width 0.3s ease;
  flex-shrink: 0;
  overflow: hidden;
}
.sidebar.collapsed {
  width: var(--sidebar-collapsed-width);
}

.sidebar-logo {
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
  flex-shrink: 0;
}
.logo-text {
  font-size: 22px;
  font-weight: 800;
  color: #fff;
  letter-spacing: 4px;
  white-space: nowrap;
  background: linear-gradient(135deg, #E67E22, #F0C78A);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}
.logo-text-mini {
  font-size: 22px;
  font-weight: 800;
  color: #E67E22;
}

.sidebar .el-menu {
  border-right: none;
  flex: 1;
  overflow-y: auto;
}

.sidebar :deep(.el-menu-item) {
  height: 52px;
  line-height: 52px;
  margin: 2px 8px;
  border-radius: 8px;
  font-size: 16px !important;
}
.sidebar :deep(.el-sub-menu__title) {
  font-size: 16px !important;
}
.sidebar :deep(.el-menu-item .el-icon),
.sidebar :deep(.el-sub-menu__title .el-icon) {
  font-size: 21px !important;
  margin-right: 10px !important;
}
.sidebar :deep(.el-menu-item.is-active) {
  background: linear-gradient(135deg, #1E5AAA, #E67E22) !important;
}
.sidebar :deep(.el-menu-item:hover:not(.is-active)) {
  background: rgba(255, 255, 255, 0.06) !important;
}

.main-area {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.top-bar {
  height: var(--header-height);
  background: #0F1F3A;
  border-bottom: 1px solid rgba(30, 90, 170, 0.15);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
  flex-shrink: 0;
}
.top-left {
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 0;
}
.collapse-btn {
  font-size: 20px;
  cursor: pointer;
  color: var(--text-regular);
  transition: color 0.2s;
}
.collapse-btn:hover {
  color: var(--primary);
}
.system-name {
  font-size: 15px;
  color: var(--text-secondary);
  font-weight: 500;
  white-space: nowrap;
}
.role-tag {
  border-color: rgba(230, 126, 34, 0.4);
  background: rgba(230, 126, 34, 0.18);
  color: #f4c08a;
}
.top-right {
  display: flex;
  align-items: center;
  gap: 16px;
}
.top-icon {
  cursor: pointer;
  color: var(--text-regular);
}
.top-icon:hover {
  color: var(--primary);
}
.notify-badge {
  line-height: 1;
}
.admin-info {
  display: flex;
  align-items: center;
  gap: 6px;
  cursor: pointer;
  color: var(--text-regular);
  font-size: 14px;
}
.admin-info:hover {
  color: var(--primary);
}
.admin-name {
  max-width: 100px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.content-area {
  flex: 1;
  overflow-y: auto;
  background: var(--bg-gray);
}
.content-wrapper {
  max-width: 1400px;
  margin: 0 auto;
  padding: 20px 24px;
  min-height: 100%;
}
</style>
