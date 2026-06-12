// utils/auth.js - Token与用户信息管理

// 保存token
function setToken(token) {
    wx.setStorageSync('token', token)
}

// 获取token
function getToken() {
    return wx.getStorageSync('token')
}

// 保存用户信息
function setUserInfo(info) {
    wx.setStorageSync('userInfo', JSON.stringify(info))
}

// 获取用户信息
function getUserInfo() {
    try {
        return JSON.parse(wx.getStorageSync('userInfo') || 'null')
    } catch (e) {
        return null
    }
}

// 清除认证信息
function clearAuth() {
    wx.removeStorageSync('token')
    wx.removeStorageSync('userInfo')
}

// 根据角色返回首页路径
function getHomePage(role) {
    const roleMap = {
        'farmer': '/pages/farmer/index/index',
        'buyer': '/pages/buyer/index/index',
        'merchant': '/pages/buyer/index/index',
        'tech': '/pages/tech/index/index'
    }
    return roleMap[role] || '/pages/farmer/index/index'
}

module.exports = {
    setToken,
    getToken,
    setUserInfo,
    getUserInfo,
    clearAuth,
    getHomePage
}
