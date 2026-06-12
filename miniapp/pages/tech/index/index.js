// pages/tech/index/index.js - 技术运维首页
const api = require('../../../utils/api.js')
const auth = require('../../../utils/auth.js')

Page({
  data: {
    userInfo: null,
    todayDate: '',
    stats: {
      device: { total: 0, online: 0, offline: 0, fault: 0, onlineRate: '--' },
      workOrder: { total: 0, pending: 0, accepted: 0, completed: 0, completionRate: '--' },
      inspection: { todayTotal: '--', todayDone: '--', normal: 0, abnormal: 0 },
      alert: { unhandled: 0 }
    },
    pendingOrders: [],
    recentInspections: []
  },

  onShow() {
    wx.setNavigationBarColor({ frontColor: '#ffffff', backgroundColor: '#0B1929' })
    if (typeof this.getTabBar === 'function' && this.getTabBar()) {
      this.getTabBar().init()
    }
    this.setData({
      todayDate: this.formatDate(new Date())
    })
    this.loadUserInfo()
    this.loadStats()
    this.loadPendingOrders()
    this.loadRecentInspections()
  },

  loadUserInfo() {
    const userInfo = auth.getUserInfo()
    this.setData({ userInfo })
  },

  async loadStats() {
    const stats = {
      device: { total: 0, online: 0, offline: 0, fault: 0, onlineRate: '--' },
      workOrder: { total: 0, pending: 0, accepted: 0, completed: 0, completionRate: '--' },
      inspection: { todayTotal: '--', todayDone: '--', normal: 0, abnormal: 0 },
      alert: { unhandled: 0 }
    }

    // 加载运维统计
    try {
      const data = await api.get('/maintenance/stats')
      if (data) {
        stats.device = {
          total: data.device.total || 0,
          online: data.device.online || 0,
          offline: data.device.offline || 0,
          fault: data.device.fault || 0,
          onlineRate: data.device.online_rate != null ? data.device.online_rate : '--'
        }
        stats.workOrder = {
          total: data.work_order.total || 0,
          pending: data.work_order.pending || 0,
          accepted: data.work_order.accepted || 0,
          completed: (data.work_order.completed || 0) + (data.work_order.closed || 0),
          completionRate: data.work_order.completion_rate != null ? data.work_order.completion_rate : '--'
        }
        stats.inspection = {
          todayTotal: '--',
          todayDone: '--',
          normal: data.inspection.normal || 0,
          abnormal: data.inspection.abnormal || 0
        }
      }
    } catch (err) { /* 忽略 */ }

    // 加载实时告警数据
    try {
      const realtime = await api.get('/alert/realtime')
      if (realtime) {
        stats.alert.unhandled = realtime.unhandled_alerts || 0
      }
    } catch (err) { /* 忽略 */ }

    this.setData({ stats })
  },

  async loadPendingOrders() {
    try {
      const data = await api.get('/maintenance/workorders', { status: 'pending' })
      const orders = Array.isArray(data) ? data : (data.records || data.items || [])
      // 取前3条
      this.setData({ pendingOrders: orders.slice(0, 3) })
    } catch (err) {
      this.setData({ pendingOrders: [] })
    }
  },

  async loadRecentInspections() {
    try {
      const data = await api.get('/maintenance/inspections')
      const records = Array.isArray(data) ? data : (data.records || data.items || [])
      // 取前5条
      this.setData({ recentInspections: records.slice(0, 5) })
    } catch (err) {
      this.setData({ recentInspections: [] })
    }
  },

  formatDate(date) {
    const y = date.getFullYear()
    const m = (date.getMonth() + 1).toString().padStart(2, '0')
    const d = date.getDate().toString().padStart(2, '0')
    const weekDays = ['日', '一', '二', '三', '四', '五', '六']
    const w = weekDays[date.getDay()]
    return y + '-' + m + '-' + d + ' 星期' + w
  },

  // 快捷操作跳转
  onGoDevices() {
    wx.navigateTo({ url: '/pages/tech/devices/index' })
  },

  onGoWorkorders() {
    wx.navigateTo({ url: '/pages/tech/workorders/index' })
  },

  onGoInspection() {
    wx.navigateTo({ url: '/pages/tech/inspection/index' })
  },

  onGoAlerts() {
    wx.navigateTo({ url: '/pages/tech/inspection/index' })
  },

  // 工单点击
  onOrderTap(e) {
    const id = e.currentTarget.dataset.id
    wx.navigateTo({ url: '/pages/tech/workorders/index?id=' + id })
  }
})
