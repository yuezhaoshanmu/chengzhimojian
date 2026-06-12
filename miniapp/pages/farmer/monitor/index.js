// pages/farmer/monitor/index.js - 我的实时监控
Page({
  data: {
    cameras: [],
    selectedCameraId: null,
    currentCamera: null,
    previewUrl: '',
    recordings: []
  },

  onLoad() {
    this.loadMockData()
  },

  // 加载模拟数据
  loadMockData() {
    const cameras = [
      { id: 1, name: 'A区-东侧', online: true, plotName: 'A区果园' },
      { id: 2, name: 'A区-西侧', online: true, plotName: 'A区果园' },
      { id: 3, name: 'B区-北侧', online: false, plotName: 'B区果园' },
      { id: 4, name: 'C区-入口', online: true, plotName: 'C区果园' },
      { id: 5, name: 'D区-中央', online: false, plotName: 'D区果园' }
    ]

    const recordings = [
      {
        id: 1,
        cameraName: 'A区-东侧',
        recordTime: '2026-06-06 08:00-10:30',
        duration: '2h30m',
        fileSize: '1.2GB',
        thumbUrl: ''
      },
      {
        id: 2,
        cameraName: 'A区-西侧',
        recordTime: '2026-06-05 14:00-16:00',
        duration: '2h00m',
        fileSize: '980MB',
        thumbUrl: ''
      },
      {
        id: 3,
        cameraName: 'C区-入口',
        recordTime: '2026-06-05 09:00-11:30',
        duration: '2h30m',
        fileSize: '1.1GB',
        thumbUrl: ''
      },
      {
        id: 4,
        cameraName: 'A区-东侧',
        recordTime: '2026-06-04 07:30-12:00',
        duration: '4h30m',
        fileSize: '2.3GB',
        thumbUrl: ''
      }
    ]

    this.setData({ cameras, recordings })

    // 默认选中第一个在线摄像头
    const firstOnline = cameras.find(c => c.online)
    if (firstOnline) {
      this.setData({
        selectedCameraId: firstOnline.id,
        currentCamera: firstOnline,
        previewUrl: 'https://via.placeholder.com/750x420/1E5AAA/FFFFFF?text=Live+Preview'
      })
    }
  },

  // 选择摄像头
  onSelectCamera(e) {
    const id = e.currentTarget.dataset.id
    const camera = this.data.cameras.find(c => c.id === id)
    if (!camera) return

    this.setData({
      selectedCameraId: id,
      currentCamera: camera,
      previewUrl: camera.online
        ? 'https://via.placeholder.com/750x420/1E5AAA/FFFFFF?text=Live+Preview'
        : ''
    })
  },

  // 手动抓拍
  onCapture() {
    if (!this.data.currentCamera || !this.data.currentCamera.online) {
      wx.showToast({ title: '摄像头离线，无法抓拍', icon: 'none' })
      return
    }

    wx.showLoading({ title: '抓拍中...' })

    setTimeout(() => {
      wx.hideLoading()
      wx.showToast({ title: '抓拍成功，已同步后台', icon: 'success' })
    }, 1000)
  },

  // 切换摄像头
  onSwitchCamera() {
    const onlineCameras = this.data.cameras.filter(c => c.online)
    if (onlineCameras.length <= 1) {
      wx.showToast({ title: '暂无其他在线摄像头', icon: 'none' })
      return
    }

    const currentIndex = onlineCameras.findIndex(c => c.id === this.data.selectedCameraId)
    const nextIndex = (currentIndex + 1) % onlineCameras.length
    const nextCamera = onlineCameras[nextIndex]

    this.setData({
      selectedCameraId: nextCamera.id,
      currentCamera: nextCamera,
      previewUrl: 'https://via.placeholder.com/750x420/1E5AAA/FFFFFF?text=Live+Preview'
    })
  },

  // 播放录像
  onPlayRecording(e) {
    const id = e.currentTarget.dataset.id
    wx.showToast({ title: '正在加载录像...', icon: 'none' })
  },

  // 预览加载错误
  onPreviewError() {
    this.setData({
      previewUrl: 'https://via.placeholder.com/750x420/333333/FFFFFF?text=Signal+Lost'
    })
  }
})
