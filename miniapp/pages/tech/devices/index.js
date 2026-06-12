// pages/tech/devices/index.js - 设备总监控
Page({
  onLoad() {
    wx.setNavigationBarColor({ frontColor: '#ffffff', backgroundColor: '#0B1929' })
  },
  data: {
    orchardIndex: 0,
    areaIndex: 0,
    statusIndex: 0,
    orchardList: [
      { id: 0, name: '全部果园' },
      { id: 1, name: '1号果园' },
      { id: 2, name: '2号果园' },
      { id: 3, name: '3号果园' },
      { id: 4, name: '5号果园' }
    ],
    areaList: [
      { id: 0, name: '全部区域' },
      { id: 1, name: 'A区' },
      { id: 2, name: 'B区' },
      { id: 3, name: 'C区' }
    ],
    statusList: [
      { id: 0, name: '全部状态' },
      { id: 1, name: '在线' },
      { id: 2, name: '离线' },
      { id: 3, name: '故障' }
    ],
    stats: {
      online: 128,
      offline: 15,
      fault: 7,
      total: 150
    },
    faultAlerts: [
      { id: 1, message: '3号果园温湿度传感器数据异常' },
      { id: 2, message: '5号果园摄像头视频信号中断' },
      { id: 3, message: '1号果园土壤检测终端离线' }
    ],
    devices: [
      {
        id: 1, name: '温湿度传感器-032', type: '温湿度传感器', status: 'fault', statusText: '故障',
        location: '3号果园A区', lastOnline: '5分钟前', sn: 'TH-2024-0032', firmware: 'v2.1.3',
        params: [
          { key: '温度', value: '0℃' },
          { key: '湿度', value: '0%' },
          { key: '电量', value: '85%' }
        ]
      },
      {
        id: 2, name: '高清摄像头-018', type: '高清摄像头', status: 'fault', statusText: '故障',
        location: '5号果园B区', lastOnline: '12分钟前', sn: 'CAM-2024-0018', firmware: 'v3.0.1',
        params: [
          { key: '分辨率', value: '1080P' },
          { key: '帧率', value: '0fps' }
        ]
      },
      {
        id: 3, name: '土壤检测终端-007', type: '土壤检测终端', status: 'offline', statusText: '离线',
        location: '1号果园C区', lastOnline: '2小时前', sn: 'SOIL-2024-0007', firmware: 'v1.8.5',
        params: [
          { key: 'pH值', value: '--' },
          { key: '含水量', value: '--' }
        ]
      },
      {
        id: 4, name: '气象站-012', type: '气象监测站', status: 'online', statusText: '在线',
        location: '2号果园A区', lastOnline: '刚刚', sn: 'WX-2024-0012', firmware: 'v2.3.0',
        params: [
          { key: '温度', value: '26.5℃' },
          { key: '湿度', value: '72%' },
          { key: '风速', value: '3.2m/s' },
          { key: '降雨量', value: '0mm' }
        ]
      },
      {
        id: 5, name: '虫情监测灯-005', type: '虫情监测灯', status: 'online', statusText: '在线',
        location: '1号果园A区', lastOnline: '刚刚', sn: 'PEST-2024-0005', firmware: 'v1.5.2',
        params: [
          { key: '诱虫数', value: '23只' },
          { key: '灯管状态', value: '正常' }
        ]
      },
      {
        id: 6, name: '温湿度传感器-015', type: '温湿度传感器', status: 'online', statusText: '在线',
        location: '2号果园B区', lastOnline: '刚刚', sn: 'TH-2024-0015', firmware: 'v2.1.3',
        params: [
          { key: '温度', value: '28.3℃' },
          { key: '湿度', value: '68%' },
          { key: '电量', value: '92%' }
        ]
      }
    ],
    showDetail: false,
    currentDevice: null
  },

  onShow() {
    if (typeof this.getTabBar === 'function' && this.getTabBar()) {
      this.getTabBar().init()
    }
  },

  onOrchardChange(e) {
    this.setData({ orchardIndex: e.detail.value })
  },

  onAreaChange(e) {
    this.setData({ areaIndex: e.detail.value })
  },

  onStatusChange(e) {
    this.setData({ statusIndex: e.detail.value })
  },

  onFilterStatus(e) {
    const status = e.currentTarget.dataset.status
    const statusMap = { online: 1, offline: 2, fault: 3 }
    this.setData({ statusIndex: statusMap[status] || 0 })
  },

  onAlertBannerTap() {
    this.setData({ statusIndex: 3 })
  },

  onDeviceTap(e) {
    const id = e.currentTarget.dataset.id
    const device = this.data.devices.find(d => d.id === id)
    if (device) {
      this.setData({ showDetail: true, currentDevice: device })
    }
  },

  onCloseDetail() {
    this.setData({ showDetail: false, currentDevice: null })
  },

  onCreateOrder() {
    wx.switchTab({ url: '/pages/tech/workorders/index' })
  },

  onRestartDevice() {
    const that = this
    wx.showModal({
      title: '确认重启',
      content: '确定要远程重启该设备吗？',
      confirmColor: '#1E5AAA',
      success(res) {
        if (res.confirm) {
          wx.showLoading({ title: '重启中...' })
          setTimeout(() => {
            wx.hideLoading()
            wx.showToast({ title: '重启指令已发送', icon: 'success' })
            that.onCloseDetail()
          }, 1500)
        }
      }
    })
  }
})
