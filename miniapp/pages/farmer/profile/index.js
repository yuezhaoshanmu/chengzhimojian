// pages/farmer/profile/index.js - 农户个人中心
const auth = require('../../../utils/auth.js')
const app = getApp()

Page({
    data: {
        userInfo: null,
        // 统计数据
        stats: [
            { label: '收益(元)', value: '52,680' },
            { label: '订单', value: '23' },
            { label: '设备', value: '5' }
        ],
        // 产销业务
        bizMenu: [
            { icon: '💰', name: '收益账单', url: '', badge: '' },
            { icon: '📦', name: '我的货源', url: '/pages/farmer/orchard/index', badge: '' },
            { icon: '📋', name: '我的订单', url: '/pages/farmer/orders/index', badge: '2' }
        ],
        // 设备与服务
        serviceMenu: [
            { icon: '📡', name: '设备状态', url: '', badge: '1' },
            { icon: '🔧', name: '设备报修', url: '/pages/farmer/device-repair/index', badge: '' },
            { icon: '🔔', name: '消息通知', url: '/pages/farmer/messages/index', badge: '3' }
        ],
        // 系统设置
        sysMenu: [
            { icon: '❓', name: '帮助中心', url: '', badge: '' }
        ]
    },

    onShow() {
        if (typeof this.getTabBar === 'function' && this.getTabBar()) {
            this.getTabBar().init()
        }
        const userInfo = auth.getUserInfo()
        this.setData({ userInfo })
    },

    onMenuTap(e) {
        const url = e.currentTarget.dataset.url
        if (url) {
            wx.navigateTo({ url })
        } else {
            wx.showToast({ title: '功能开发中', icon: 'none' })
        }
    },

    onLogout() {
        wx.showModal({
            title: '提示',
            content: '确定要退出登录吗？',
            success: (res) => {
                if (res.confirm) {
                    app.logout()
                    wx.redirectTo({ url: '/pages/login/index' })
                }
            }
        })
    }
})
