// pages/tech/profile/index.js - 运维个人中心
Page({
  onLoad() {
    wx.setNavigationBarColor({ frontColor: '#ffffff', backgroundColor: '#0B1929' })
  },
  data: {
    userInfo: {
      avatar: '👨‍🔧',
      name: '陈志远',
      employeeId: 'OPS-2024-008',
      role: '高级运维工程师'
    },
    orderStats: {
      pending: 3,
      progress: 2,
      completed: 156,
      total: 161,
      monthCompleted: 22,
      avgResponse: 15,
      goodRate: 98
    },
    unreadMsg: 4,
    messages: [
      {
        id: 1, type: 'repair', icon: '🔧',
        title: '新报修通知',
        desc: '3号果园温湿度传感器故障，请尽快处理',
        time: '5分钟前', unread: true
      },
      {
        id: 2, type: 'offline', icon: '📡',
        title: '设备离线预警',
        desc: '5号果园高清摄像头已离线12分钟',
        time: '12分钟前', unread: true
      },
      {
        id: 3, type: 'order', icon: '📋',
        title: '待处理工单提醒',
        desc: '您有3个待处理工单，请及时处理',
        time: '1小时前', unread: true
      },
      {
        id: 4, type: 'offline', icon: '📡',
        title: '设备离线预警',
        desc: '1号果园土壤检测终端已离线2小时',
        time: '2小时前', unread: true
      },
      {
        id: 5, type: 'repair', icon: '🔧',
        title: '工单完成通知',
        desc: '工单WO20260605008已关闭，农户评价好评',
        time: '昨天 16:30', unread: false
      }
    ]
  },

  onShow() {
    if (typeof this.getTabBar === 'function' && this.getTabBar()) {
      this.getTabBar().init()
    }
  },

  onGoWorkorders() {
    wx.switchTab({ url: '/pages/tech/workorders/index' })
  },

  onGoRepairRecords() {
    wx.showToast({ title: '维修记录', icon: 'none' })
  },

  onGoMessages() {
    wx.showToast({ title: '消息提醒', icon: 'none' })
  },

  onGoHelp() {
    wx.showToast({ title: '帮助中心', icon: 'none' })
  },

  onLogout() {
    wx.showModal({
      title: '提示',
      content: '确定要退出登录吗？',
      confirmColor: '#F56C6C',
      success(res) {
        if (res.confirm) {
          const app = getApp()
          app.logout()
          wx.reLaunch({ url: '/pages/login/index' })
        }
      }
    })
  }
})
