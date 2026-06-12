// pages/buyer/profile/index.js — 个人中心
const auth = require('../../../utils/auth.js')
const app = getApp()

Page({
  data: {
    userInfo: null,
    mode: 'wholesale',
    stats: {
      monthAmount: '215,400',
      monthOrders: 68,
      credit: 96
    },
    unreadMsg: 5
  },

  onShow() {
    if (typeof this.getTabBar === 'function' && this.getTabBar()) this.getTabBar().init()
    const userInfo = auth.getUserInfo()
    this.setData({ userInfo: userInfo || {} })
  },

  onSwitchMode() {
    wx.showModal({
      title: '切换经营类型',
      content: '确定切换到' + (this.data.mode === 'wholesale' ? '零售' : '批发') + '模式？',
      success: r => {
        if (r.confirm) {
          const newMode = this.data.mode === 'wholesale' ? 'retail' : 'wholesale'
          this.setData({ mode: newMode })
          wx.showToast({ title: '已切换为' + (newMode === 'wholesale' ? '批发' : '零售') + '模式', icon: 'success' })
        }
      }
    })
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
      title: '提示', content: '确定退出登录？',
      success: r => {
        if (r.confirm) {
          app.logout && app.logout()
          wx.redirectTo({ url: '/pages/login/index' })
        }
      }
    })
  }
})
