// pages/farmer/warnings/index.js - AI预警消息中心
Page({
  data: {
    currentFilter: 'all',
    messageList: [],
    filteredList: [],
    badgeAll: 0,
    badgeAlert: 0,
    badgeAnnotation: 0
  },

  onLoad() {
    this.loadMockData()
  },

  // 加载模拟数据
  loadMockData() {
    const messageList = [
      {
        id: 1,
        type: 'alert',
        title: 'A区果园检测到柑橘溃疡病',
        source: '实时监测系统',
        time: '10分钟前',
        description: '后台在线实时监测识别到A区东侧地块出现柑橘溃疡病疑似症状，建议尽快查看并采取防治措施。',
        read: false,
        severity: 'high',
        alertType: '病虫害',
        location: 'A区-东侧'
      },
      {
        id: 2,
        type: 'alert',
        title: 'B区果园检测到牲畜闯入',
        source: '实时监测系统',
        time: '30分钟前',
        description: 'B区北侧摄像头捕捉到不明牲畜闯入果园区域，请及时查看现场情况。',
        read: false,
        severity: 'high',
        alertType: '牲畜闯入',
        location: 'B区-北侧'
      },
      {
        id: 3,
        type: 'annotation',
        title: '管理员复检批注：图片检测补充报告',
        source: '管理员 张技术员',
        time: '1小时前',
        description: '您6月5日提交的图片自测素材已复检，补充标注了2处疑似黄龙病早期症状，建议关注。',
        read: false,
        reviewer: '张技术员'
      },
      {
        id: 4,
        type: 'alert',
        title: 'C区果园红蜘蛛密度升高',
        source: '实时监测系统',
        time: '2小时前',
        description: 'C区入口地块红蜘蛛密度监测值超过预警阈值，当前密度指数为8.5（阈值5.0），建议择机防治。',
        read: true,
        severity: 'medium',
        alertType: '病虫害',
        location: 'C区-入口'
      },
      {
        id: 5,
        type: 'annotation',
        title: '管理员复检批注：视频检测补充报告',
        source: '管理员 李专家',
        time: '3小时前',
        description: '您6月4日提交的果园视频已复检，补充发现1处疑似炭疽病感染，已标注在视频关键帧中。',
        read: true,
        reviewer: '李专家'
      },
      {
        id: 6,
        type: 'alert',
        title: 'D区果园落果异常增多',
        source: '实时监测系统',
        time: '昨天 16:30',
        description: 'D区中央地块近24小时落果数量达12个，超出正常范围，可能存在病害或营养问题。',
        read: true,
        severity: 'medium',
        alertType: '落果异常',
        location: 'D区-中央'
      },
      {
        id: 7,
        type: 'alert',
        title: 'A区果园检测到轻微缺素症状',
        source: '实时监测系统',
        time: '昨天 09:15',
        description: 'A区西侧地块部分果树叶片出现缺镁症状，建议适当补充中微量元素肥料。',
        read: true,
        severity: 'low',
        alertType: '营养异常',
        location: 'A区-西侧'
      }
    ]

    this.setData({ messageList })
    this.filterMessages('all')
    this.updateBadges()
  },

  // 筛选消息
  onFilterChange(e) {
    const type = e.currentTarget.dataset.type
    this.setData({ currentFilter: type })
    this.filterMessages(type)
  },

  // 执行筛选
  filterMessages(type) {
    let filteredList
    if (type === 'all') {
      filteredList = this.data.messageList
    } else {
      filteredList = this.data.messageList.filter(m => m.type === type)
    }
    this.setData({ filteredList })
  },

  // 更新角标
  updateBadges() {
    const list = this.data.messageList
    const unread = list.filter(m => !m.read)
    this.setData({
      badgeAll: unread.length,
      badgeAlert: unread.filter(m => m.type === 'alert').length,
      badgeAnnotation: unread.filter(m => m.type === 'annotation').length
    })
  },

  // 点击消息
  onMessageTap(e) {
    const id = e.currentTarget.dataset.id
    const message = this.data.messageList.find(m => m.id === id)
    if (!message) return

    // 标记已读
    const messageList = this.data.messageList.map(m => {
      if (m.id === id) m.read = true
      return m
    })
    this.setData({ messageList })
    this.filterMessages(this.data.currentFilter)
    this.updateBadges()

    // 显示详情
    if (message.type === 'alert') {
      wx.showModal({
        title: message.title,
        content: message.description + '\n\n告警类型：' + message.alertType + '\n严重程度：' + (message.severity === 'high' ? '紧急' : message.severity === 'medium' ? '中等' : '一般') + (message.location ? '\n位置：' + message.location : ''),
        showCancel: false,
        confirmText: '知道了',
        confirmColor: '#1E5AAA'
      })
    } else {
      wx.showModal({
        title: message.title,
        content: message.description + '\n\n复检人：' + message.reviewer,
        showCancel: false,
        confirmText: '查看详情',
        confirmColor: '#E67E22'
      })
    }
  }
})
