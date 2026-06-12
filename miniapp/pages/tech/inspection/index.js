// pages/tech/inspection/index.js - 日常运维巡检
Page({
  onLoad() {
    wx.setNavigationBarColor({ frontColor: '#ffffff', backgroundColor: '#0B1929' })
  },
  data: {
    today: '2026-06-07',
    activeTab: 'plan',
    todayPlan: {
      total: 5,
      done: 2,
      pending: 3,
      rate: 40
    },
    planList: [
      {
        id: 1, name: '1号果园传感器巡检', type: 'routine', typeText: '日常巡检',
        location: '1号果园A区', deviceCount: 8, planTime: '09:00',
        status: 'done', statusText: '已完成'
      },
      {
        id: 2, name: '2号果园气象站巡检', type: 'routine', typeText: '日常巡检',
        location: '2号果园A区', deviceCount: 3, planTime: '10:00',
        status: 'done', statusText: '已完成'
      },
      {
        id: 3, name: '3号果园故障设备排查', type: 'emergency', typeText: '紧急巡检',
        location: '3号果园A区', deviceCount: 5, planTime: '11:00',
        status: 'pending', statusText: '待巡检'
      },
      {
        id: 4, name: '5号果园摄像头巡检', type: 'special', typeText: '专项巡检',
        location: '5号果园B区', deviceCount: 4, planTime: '14:00',
        status: 'pending', statusText: '待巡检'
      },
      {
        id: 5, name: '全域虫情监测灯巡检', type: 'routine', typeText: '日常巡检',
        location: '全域', deviceCount: 6, planTime: '15:30',
        status: 'pending', statusText: '待巡检'
      }
    ],
    currentInspection: null,
    recordForm: {
      runStatus: 'normal',
      needUpgrade: 'no',
      paramDebug: 'no',
      faultCheck: 'no',
      remark: ''
    },
    historyList: [
      {
        id: 1, name: '1号果园传感器巡检', date: '2026-06-06',
        location: '1号果园A区', runStatus: 'normal', runStatusText: '正常',
        inspector: '陈工', remark: '所有设备运行正常'
      },
      {
        id: 2, name: '2号果园气象站巡检', date: '2026-06-06',
        location: '2号果园A区', runStatus: 'abnormal', runStatusText: '异常',
        inspector: '陈工', remark: '风速传感器读数异常，已标记待维修'
      },
      {
        id: 3, name: '3号果园综合巡检', date: '2026-06-05',
        location: '3号果园', runStatus: 'normal', runStatusText: '正常',
        inspector: '陈工', remark: '温湿度传感器固件已升级至v2.1.4'
      },
      {
        id: 4, name: '全域摄像头巡检', date: '2026-06-04',
        location: '全域', runStatus: 'normal', runStatusText: '正常',
        inspector: '陈工', remark: '清洁镜头，画面清晰度恢复正常'
      },
      {
        id: 5, name: '1号果园土壤终端巡检', date: '2026-06-03',
        location: '1号果园C区', runStatus: 'abnormal', runStatusText: '异常',
        inspector: '陈工', remark: '发现通信模块松动，已重新固定'
      }
    ]
  },

  onShow() {
    if (typeof this.getTabBar === 'function' && this.getTabBar()) {
      this.getTabBar().init()
    }
    const now = new Date()
    const dateStr = now.getFullYear() + '-' +
      (now.getMonth() + 1).toString().padStart(2, '0') + '-' +
      now.getDate().toString().padStart(2, '0')
    this.setData({ today: dateStr })
  },

  onQuickCheckin() {
    const pendingItem = this.data.planList.find(item => item.status === 'pending')
    if (pendingItem) {
      this.onCheckin({ currentTarget: { dataset: { id: pendingItem.id } } })
    } else {
      wx.showToast({ title: '暂无待巡检任务', icon: 'none' })
    }
  },

  onTabChange(e) {
    const tab = e.currentTarget.dataset.tab
    this.setData({ activeTab: tab })
  },

  onCheckin(e) {
    const id = e.currentTarget.dataset.id
    const that = this
    wx.showModal({
      title: '确认打卡',
      content: '确定开始巡检吗？请确保已到达巡检位置。',
      confirmColor: '#E67E22',
      success(res) {
        if (res.confirm) {
          const planList = that.data.planList.map(item => {
            if (item.id === id) {
              return { ...item, status: 'checking', statusText: '巡检中' }
            }
            return item
          })
          const current = planList.find(item => item.id === id)
          that.setData({
            planList,
            currentInspection: current,
            activeTab: 'record',
            recordForm: {
              runStatus: 'normal',
              needUpgrade: 'no',
              paramDebug: 'no',
              faultCheck: 'no',
              remark: ''
            }
          })
          wx.showToast({ title: '打卡成功', icon: 'success' })
        }
      }
    })
  },

  onFillRecord(e) {
    const id = e.currentTarget.dataset.id
    const current = this.data.planList.find(item => item.id === id)
    if (current) {
      this.setData({
        currentInspection: current,
        activeTab: 'record',
        recordForm: {
          runStatus: 'normal',
          needUpgrade: 'no',
          paramDebug: 'no',
          faultCheck: 'no',
          remark: ''
        }
      })
    }
  },

  onRunStatusChange(e) {
    this.setData({ 'recordForm.runStatus': e.currentTarget.dataset.value })
  },

  onUpgradeChange(e) {
    this.setData({ 'recordForm.needUpgrade': e.currentTarget.dataset.value })
  },

  onParamDebugChange(e) {
    this.setData({ 'recordForm.paramDebug': e.currentTarget.dataset.value })
  },

  onFaultCheckChange(e) {
    this.setData({ 'recordForm.faultCheck': e.currentTarget.dataset.value })
  },

  onRemarkInput(e) {
    this.setData({ 'recordForm.remark': e.detail.value })
  },

  onSubmitRecord() {
    const that = this
    const { currentInspection, recordForm } = this.data
    if (!currentInspection) return

    wx.showLoading({ title: '提交中...' })
    setTimeout(() => {
      wx.hideLoading()
      const planList = that.data.planList.map(item => {
        if (item.id === currentInspection.id) {
          return { ...item, status: 'done', statusText: '已完成' }
        }
        return item
      })
      const done = planList.filter(i => i.status === 'done').length
      const total = planList.length
      const pending = total - done
      const rate = total > 0 ? Math.round(done / total * 100) : 0

      that.setData({
        planList,
        currentInspection: null,
        todayPlan: { total, done, pending, rate },
        activeTab: 'plan'
      })
      wx.showToast({ title: '提交成功', icon: 'success' })
    }, 800)
  }
})
