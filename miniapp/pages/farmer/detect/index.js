// pages/farmer/detect/index.js - 快速检测页
const api = require('../../../utils/api.js')
const auth = require('../../../utils/auth.js')

// SVG data URI 生成器
function svgToDataUrl(svgStr) {
    return 'data:image/svg+xml,' + encodeURIComponent(svgStr)
}

// 引导区图标 - 橙色相机+叶片
const GUIDE_ICON = svgToDataUrl(`<svg xmlns="http://www.w3.org/2000/svg" width="60" height="60" viewBox="0 0 60 60" fill="none"><rect x="8" y="16" width="44" height="30" rx="4" stroke="#FF7A00" stroke-width="2.5"/><circle cx="30" cy="31" r="9" stroke="#FF7A00" stroke-width="2.5"/><circle cx="30" cy="31" r="3" fill="#FF7A00"/><path d="M20 16l3-6h14l3 6" stroke="#FF7A00" stroke-width="2.5" stroke-linejoin="round"/><path d="M46 38c-2 6-8 12-16 12s-14-6-16-12" stroke="#FFB74D" stroke-width="2" stroke-linecap="round" opacity="0.6"/></svg>`)

// 按钮图标
const ICON_CAMERA_WHITE = svgToDataUrl(`<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 20 20" fill="none"><rect x="2" y="5" width="16" height="11" rx="2" stroke="#FFF" stroke-width="1.5"/><circle cx="10" cy="10.5" r="3.5" stroke="#FFF" stroke-width="1.5"/><circle cx="10" cy="10.5" r="1" fill="#FFF"/></svg>`)

const ICON_ALBUM_ORANGE = svgToDataUrl(`<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 20 20" fill="none"><rect x="2" y="2" width="16" height="16" rx="2" stroke="#FF7A00" stroke-width="1.5"/><circle cx="7" cy="7" r="2" stroke="#FF7A00" stroke-width="1.5"/><path d="M2 14l4-4 3 3 3-4 6 5" stroke="#FF7A00" stroke-width="1.5" stroke-linejoin="round"/></svg>`)

// 检测类型图标
const ICON_PEST_ORANGE = svgToDataUrl(`<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 18 18" fill="none"><path d="M9 2L3 14h12L9 2z" stroke="#FF7A00" stroke-width="1.5" stroke-linejoin="round"/><line x1="9" y1="7" x2="9" y2="10" stroke="#FF7A00" stroke-width="1.5" stroke-linecap="round"/><circle cx="9" cy="12" r="0.8" fill="#FF7A00"/></svg>`)

const ICON_PEST_WHITE = svgToDataUrl(`<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 18 18" fill="none"><path d="M9 2L3 14h12L9 2z" stroke="#FFF" stroke-width="1.5" stroke-linejoin="round"/><line x1="9" y1="7" x2="9" y2="10" stroke="#FFF" stroke-width="1.5" stroke-linecap="round"/><circle cx="9" cy="12" r="0.8" fill="#FFF"/></svg>`)

const ICON_QUALITY_ORANGE = svgToDataUrl(`<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 18 18" fill="none"><circle cx="9" cy="9" r="7" stroke="#FF7A00" stroke-width="1.5"/><path d="M9 4c0 4-5 6-5 10" stroke="#FF7A00" stroke-width="1.5" stroke-linecap="round"/><circle cx="11" cy="8" r="1.5" fill="#FF7A00" opacity="0.5"/></svg>`)

const ICON_QUALITY_WHITE = svgToDataUrl(`<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 18 18" fill="none"><circle cx="9" cy="9" r="7" stroke="#FFF" stroke-width="1.5"/><path d="M9 4c0 4-5 6-5 10" stroke="#FFF" stroke-width="1.5" stroke-linecap="round"/><circle cx="11" cy="8" r="1.5" fill="#FFF" opacity="0.5"/></svg>`)

Page({
    data: {
        detectType: 'pest',
        orchards: [],
        selectedOrchard: null,
        orchardIndex: 0,
        uploading: false,
        guideIconSrc: GUIDE_ICON,
        iconCameraWhite: ICON_CAMERA_WHITE,
        iconAlbumOrange: ICON_ALBUM_ORANGE,
        iconPestOrange: ICON_PEST_ORANGE,
        iconPestWhite: ICON_PEST_WHITE,
        iconQualityOrange: ICON_QUALITY_ORANGE,
        iconQualityWhite: ICON_QUALITY_WHITE
    },

    onLoad(options) {
        if (options.type) {
            this.setData({ detectType: options.type })
        }
    },

    onShow() {
        wx.setNavigationBarColor({ frontColor: '#ffffff', backgroundColor: '#FF7A00' })
        if (typeof this.getTabBar === 'function' && this.getTabBar()) {
            this.getTabBar().init()
        }
        this.loadOrchards()
    },

    async loadOrchards() {
        try {
            const data = await api.get('/orchards')
            const orchards = Array.isArray(data) ? data : (data.items || data.records || [])
            this.setData({ orchards })
            if (orchards.length > 0) {
                if (!this.data.selectedOrchard || !orchards.find(o => o.id === this.data.selectedOrchard)) {
                    this.setData({ selectedOrchard: orchards[0].id, orchardIndex: 0 })
                }
            } else {
                this.setData({ selectedOrchard: null })
            }
        } catch (err) {
            // 忽略
        }
    },

    onSwitchType(e) {
        const type = e.currentTarget.dataset.type
        this.setData({ detectType: type })
    },

    onOrchardChange(e) {
        const index = e.detail.value
        this.setData({
            orchardIndex: index,
            selectedOrchard: this.data.orchards[index].id
        })
    },

    onGoAddOrchard() {
        wx.switchTab({ url: '/pages/farmer/orchard/index' })
    },

    onTakePhoto() {
        this.chooseAndUpload('camera')
    },

    onChooseFromAlbum() {
        this.chooseAndUpload('album')
    },

    chooseAndUpload(sourceType) {
        if (!this.data.selectedOrchard) {
            wx.showModal({
                title: '提示',
                content: '请先关联果园才能进行检测，是否前往添加？',
                confirmText: '去添加',
                success: (res) => {
                    if (res.confirm) {
                        wx.switchTab({ url: '/pages/farmer/orchard/index' })
                    }
                }
            })
            return
        }

        wx.chooseImage({
            count: 1,
            sizeType: ['compressed'],
            sourceType: [sourceType],
            success: (res) => {
                const filePath = res.tempFilePaths[0]
                this.uploadImage(filePath)
            }
        })
    },

    async uploadImage(filePath) {
        this.setData({ uploading: true })
        try {
            const url = this.data.detectType === 'pest' ? '/detection/pest' : '/detection/quality'
            const data = await api.upload(url, filePath, 'image', {
                orchard_id: this.data.selectedOrchard
            })
            wx.showToast({ title: '检测完成', icon: 'success' })
            setTimeout(() => {
                wx.navigateTo({
                    url: '/pages/farmer/result/index?recordId=' + data.id + '&type=' + this.data.detectType
                })
            }, 1000)
        } catch (err) {
            // 错误已在api中处理
        } finally {
            this.setData({ uploading: false })
        }
    }
})
