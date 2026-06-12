// pages/farmer/index/index.js - 农户首页（全屏无卡片版）
const api = require('../../../utils/api.js')
const auth = require('../../../utils/auth.js')

// SVG data URI 生成器
function svgToDataUrl(svgStr) {
    return 'data:image/svg+xml,' + encodeURIComponent(svgStr)
}

// 具象功能图标 - 橙色 #FF7A00
const FEATURE_ICONS = {
    warning: () => `<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 48 48" fill="none"><path d="M24 6L4 42h40L24 6z" stroke="#FF7A00" stroke-width="2.5" stroke-linejoin="round"/><line x1="24" y1="18" x2="24" y2="28" stroke="#D32F2F" stroke-width="3" stroke-linecap="round"/><circle cx="24" cy="34" r="2" fill="#D32F2F"/></svg>`,
    camera: () => `<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 48 48" fill="none"><rect x="4" y="12" width="40" height="28" rx="4" stroke="#FF7A00" stroke-width="2.5"/><circle cx="24" cy="26" r="8" stroke="#FF7A00" stroke-width="2.5"/><circle cx="24" cy="26" r="3" fill="#FF7A00"/><path d="M16 12l2-4h12l2 4" stroke="#FF7A00" stroke-width="2.5" stroke-linejoin="round"/></svg>`,
    yield: () => `<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 48 48" fill="none"><path d="M24 4c0 12-14 16-14 28 0 4 4 8 14 8s14-4 14-8C38 20 24 16 24 4z" stroke="#FF7A00" stroke-width="2.5"/><path d="M24 20c0 8-8 12-8 18" stroke="#FF7A00" stroke-width="2" stroke-linecap="round"/><circle cx="28" cy="30" r="3" fill="#FF7A00" opacity="0.5"/><circle cx="20" cy="34" r="2.5" fill="#FF7A00" opacity="0.5"/></svg>`,
    video: () => `<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 48 48" fill="none"><rect x="4" y="12" width="28" height="24" rx="3" stroke="#FF7A00" stroke-width="2.5"/><path d="M32 18l10-4v20l-10-4z" stroke="#FF7A00" stroke-width="2.5" stroke-linejoin="round"/><circle cx="18" cy="24" r="4" stroke="#FF7A00" stroke-width="2"/></svg>`,
    wrench: () => `<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 48 48" fill="none"><path d="M28 8a10 10 0 0 1 12 12l-6 6-12-12 6-6z" stroke="#FF7A00" stroke-width="2.5" stroke-linejoin="round"/><path d="M22 14L8 28l-2 8 8-2 14-14" stroke="#FF7A00" stroke-width="2.5" stroke-linejoin="round"/><line x1="8" y1="28" x2="14" y2="34" stroke="#FF7A00" stroke-width="2.5" stroke-linecap="round"/></svg>`,
    map: () => `<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 48 48" fill="none"><path d="M6 10l12-4 12 4 12-4v32l-12 4-12-4-12 4z" stroke="#4CAF50" stroke-width="2.5" stroke-linejoin="round"/><path d="M18 6v32M30 10v32" stroke="#4CAF50" stroke-width="2"/><circle cx="24" cy="22" r="3" fill="#4CAF50"/></svg>`
}

// 快捷按钮白色图标
const QUICK_ICONS = {
    camera: () => `<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40" viewBox="0 0 40 40" fill="none"><rect x="3" y="10" width="34" height="22" rx="3" stroke="#FFF" stroke-width="2"/><circle cx="20" cy="21" r="6" stroke="#FFF" stroke-width="2"/><circle cx="20" cy="21" r="2" fill="#FFF"/></svg>`,
    bell: () => `<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40" viewBox="0 0 40 40" fill="none"><path d="M20 6c-5 0-9 4-9 9v6l-3 4h24l-3-4v-6c0-5-4-9-9-9z" stroke="#FFF" stroke-width="2"/><path d="M16 29a4 4 0 0 0 8 0" stroke="#FFF" stroke-width="2"/></svg>`,
    monitor: () => `<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40" viewBox="0 0 40 40" fill="none"><rect x="5" y="7" width="30" height="20" rx="2" stroke="#FFF" stroke-width="2"/><line x1="15" y1="33" x2="25" y2="33" stroke="#FFF" stroke-width="2" stroke-linecap="round"/><line x1="20" y1="27" x2="20" y2="33" stroke="#FFF" stroke-width="2"/></svg>`
}

// 农事建议数据（按月份）
const FARM_ADVICE = {
    1: '防冻保暖', 2: '修剪清园', 3: '施春肥', 4: '病虫害防治',
    5: '保花保果', 6: '防涝排水', 7: '防旱防虫', 8: '防台风防虫',
    9: '施秋肥', 10: '采摘准备', 11: '采摘储运', 12: '冬季管理'
}

Page({
    data: {
        userInfo: null,
        orchardSummary: { area: 0, treeCount: 0, variety: '赣南脐橙' },
        farmAdvice: '今日适宜：打药/施肥',
        dashboard: {
            deviceRate: '--',
            offlineCount: 0,
            unhandledAlerts: 0,
            weeklyYield: '--',
            lastDetectTime: '暂无'
        },
        features: [
            { name: 'AI预警', url: '/pages/farmer/warnings/index', iconSrc: '' },
            { name: '图片检测', url: '/pages/farmer/detect-image/index', iconSrc: '' },
            { name: '产量预测', url: '/pages/farmer/growth/index', iconSrc: '' },
            { name: '视频检测', url: '/pages/farmer/detect-video/index', iconSrc: '' },
            { name: '设备报修', url: '/pages/farmer/device-repair/index', iconSrc: '' },
            { name: '果园地图', url: '/pages/farmer/orchard/index', iconSrc: '' }
        ],
        quickIconCamera: '',
        quickIconBell: '',
        quickIconMonitor: '',
        recentDetections: []
    },

    onShow() {
        wx.setNavigationBarColor({ frontColor: '#ffffff', backgroundColor: '#FF7A00' })
        if (typeof this.getTabBar === 'function' && this.getTabBar()) {
            this.getTabBar().init()
        }
        this.loadUserInfo()
        this.loadOrchardData()
        this.loadDashboardData()
        this.loadRecentDetections()
        this.initIcons()
        this.updateFarmAdvice()
    },

    loadUserInfo() {
        const userInfo = auth.getUserInfo()
        this.setData({ userInfo })
    },

    initIcons() {
        const iconNames = ['warning', 'camera', 'yield', 'video', 'wrench', 'map']
        const features = this.data.features.map((f, i) => ({
            ...f,
            iconSrc: svgToDataUrl(FEATURE_ICONS[iconNames[i]]())
        }))
        this.setData({
            features,
            quickIconCamera: svgToDataUrl(QUICK_ICONS.camera()),
            quickIconBell: svgToDataUrl(QUICK_ICONS.bell()),
            quickIconMonitor: svgToDataUrl(QUICK_ICONS.monitor())
        })
    },

    updateFarmAdvice() {
        const month = new Date().getMonth() + 1
        const advice = FARM_ADVICE[month] || '田间管理'
        this.setData({ farmAdvice: '今日适宜：' + advice })
    },

    async loadOrchardData() {
        try {
            const data = await api.get('/orchards')
            const items = Array.isArray(data) ? data : (data.items || data.records || [])
            let totalArea = 0
            let totalTrees = 0
            items.forEach(item => {
                totalArea += parseFloat(item.area) || 0
                totalTrees += parseInt(item.tree_count) || 0
            })
            this.setData({
                orchardSummary: { area: totalArea.toFixed(1), treeCount: totalTrees, variety: '赣南脐橙' }
            })
        } catch (err) {
            this.setData({
                orchardSummary: { area: '0', treeCount: 0, variety: '赣南脐橙' }
            })
        }
    },

    async loadDashboardData() {
        const dashboard = {
            deviceRate: '--',
            offlineCount: 0,
            unhandledAlerts: 0,
            weeklyYield: '--',
            lastDetectTime: '暂无'
        }

        try {
            const realtimeData = await api.get('/alert/realtime')
            if (realtimeData) {
                const online = realtimeData.online_devices || 0
                const total = realtimeData.total_devices || 0
                dashboard.offlineCount = total - online
                dashboard.deviceRate = total > 0 ? ((online / total) * 100).toFixed(0) + '%' : '0%'
                dashboard.unhandledAlerts = realtimeData.unhandled_alerts || 0
            }
        } catch (err) { /* 忽略 */ }

        try {
            const orchards = await api.get('/orchards')
            const items = Array.isArray(orchards) ? orchards : (orchards.items || orchards.records || [])
            if (items.length > 0) {
                const predData = await api.get('/growth/prediction/' + items[0].id)
                if (predData && predData.yield_estimate) {
                    // 产量预测值修正为合理数值（斤/亩 * 亩数）
                    const yieldPerMu = parseFloat(predData.yield_estimate) || 0
                    const totalArea = parseFloat(items[0].area) || 0
                    dashboard.weeklyYield = yieldPerMu > 0 ? Math.round(yieldPerMu * (totalArea > 0 ? totalArea : 1)) : '--'
                }
            }
        } catch (err) { /* 忽略 */ }

        try {
            const detectRecords = await api.get('/detection/records', { pageSize: 1 })
            const records = detectRecords.records || detectRecords.items || []
            if (records.length > 0) {
                const lastTime = records[0].created_at || records[0].detect_time
                if (lastTime) {
                    dashboard.lastDetectTime = this.formatTimeAgo(lastTime)
                }
            }
        } catch (err) { /* 忽略 */ }

        this.setData({ dashboard })
    },

    async loadRecentDetections() {
        try {
            const data = await api.get('/detection/records', { pageSize: 3 })
            const records = data.records || data.items || []
            const recentDetections = records.map(r => {
                const riskLevel = this.getRiskLevel(r)
                const riskLabel = this.getRiskLabel(riskLevel)
                return {
                    id: r.id,
                    detectType: r.pest_type ? '病虫害检测' : (r.grade ? '品质检测' : 'AI检测'),
                    summary: r.pest_type ? ('发现' + r.pest_type + '，置信度' + (r.confidence ? (r.confidence * 100).toFixed(0) : '0') + '%') : (r.grade ? ('等级：' + r.grade) : '检测完成'),
                    riskLevel,
                    riskLabel,
                    timeStr: r.created_at ? this.formatTime(r.created_at) : ''
                }
            })
            this.setData({ recentDetections })
        } catch (err) {
            this.setData({ recentDetections: [] })
        }
    },

    getRiskLevel(record) {
        if (record.is_anomalous) return 'high'
        if (record.pest_type) return 'low'
        return 'normal'
    },

    getRiskLabel(level) {
        const map = { normal: '正常', low: '低风险', high: '高风险' }
        return map[level] || '正常'
    },

    formatTime(dateStr) {
        if (!dateStr) return ''
        const d = new Date(dateStr)
        const month = (d.getMonth() + 1).toString().padStart(2, '0')
        const day = d.getDate().toString().padStart(2, '0')
        const hour = d.getHours().toString().padStart(2, '0')
        const min = d.getMinutes().toString().padStart(2, '0')
        return month + '-' + day + ' ' + hour + ':' + min
    },

    formatTimeAgo(dateStr) {
        if (!dateStr) return '暂无'
        const now = new Date()
        const d = new Date(dateStr)
        const diff = Math.floor((now - d) / 1000)
        if (diff < 3600) return Math.floor(diff / 60) + '分钟前'
        if (diff < 86400) return Math.floor(diff / 3600) + '小时前'
        if (diff < 604800) return Math.floor(diff / 86400) + '天前'
        return this.formatTime(dateStr)
    },

    onFeatureTap(e) {
        const url = e.currentTarget.dataset.url
        wx.navigateTo({ url })
    },

    onQuickDetect() {
        wx.navigateTo({ url: '/pages/farmer/detect-image/index' })
    },

    onQuickWarning() {
        wx.navigateTo({ url: '/pages/farmer/warnings/index' })
    },

    onQuickMonitor() {
        wx.navigateTo({ url: '/pages/farmer/monitor/index' })
    },

    onDetectionTap(e) {
        const id = e.currentTarget.dataset.id
        wx.navigateTo({ url: '/pages/farmer/result/index?id=' + id })
    },

    onViewAllDetections() {
        wx.navigateTo({ url: '/pages/farmer/warnings/index' })
    }
})
