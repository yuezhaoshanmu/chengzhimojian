// pages/tech/workorders/index.js - 工单管理
Page({
  onLoad() {
    wx.setNavigationBarColor({ frontColor: '#ffffff', backgroundColor: '#0B1929' })
  },
  data: {
    activeTab: 'pending',
    pendingCount: 3,
    progressCount: 2,
    monthStats: {
      total: 28,
      completed: 22,
      rate: 78,
      avgTime: 4.5
    },
    allOrders: [
      {
        id: 1, orderNo: 'WO20260607001', deviceName: '温湿度传感器-032',
        faultDesc: '数据采集异常，温度读数持续为0，湿度数据波动较大',
        submitter: '张农户', time: '2026-06-07 09:15', status: 'pending', statusText: '待接单',
        priority: 'high', priorityText: '紧急', acceptor: '', acceptTime: '',
        repairRecords: []
      },
      {
        id: 2, orderNo: 'WO20260607002', deviceName: '高清摄像头-018',
        faultDesc: '视频信号中断，无法查看实时画面，设备指示灯红色闪烁',
        submitter: '李农户', time: '2026-06-07 08:30', status: 'pending', statusText: '待接单',
        priority: 'high', priorityText: '紧急', acceptor: '', acceptTime: '',
        repairRecords: []
      },
      {
        id: 3, orderNo: 'WO20260607003', deviceName: '气象站-012',
        faultDesc: '风速传感器读数异常，持续显示最大值',
        submitter: '赵农户', time: '2026-06-07 07:45', status: 'pending', statusText: '待接单',
        priority: 'medium', priorityText: '一般', acceptor: '', acceptTime: '',
        repairRecords: []
      },
      {
        id: 4, orderNo: 'WO20260606015', deviceName: '土壤检测终端-007',
        faultDesc: '设备离线超过24小时，无法远程获取数据',
        submitter: '王农户', time: '2026-06-06 16:45', status: 'progress', statusText: '处理中',
        priority: 'medium', priorityText: '一般', acceptor: '陈工', acceptTime: '2026-06-06 17:00',
        repairRecords: [
          { time: '2026-06-06 17:30', desc: '已到达现场，初步判断为通信模块故障', operator: '陈工' },
          { time: '2026-06-06 18:00', desc: '更换通信模块，设备恢复在线', operator: '陈工' }
        ]
      },
      {
        id: 5, orderNo: 'WO20260606012', deviceName: '虫情监测灯-005',
        faultDesc: '诱虫灯不亮，影响虫情监测数据采集',
        submitter: '刘农户', time: '2026-06-06 10:20', status: 'progress', statusText: '处理中',
        priority: 'low', priorityText: '低', acceptor: '陈工', acceptTime: '2026-06-06 11:00',
        repairRecords: [
          { time: '2026-06-06 14:00', desc: '现场检查，灯管烧毁需更换', operator: '陈工' }
        ]
      },
      {
        id: 6, orderNo: 'WO20260605008', deviceName: '温湿度传感器-009',
        faultDesc: '温度数据偏差较大，与实际温度相差5℃以上',
        submitter: '周农户', time: '2026-06-05 14:30', status: 'done', statusText: '已完成',
        priority: 'medium', priorityText: '一般', acceptor: '陈工', acceptTime: '2026-06-05 15:00',
        repairRecords: [
          { time: '2026-06-05 16:00', desc: '现场校准传感器，恢复正常', operator: '陈工' },
          { time: '2026-06-05 16:30', desc: '校准完成，数据正常，关闭工单', operator: '陈工' }
        ]
      },
      {
        id: 7, orderNo: 'WO20260604005', deviceName: '高清摄像头-003',
        faultDesc: '画面模糊，镜头可能被灰尘遮挡',
        submitter: '孙农户', time: '2026-06-04 09:00', status: 'done', statusText: '已完成',
        priority: 'low', priorityText: '低', acceptor: '陈工', acceptTime: '2026-06-04 09:30',
        repairRecords: [
          { time: '2026-06-04 10:30', desc: '现场清洁镜头，画面恢复正常', operator: '陈工' }
        ]
      }
    ],
    currentOrders: [],
    showDetail: false,
    currentOrder: null,
    repairContent: '',
    repairParts: '',
    repairPhotos: []
  },

  onShow() {
    if (typeof this.getTabBar === 'function' && this.getTabBar()) {
      this.getTabBar().init()
    }
    this.filterOrders()
  },

  onTabChange(e) {
    const tab = e.currentTarget.dataset.tab
    this.setData({ activeTab: tab })
    this.filterOrders()
  },

  filterOrders() {
    const { allOrders, activeTab } = this.data
    const statusMap = { pending: 'pending', progress: 'progress', done: 'done' }
    const filtered = allOrders.filter(o => o.status === statusMap[activeTab])
    const pendingCount = allOrders.filter(o => o.status === 'pending').length
    const progressCount = allOrders.filter(o => o.status === 'progress').length
    this.setData({
      currentOrders: filtered,
      pendingCount,
      progressCount
    })
  },

  onOrderTap(e) {
    const id = e.currentTarget.dataset.id
    const order = this.data.allOrders.find(o => o.id === id)
    if (order) {
      this.setData({
        showDetail: true,
        currentOrder: order,
        repairContent: '',
        repairParts: '',
        repairPhotos: []
      })
    }
  },

  onCloseDetail() {
    this.setData({ showDetail: false, currentOrder: null })
  },

  onAcceptOrder() {
    const that = this
    wx.showModal({
      title: '确认接单',
      content: '确定要接此工单吗？',
      confirmColor: '#E67E22',
      success(res) {
        if (res.confirm) {
          const orders = that.data.allOrders.map(o => {
            if (o.id === that.data.currentOrder.id) {
              return {
                ...o,
                status: 'progress',
                statusText: '处理中',
                acceptor: '陈工',
                acceptTime: that.formatNow()
              }
            }
            return o
          })
          that.setData({ allOrders: orders })
          that.filterOrders()
          const updated = orders.find(o => o.id === that.data.currentOrder.id)
          that.setData({ currentOrder: updated })
          wx.showToast({ title: '接单成功', icon: 'success' })
        }
      }
    })
  },

  onRepairInput(e) {
    this.setData({ repairContent: e.detail.value })
  },

  onPartsInput(e) {
    this.setData({ repairParts: e.detail.value })
  },

  onUploadPhoto() {
    const photos = this.data.repairPhotos
    photos.push('photo_' + (photos.length + 1))
    this.setData({ repairPhotos: photos })
  },

  onSubmitRepair() {
    if (!this.data.repairContent) {
      wx.showToast({ title: '请填写维修内容', icon: 'none' })
      return
    }
    const that = this
    const orders = this.data.allOrders.map(o => {
      if (o.id === that.data.currentOrder.id) {
        const newRecords = [...o.repairRecords, {
          time: that.formatNow(),
          desc: that.data.repairContent + (that.data.repairParts ? '，更换配件：' + that.data.repairParts : ''),
          operator: '陈工'
        }]
        return { ...o, repairRecords: newRecords }
      }
      return o
    })
    this.setData({ allOrders: orders })
    const updated = orders.find(o => o.id === this.data.currentOrder.id)
    this.setData({ currentOrder: updated, repairContent: '', repairParts: '', repairPhotos: [] })
    wx.showToast({ title: '记录已提交', icon: 'success' })
  },

  onCloseOrder() {
    const that = this
    wx.showModal({
      title: '关闭工单',
      content: '确定要关闭此工单吗？关闭后不可恢复。',
      confirmColor: '#67C23A',
      success(res) {
        if (res.confirm) {
          const orders = that.data.allOrders.map(o => {
            if (o.id === that.data.currentOrder.id) {
              return { ...o, status: 'done', statusText: '已完成' }
            }
            return o
          })
          that.setData({ allOrders: orders, showDetail: false, currentOrder: null })
          that.filterOrders()
          wx.showToast({ title: '工单已关闭', icon: 'success' })
        }
      }
    })
  },

  formatNow() {
    const now = new Date()
    const y = now.getFullYear()
    const m = (now.getMonth() + 1).toString().padStart(2, '0')
    const d = now.getDate().toString().padStart(2, '0')
    const h = now.getHours().toString().padStart(2, '0')
    const min = now.getMinutes().toString().padStart(2, '0')
    return y + '-' + m + '-' + d + ' ' + h + ':' + min
  }
})
