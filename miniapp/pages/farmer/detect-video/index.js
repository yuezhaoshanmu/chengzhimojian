// pages/farmer/detect-video/index.js - 视频AI自测
Page({
  data: {
    videoSrc: '',
    keyframes: [],
    detecting: false,
    report: null,
    historyList: []
  },

  onLoad() {
    this.loadHistory()
  },

  // 拍摄视频
  onRecordVideo() {
    wx.chooseMedia({
      count: 1,
      mediaType: ['video'],
      sourceType: ['camera'],
      maxDuration: 60,
      success: (res) => {
        this.setData({
          videoSrc: res.tempFiles[0].tempFilePath,
          keyframes: [],
          report: null
        })
      }
    })
  },

  // 选择本地视频
  onChooseVideo() {
    wx.chooseMedia({
      count: 1,
      mediaType: ['video'],
      sourceType: ['album'],
      success: (res) => {
        this.setData({
          videoSrc: res.tempFiles[0].tempFilePath,
          keyframes: [],
          report: null
        })
      }
    })
  },

  // 点击关键帧
  onKeyframeTap(e) {
    const index = e.currentTarget.dataset.index
    const keyframe = this.data.keyframes[index]
    if (keyframe && keyframe.timeSeconds) {
      const videoContext = wx.createVideoContext('detectVideo')
      videoContext.seek(keyframe.timeSeconds)
    }
  },

  // 提交视频分析
  onSubmitDetect() {
    if (!this.data.videoSrc) {
      wx.showToast({ title: '请先选择视频', icon: 'none' })
      return
    }

    this.setData({ detecting: true })

    // 模拟视频分析
    setTimeout(() => {
      this.setData({
        detecting: false,
        keyframes: [
          {
            time: '00:05',
            timeSeconds: 5,
            label: '溃疡病',
            imageUrl: 'https://via.placeholder.com/180x120/F56C6C/FFFFFF?text=00:05'
          },
          {
            time: '00:18',
            timeSeconds: 18,
            label: '黄龙病',
            imageUrl: 'https://via.placeholder.com/180x120/E6A23C/FFFFFF?text=00:18'
          },
          {
            time: '00:32',
            timeSeconds: 32,
            label: '炭疽病',
            imageUrl: 'https://via.placeholder.com/180x120/E67E22/FFFFFF?text=00:32'
          },
          {
            time: '00:47',
            timeSeconds: 47,
            label: '畸形果',
            imageUrl: 'https://via.placeholder.com/180x120/1E5AAA/FFFFFF?text=00:47'
          }
        ],
        report: {
          timeSegments: [
            { start: '00:03', end: '00:08', disease: '柑橘溃疡病', confidence: 88, severity: 'high' },
            { start: '00:15', end: '00:22', disease: '柑橘黄龙病', confidence: 62, severity: 'medium' },
            { start: '00:28', end: '00:35', disease: '炭疽病', confidence: 45, severity: 'medium' },
            { start: '00:42', end: '00:50', disease: '红蜘蛛', confidence: 35, severity: 'low' }
          ],
          diseaseStats: [
            { name: '柑橘溃疡病', count: 12, percent: 80, color: '#F56C6C' },
            { name: '柑橘黄龙病', count: 6, percent: 50, color: '#E6A23C' },
            { name: '炭疽病', count: 4, percent: 33, color: '#E67E22' },
            { name: '红蜘蛛', count: 2, percent: 17, color: '#1E5AAA' }
          ],
          fallCount: {
            total: 15,
            diseased: 11,
            natural: 4
          },
          grades: [
            { name: '特级果', percent: 25, color: '#67C23A' },
            { name: '一级果', percent: 35, color: '#1E5AAA' },
            { name: '二级果', percent: 25, color: '#E6A23C' },
            { name: '等外果', percent: 15, color: '#F56C6C' }
          ]
        }
      })
    }, 3000)
  },

  // 加载历史记录
  loadHistory() {
    const historyList = [
      {
        id: 1,
        duration: '0:45',
        summary: '发现溃疡病、炭疽病',
        detectTime: '2026-06-04 15:30',
        diseaseCount: 3,
        fallCount: 8
      },
      {
        id: 2,
        duration: '1:20',
        summary: '红蜘蛛轻度感染',
        detectTime: '2026-06-01 10:15',
        diseaseCount: 1,
        fallCount: 2
      },
      {
        id: 3,
        duration: '0:55',
        summary: '黄龙病疑似、畸形果',
        detectTime: '2026-05-28 09:00',
        diseaseCount: 2,
        fallCount: 5
      }
    ]
    this.setData({ historyList })
  },

  // 查看历史详情
  onHistoryTap(e) {
    const id = e.currentTarget.dataset.id
    wx.showToast({ title: '查看视频报告详情', icon: 'none' })
  }
})
