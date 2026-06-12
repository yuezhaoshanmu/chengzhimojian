// app.js - 小程序入口文件
App({
    globalData: {
        token: '',
        userInfo: null,
        baseUrl: 'http://127.0.0.1:5000/api'
    },

    onLaunch() {
        // 检查本地存储的token
        const token = wx.getStorageSync('token')
        if (token) {
            this.globalData.token = token
            // 自动获取用户信息
            const userInfo = wx.getStorageSync('userInfo')
            if (userInfo) {
                try {
                    this.globalData.userInfo = JSON.parse(userInfo)
                } catch (e) {
                    this.globalData.userInfo = null
                }
            }
        }
    },

    // 登录方法：保存token和用户信息
    login(token, userInfo) {
        this.globalData.token = token
        this.globalData.userInfo = userInfo
        wx.setStorageSync('token', token)
        wx.setStorageSync('userInfo', JSON.stringify(userInfo))
    },

    // 退出登录：清除token和用户信息
    logout() {
        this.globalData.token = ''
        this.globalData.userInfo = null
        wx.removeStorageSync('token')
        wx.removeStorageSync('userInfo')
    }
})
