// pages/farmer/orchard/index.js - 我的果园
const api = require('../../../utils/api.js')

Page({
    data: {
        orchards: [],
        showAdd: false,
        form: { name: '', area: '', tree_count: '', location: '', address: '' },
        showDetail: false,
        currentOrchard: null,
        submitting: false
    },

    onShow() {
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
        } catch (err) {
            console.error('加载果园失败:', err)
        }
    },

    onFormInput(e) {
        const field = e.currentTarget.dataset.field
        const value = e.detail.value
        this.setData({ ['form.' + field]: value })
    },

    onShowAdd() {
        this.setData({
            showAdd: true,
            form: { name: '', area: '', tree_count: '', location: '', address: '' },
            submitting: false
        })
    },

    onHideAdd() {
        if (this.data.submitting) return
        this.setData({ showAdd: false })
    },

    onMaskTap() {
        this.onHideAdd()
    },

    onPreventBubble() { },

    onPreventMove() { },

    async onSubmitAdd() {
        const { name, area, tree_count, location, address } = this.data.form
        if (!name || !name.trim()) {
            wx.showToast({ title: '请输入果园名称', icon: 'none' })
            return
        }
        this.setData({ submitting: true })
        try {
            await api.post('/orchards', {
                name: name.trim(),
                area: parseFloat(area) || 0,
                tree_count: parseInt(tree_count) || 0,
                location: location || '',
                address: address || ''
            })
            wx.showToast({ title: '添加成功', icon: 'success' })
            this.setData({ showAdd: false, submitting: false })
            this.loadOrchards()
        } catch (err) {
            this.setData({ submitting: false })
            console.error('添加果园失败:', err)
        }
    },

    async onViewDetail(e) {
        const id = e.currentTarget.dataset.id
        // 先从列表数据中查找
        const found = this.data.orchards.find(o => o.id === id)
        if (found) {
            this.setData({ showDetail: true, currentOrchard: found })
        }
    },

    onHideDetail() {
        this.setData({ showDetail: false })
    }
})
