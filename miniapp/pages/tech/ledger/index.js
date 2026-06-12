// pages/tech/ledger/index.js - 设备台账
Page({
  data: {
    searchKey: '',
    activeCategory: 'all',
    stats: {
      normalCount: 132,
      maintainCount: 18
    },
    allDevices: [
      {
        id: 1, name: '温湿度传感器-032', model: 'TH-Pro V3', category: 'sensor', categoryText: '传感器',
        sn: 'TH-2024-0032', location: '3号果园A区', installDate: '2024-03-15',
        runStatus: 'normal', runStatusText: '运行正常', firmware: 'v2.1.3',
        warrantyEnd: '2026-03-15', maintainCount: 3, lastMaintain: '2026-05-20',
        maintainRecords: [
          { date: '2026-05-20', type: 'maintain', typeText: '日常维保', desc: '清洁传感器探头，校准温湿度参数', operator: '陈工' },
          { date: '2026-03-10', type: 'repair', typeText: '故障维修', desc: '更换温湿度传感模块，恢复数据采集', operator: '陈工' },
          { date: '2025-12-05', type: 'upgrade', typeText: '固件升级', desc: '固件从v2.1.1升级至v2.1.3', operator: '陈工' }
        ]
      },
      {
        id: 2, name: '高清摄像头-018', model: 'CAM-1080P Pro', category: 'camera', categoryText: '摄像头',
        sn: 'CAM-2024-0018', location: '5号果园B区', installDate: '2024-05-20',
        runStatus: 'repair', runStatusText: '维修中', firmware: 'v3.0.1',
        warrantyEnd: '2026-05-20', maintainCount: 2, lastMaintain: '2026-06-02',
        maintainRecords: [
          { date: '2026-06-02', type: 'repair', typeText: '故障维修', desc: '视频信号中断，排查通信线路', operator: '陈工' },
          { date: '2025-11-15', type: 'maintain', typeText: '日常维保', desc: '清洁镜头，检查云台转动', operator: '陈工' }
        ]
      },
      {
        id: 3, name: '土壤检测终端-007', model: 'SOIL-Advanced', category: 'terminal', categoryText: '检测终端',
        sn: 'SOIL-2024-0007', location: '1号果园C区', installDate: '2024-02-10',
        runStatus: 'normal', runStatusText: '运行正常', firmware: 'v1.8.5',
        warrantyEnd: '2026-02-10', maintainCount: 4, lastMaintain: '2026-04-18',
        maintainRecords: [
          { date: '2026-04-18', type: 'maintain', typeText: '日常维保', desc: '校准pH传感器，更换探头保护套', operator: '陈工' },
          { date: '2026-01-22', type: 'repair', typeText: '故障维修', desc: '通信模块故障，更换NB-IoT模块', operator: '陈工' },
          { date: '2025-09-10', type: 'upgrade', typeText: '固件升级', desc: '固件升级至v1.8.5，优化数据采集频率', operator: '陈工' },
          { date: '2025-06-05', type: 'maintain', typeText: '日常维保', desc: '清洁探头，检查防水密封', operator: '陈工' }
        ]
      },
      {
        id: 4, name: '气象站-012', model: 'WX-Station Pro', category: 'other', categoryText: '其他',
        sn: 'WX-2024-0012', location: '2号果园A区', installDate: '2024-04-08',
        runStatus: 'normal', runStatusText: '运行正常', firmware: 'v2.3.0',
        warrantyEnd: '2026-04-08', maintainCount: 2, lastMaintain: '2026-05-10',
        maintainRecords: [
          { date: '2026-05-10', type: 'maintain', typeText: '日常维保', desc: '校准风速传感器，清洁雨量计', operator: '陈工' },
          { date: '2025-10-20', type: 'maintain', typeText: '日常维保', desc: '更换太阳能板，检查蓄电池', operator: '陈工' }
        ]
      },
      {
        id: 5, name: '虫情监测灯-005', model: 'PEST-Light V2', category: 'other', categoryText: '其他',
        sn: 'PEST-2024-0005', location: '1号果园A区', installDate: '2024-06-12',
        runStatus: 'normal', runStatusText: '运行正常', firmware: 'v1.5.2',
        warrantyEnd: '2026-06-12', maintainCount: 1, lastMaintain: '2026-02-28',
        maintainRecords: [
          { date: '2026-02-28', type: 'maintain', typeText: '日常维保', desc: '更换诱虫灯管，清洁收集盘', operator: '陈工' }
        ]
      },
      {
        id: 6, name: '温湿度传感器-015', model: 'TH-Pro V3', category: 'sensor', categoryText: '传感器',
        sn: 'TH-2024-0015', location: '2号果园B区', installDate: '2024-03-15',
        runStatus: 'normal', runStatusText: '运行正常', firmware: 'v2.1.3',
        warrantyEnd: '2026-03-15', maintainCount: 2, lastMaintain: '2026-04-22',
        maintainRecords: [
          { date: '2026-04-22', type: 'maintain', typeText: '日常维保', desc: '校准温度传感器，更换电池', operator: '陈工' },
          { date: '2025-11-08', type: 'upgrade', typeText: '固件升级', desc: '固件升级至v2.1.3', operator: '陈工' }
        ]
      },
      {
        id: 7, name: '高清摄像头-003', model: 'CAM-1080P Pro', category: 'camera', categoryText: '摄像头',
        sn: 'CAM-2024-0003', location: '1号果园B区', installDate: '2024-05-20',
        runStatus: 'normal', runStatusText: '运行正常', firmware: 'v3.0.1',
        warrantyEnd: '2026-05-20', maintainCount: 1, lastMaintain: '2026-06-04',
        maintainRecords: [
          { date: '2026-06-04', type: 'maintain', typeText: '日常维保', desc: '清洁镜头，画面清晰度恢复正常', operator: '陈工' }
        ]
      },
      {
        id: 8, name: '土壤检测终端-011', model: 'SOIL-Advanced', category: 'terminal', categoryText: '检测终端',
        sn: 'SOIL-2024-0011', location: '3号果园B区', installDate: '2024-02-10',
        runStatus: 'normal', runStatusText: '运行正常', firmware: 'v1.8.5',
        warrantyEnd: '2026-02-10', maintainCount: 3, lastMaintain: '2026-05-15',
        maintainRecords: [
          { date: '2026-05-15', type: 'maintain', typeText: '日常维保', desc: '校准含水量传感器', operator: '陈工' },
          { date: '2026-01-10', type: 'repair', typeText: '故障维修', desc: '更换pH探头', operator: '陈工' },
          { date: '2025-08-20', type: 'maintain', typeText: '日常维保', desc: '日常巡检维护', operator: '陈工' }
        ]
      }
    ],
    filteredDevices: [],
    showDetail: false,
    currentDevice: null
  },

  onLoad() {
    wx.setNavigationBarColor({ frontColor: '#ffffff', backgroundColor: '#0B1929' })
    this.filterDevices()
  },

  onSearchInput(e) {
    this.setData({ searchKey: e.detail.value })
    this.filterDevices()
  },

  onSearch() {
    this.filterDevices()
  },

  onCategoryChange(e) {
    this.setData({ activeCategory: e.currentTarget.dataset.cat })
    this.filterDevices()
  },

  filterDevices() {
    const { allDevices, searchKey, activeCategory } = this.data
    let filtered = allDevices

    if (activeCategory !== 'all') {
      filtered = filtered.filter(d => d.category === activeCategory)
    }

    if (searchKey) {
      const key = searchKey.toLowerCase()
      filtered = filtered.filter(d =>
        d.name.toLowerCase().includes(key) ||
        d.sn.toLowerCase().includes(key)
      )
    }

    this.setData({ filteredDevices: filtered })
  },

  onDeviceTap(e) {
    const id = e.currentTarget.dataset.id
    const device = this.data.allDevices.find(d => d.id === id)
    if (device) {
      this.setData({ showDetail: true, currentDevice: device })
    }
  },

  onCloseDetail() {
    this.setData({ showDetail: false, currentDevice: null })
  }
})
