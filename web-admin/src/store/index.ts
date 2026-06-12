import { defineStore } from 'pinia'
import { ref } from 'vue'
import { ROLE_STORAGE_KEY, getStoredRole, type RoleKey } from '@/utils/role'

export const useAdminStore = defineStore('admin', () => {
    const token = ref(localStorage.getItem('admin_token') || '')
    const userInfo = ref<any>(null)
    const activeRole = ref<RoleKey>(getStoredRole())

    // 设置Token
    function setToken(t: string) {
        token.value = t
        localStorage.setItem('admin_token', t)
    }

    // 设置用户信息
    function setUserInfo(info: any) {
        userInfo.value = info
    }

    // 设置当前 Web 工作台角色
    function setActiveRole(role: RoleKey) {
        activeRole.value = role
        localStorage.setItem(ROLE_STORAGE_KEY, role)
    }

    // 退出登录
    function logout() {
        token.value = ''
        userInfo.value = null
        activeRole.value = 'admin'
        localStorage.removeItem('admin_token')
        localStorage.removeItem(ROLE_STORAGE_KEY)
    }

    return { token, userInfo, activeRole, setToken, setUserInfo, setActiveRole, logout }
})
