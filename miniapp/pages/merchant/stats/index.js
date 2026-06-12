// 个人中心·商家
const auth = require('../../../utils/auth.js')
const app = getApp()
Page({
  data: {
    userInfo: null,
    bizMenu: [
      { icon: '☰', name: '采购记录', url: '/pages/merchant/products/index' },
      { icon: '◎', name: '分销订单', url: '' },
      { icon: '◉', name: '营收统计', url: '' },
      { icon: '⬡', name: '库存账单', url: '/pages/merchant/orders/index' }
    ],
    toolMenu: [
      { icon: '◈', name: '品质标准', url: '' },
      { icon: '⌕', name: '病害参考', url: '' }
    ],
    sysMenu: [
      { icon: '⌂', name: '店铺信息', url: '' },
      { icon: '❓', name: '客服帮助', url: '' }
    ]
  },
  onShow() {
    if (typeof this.getTabBar === 'function' && this.getTabBar()) this.getTabBar().init()
    this.setData({ userInfo: auth.getUserInfo() })
  },
  onMenuTap(e) { const url = e.currentTarget.dataset.url; if (url) wx.navigateTo({ url }); else wx.showToast({ title: '功能开发中', icon: 'none' }) },
  onLogout() { wx.showModal({ title: '提示', content: '确定退出？', success: r => { if (r.confirm) { app.logout(); wx.redirectTo({ url: '/pages/login/index' }) } } }) }
})
