// pages/farmer/detect-image/index.js - 图片AI自测
const api = require('../../../utils/api.js')

Page({
  data: {
    imageList: [],
    detecting: false,
    detectResult: null,
    historyList: [],
    orchards: [],
    selectedOrchard: null,
    orchardIndex: 0,
    historyPage: 1,
    historyHasMore: true
  },

  onLoad() {
    this.loadOrchards()
    this.loadHistory()
  },

  // 加载果园列表
  async loadOrchards() {
    try {
      const data = await api.get('/orchards')
      const orchards = Array.isArray(data) ? data : (data.items || data.records || [])
      this.setData({ orchards })
      if (orchards.length > 0) {
        this.setData({ selectedOrchard: orchards[0].id, orchardIndex: 0 })
      }
    } catch (err) {
      // 忽略
    }
  },

  // 选择果园
  onOrchardChange(e) {
    const index = e.detail.value
    this.setData({
      orchardIndex: index,
      selectedOrchard: this.data.orchards[index].id
    })
  },

  // 拍照上传
  onTakePhoto() {
    wx.chooseMedia({
      count: 1,
      mediaType: ['image'],
      sourceType: ['camera'],
      success: (res) => {
        const tempFiles = res.tempFiles.map(f => f.tempFilePath)
        this.setData({
          imageList: [...this.data.imageList, ...tempFiles].slice(0, 9)
        })
      }
    })
  },

  // 相册选取
  onChooseFromAlbum() {
    const remaining = 9 - this.data.imageList.length
    if (remaining <= 0) {
      wx.showToast({ title: '最多选择9张图片', icon: 'none' })
      return
    }
    wx.chooseMedia({
      count: remaining,
      mediaType: ['image'],
      sourceType: ['album'],
      success: (res) => {
        const tempFiles = res.tempFiles.map(f => f.tempFilePath)
        this.setData({
          imageList: [...this.data.imageList, ...tempFiles].slice(0, 9)
        })
      }
    })
  },

  // 批量选取
  onBatchChoose() {
    const remaining = 9 - this.data.imageList.length
    if (remaining <= 0) {
      wx.showToast({ title: '最多选择9张图片', icon: 'none' })
      return
    }
    wx.chooseMedia({
      count: remaining,
      mediaType: ['image'],
      sourceType: ['album', 'camera'],
      success: (res) => {
        const tempFiles = res.tempFiles.map(f => f.tempFilePath)
        this.setData({
          imageList: [...this.data.imageList, ...tempFiles].slice(0, 9)
        })
      }
    })
  },

  // 预览图片
  onPreviewImage(e) {
    const index = e.currentTarget.dataset.index
    wx.previewImage({
      current: this.data.imageList[index],
      urls: this.data.imageList
    })
  },

  // 移除图片
  onRemoveImage(e) {
    const index = e.currentTarget.dataset.index
    const imageList = [...this.data.imageList]
    imageList.splice(index, 1)
    this.setData({ imageList })
  },

  // 提交检测 - 逐张上传到病虫害检测API
  async onSubmitDetect() {
    if (this.data.imageList.length === 0) {
      wx.showToast({ title: '请先选择图片', icon: 'none' })
      return
    }
    if (!this.data.selectedOrchard) {
      wx.showToast({ title: '请先选择关联果园', icon: 'none' })
      return
    }

    this.setData({ detecting: true, detectResult: null })

    try {
      // 逐张上传检测
      const results = []
      for (let i = 0; i < this.data.imageList.length; i++) {
        const filePath = this.data.imageList[i]
        const data = await api.upload('/detection/pest', filePath, 'image', {
          orchard_id: this.data.selectedOrchard
        })
        results.push(data)
      }

      // 汇总检测结果
      const detectResult = this.buildDetectResult(results)
      this.setData({ detectResult })

      // 刷新历史记录
      this.loadHistory()
    } catch (err) {
      // 错误已在api中处理
    } finally {
      this.setData({ detecting: false })
    }
  },

  // 根据API返回数据构建检测结果展示
  buildDetectResult(results) {
    // 汇总所有病虫害类型
    const pestMap = {}
    let anomalousCount = 0
    let lastImagePath = ''
    let lastAnnotatedPath = ''

    results.forEach(r => {
      const pestName = r.pest_type || '未知'
      const conf = Math.round((r.confidence || 0) * 100)
      if (!pestMap[pestName]) {
        pestMap[pestName] = conf
      } else {
        pestMap[pestName] = Math.max(pestMap[pestName], conf)
      }
      if (r.is_anomalous) {
        anomalousCount++
      }
      if (r.image_path) {
        lastImagePath = r.image_path
      }
      if (r.annotated_image_url || r.annotated_image || r.result_path) {
        lastAnnotatedPath = r.annotated_image_url || r.annotated_image || r.result_path
      }
    })

    // 转为数组并按置信度排序
    const diseases = Object.keys(pestMap).map(name => ({
      name: name,
      probability: pestMap[name]
    })).sort((a, b) => b.probability - a.probability)

    return {
      annotatedImage: lastAnnotatedPath ? api.getImageUrl(lastAnnotatedPath) : (lastImagePath ? api.getImageUrl(lastImagePath) : ''),
      diseases: diseases,
      anomalousCount: anomalousCount,
      rawResults: results
    }
  },

  // 加载历史记录
  async loadHistory() {
    try {
      const data = await api.get('/detection/records', {
        type: 'pest',
        page: 1,
        pageSize: 10
      })
      // 兼容不同的返回格式
      const records = Array.isArray(data) ? data : (data.items || data.records || data.list || [])
      const historyList = records.map(r => ({
        id: r.id,
        thumbUrl: api.getImageUrl(r.image_path),
        pestType: r.pest_type || '未知',
        confidence: Math.round((r.confidence || 0) * 100),
        detectTime: r.created_at || '',
        isAnomalous: r.is_anomalous || false,
        orchardName: r.orchard_name || ''
      }))
      this.setData({ historyList })
    } catch (err) {
      // 忽略
    }
  },

  // 查看历史详情 - 跳转到结果页
  onHistoryTap(e) {
    const id = e.currentTarget.dataset.id
    wx.navigateTo({
      url: '/pages/farmer/result/index?recordId=' + id + '&type=pest'
    })
  }
})
