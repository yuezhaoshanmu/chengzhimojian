// pages/farmer/result/index.js - 检测结果页
const api = require('../../../utils/api.js')

Page({
    data: {
        recordId: '',
        type: 'pest',
        record: null,
        loading: true
    },

    onLoad(options) {
        const recordId = options.recordId || options.id || ''
        this.setData({
            recordId: recordId,
            type: options.type || 'pest'
        })
        if (recordId) {
            this.loadRecord()
        } else {
            this.setData({ loading: false })
        }
    },

    // 加载检测记录详情
    async loadRecord() {
        try {
            const data = await api.get('/detection/records/' + this.data.recordId, {
                type: this.data.type
            })
            const imageUrl = data.image_path ? api.getImageUrl(data.image_path) : ''
            const annotatedPath = data.annotated_image_url || data.annotated_image || data.result_path || ''
            const annotatedImageUrl = annotatedPath ? api.getImageUrl(annotatedPath) : ''
            // 在JS中计算好百分比值，WXML不支持.toFixed()
            data.confidencePercent = data.confidence ? (data.confidence * 100).toFixed(1) : '0'
            this.setData({ record: data, imageUrl, annotatedImageUrl, loading: false })
        } catch (err) {
            this.setData({ loading: false })
        }
    },

    // 发布品质货源
    onPublishProduct() {
        wx.navigateTo({
            url: '/pages/farmer/orchard/index?action=publish'
        })
    }
})
