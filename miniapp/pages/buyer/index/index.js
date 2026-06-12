// pages/buyer/index/index.js — 货源市场首页（拼多多风格）
const api = require('../../../utils/api.js')

Page({
  data: {
    keyword: '',
    activeTab: 'recommend',
    filterQuality: '',
    filterQualityLabel: '品质等级',
    filterOrigin: '',
    filterOriginLabel: '产地',
    filterPrice: '',
    filterPriceLabel: '价格区间',
    showFilterPanel: false,
    filterType: '',
    filterSelection: '',
    filterOptions: [],
    sources: [],
    page: 1,
    hasMore: true
  },

  onShow() {
    if (typeof this.getTabBar === 'function' && this.getTabBar()) this.getTabBar().init()
    this.setData({ page: 1, hasMore: true, sources: [] })
    this.loadSources()
  },

  onPullDownRefresh() {
    this.setData({ page: 1, sources: [] })
    this.loadSources()
    wx.stopPullDownRefresh()
  },

  onInput(e) { this.setData({ keyword: e.detail.value }) },
  onSearch() { this.setData({ page: 1, sources: [] }); this.loadSources() },

  onTabTap(e) {
    const tab = e.currentTarget.dataset.tab
    this.setData({ activeTab: tab, page: 1, sources: [] })
    this.loadSources()
  },

  onFilterTap(e) {
    const type = e.currentTarget.dataset.type
    let options = []
    if (type === 'quality') {
      options = [
        { label: '全部品质', value: '' },
        { label: '优等果', value: '优等' },
        { label: '中等果', value: '中等' },
        { label: '次果', value: '次果' }
      ]
    } else if (type === 'origin') {
      options = [
        { label: '全部产地', value: '' },
        { label: '信丰县', value: '信丰' },
        { label: '安远县', value: '安远' },
        { label: '寻乌县', value: '寻乌' },
        { label: '瑞金市', value: '瑞金' }
      ]
    } else if (type === 'price') {
      options = [
        { label: '全部价格', value: '' },
        { label: '3元以下', value: 'low' },
        { label: '3-6元', value: 'mid' },
        { label: '6元以上', value: 'high' }
      ]
    }
    this.setData({
      showFilterPanel: true,
      filterType: type,
      filterOptions: options,
      filterSelection: type === 'quality' ? this.data.filterQuality : type === 'origin' ? this.data.filterOrigin : this.data.filterPrice
    })
  },

  onFilterSelect(e) {
    const value = e.currentTarget.dataset.value
    const label = this.data.filterOptions.find(o => o.value === value).label
    const type = this.data.filterType
    const updates = { showFilterPanel: false, page: 1, sources: [] }
    if (type === 'quality') {
      updates.filterQuality = value
      updates.filterQualityLabel = value ? label : '品质等级'
    } else if (type === 'origin') {
      updates.filterOrigin = value
      updates.filterOriginLabel = value ? label : '产地'
    } else if (type === 'price') {
      updates.filterPrice = value
      updates.filterPriceLabel = value ? label : '价格区间'
    }
    this.setData(updates)
    this.loadSources()
  },

  onCloseFilter() { this.setData({ showFilterPanel: false }) },

  onResetFilter() {
    this.setData({
      activeTab: 'recommend',
      filterQuality: '', filterQualityLabel: '品质等级',
      filterOrigin: '', filterOriginLabel: '产地',
      filterPrice: '', filterPriceLabel: '价格区间',
      showFilterPanel: false,
      page: 1, sources: []
    })
    this.loadSources()
  },

  async loadSources() {
    try {
      const params = { type: 'source', status: 'approved', pageSize: 20, page: this.data.page }
      if (this.data.keyword) params.keyword = this.data.keyword
      if (this.data.filterQuality) params.grade = this.data.filterQuality
      if (this.data.filterOrigin) params.origin = this.data.filterOrigin
      const res = await api.get('/products', params)
      const gradeClassMap = { '优等': 'grade-premium', '中等': 'grade-medium', '次果': 'grade-low' }
      const items = res && (res.records || res.items) || []
      const newSources = items.map(p => ({
        id: p.id,
        origin: p.origin || '赣州',
        farmer: p.seller_name || '农户',
        grade: p.grade ? p.grade + '果' : '中等果',
        gradeClass: gradeClassMap[p.grade] || 'grade-medium',
        variety: p.name,
        quantity: p.quantity,
        price: p.price,
        image: api.getImageUrl(p.image)
      }))
      const sources = this.data.page === 1 ? newSources : this.data.sources.concat(newSources)
      this.setData({ sources, hasMore: items.length >= 20 })
    } catch (err) {
      console.error('加载货源失败', err)
    }
  },

  onLoadMore() {
    if (!this.data.hasMore) return
    this.setData({ page: this.data.page + 1 })
    this.loadSources()
  },

  onSourceTap(e) {
    const id = e.currentTarget.dataset.id
    wx.navigateTo({ url: '/pages/buyer/product-detail/index?id=' + id })
  },

  onQuickOrder(e) {
    wx.showToast({ title: '下单成功', icon: 'success' })
  }
})
