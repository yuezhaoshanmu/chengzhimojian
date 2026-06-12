// pages/login/index.js - 登录/注册页
const api = require('../../utils/api.js')
const auth = require('../../utils/auth.js')
const app = getApp()

// 测试账号数据（每个角色只保留一个）
const TEST_ACCOUNTS = {
    farmer: [
        { username: 'farmer_zhang', password: '123456', label: '张明华' }
    ],
    buyer: [
        { username: 'buyer_wu', password: '123456', label: '吴海涛' }
    ],
    tech: [
        { username: 'tech_wang', password: '123456', label: '王工' }
    ]
}

Page({
    onLoad() {
        wx.setNavigationBarColor({ frontColor: '#ffffff', backgroundColor: '#1A3D7F' })
    },
    data: {
        username: '',
        password: '',
        role: 'farmer',
        showPassword: false,
        showRegister: false,
        regUsername: '',
        regPassword: '',
        regConfirmPwd: '',
        realName: '',
        phone: '',
        regRole: 'farmer',
        roles: [
            { value: 'farmer', label: '农户' },
            { value: 'buyer', label: '商户' },
            { value: 'tech', label: '技术运维' }
        ],
        showTestAccounts: true,
        currentTestAccounts: TEST_ACCOUNTS['farmer'],
        roleLabel: '农户',
        loading: false
    },

    onInput(e) {
        const field = e.currentTarget.dataset.field
        this.setData({ [field]: e.detail.value })
    },

    onFocus() { },

    onBlur() { },

    onTogglePassword() {
        this.setData({ showPassword: !this.data.showPassword })
    },

    onSelectRole(e) {
        const role = e.currentTarget.dataset.role
        const roleLabels = { farmer: '农户', buyer: '商户', tech: '技术运维' }
        if (this.data.showRegister) {
            this.setData({ regRole: role })
        } else {
            this.setData({
                role: role,
                currentTestAccounts: TEST_ACCOUNTS[role] || [],
                roleLabel: roleLabels[role] || role
            })
        }
    },

    toggleTestAccounts() {
        this.setData({ showTestAccounts: !this.data.showTestAccounts })
    },

    onSelectTestAccount(e) {
        const account = e.currentTarget.dataset.account
        this.setData({
            username: account.username,
            password: account.password
        })
    },

    toggleRegister() {
        this.setData({ showRegister: !this.data.showRegister })
    },

    async onLogin() {
        const { username, password, role } = this.data
        if (!username || !password) {
            wx.showToast({ title: '请输入用户名和密码', icon: 'none' })
            return
        }
        this.setData({ loading: true })
        try {
            const data = await api.post('/auth/login', { username, password, role })
            app.login(data.token, data.user)
            auth.setToken(data.token)
            auth.setUserInfo(data.user)
            const homePage = auth.getHomePage(data.user.role)
            wx.reLaunch({ url: homePage })
        } catch (err) {
            // 错误已在api中处理
        } finally {
            this.setData({ loading: false })
        }
    },

    async onRegister() {
        const { regUsername, regPassword, regConfirmPwd, realName, phone, regRole } = this.data
        if (!regUsername || !regPassword) {
            wx.showToast({ title: '请填写用户名和密码', icon: 'none' })
            return
        }
        if (regPassword !== regConfirmPwd) {
            wx.showToast({ title: '两次密码不一致', icon: 'none' })
            return
        }
        if (!realName) {
            wx.showToast({ title: '请填写真实姓名', icon: 'none' })
            return
        }
        this.setData({ loading: true })
        try {
            const data = await api.post('/auth/register', {
                username: regUsername,
                password: regPassword,
                role: regRole,
                real_name: realName,
                phone: phone
            })
            app.login(data.token, data.user)
            auth.setToken(data.token)
            auth.setUserInfo(data.user)
            const homePage = auth.getHomePage(data.user.role)
            wx.reLaunch({ url: homePage })
        } catch (err) {
            // 错误已在api中处理
        } finally {
            this.setData({ loading: false })
        }
    }
})
