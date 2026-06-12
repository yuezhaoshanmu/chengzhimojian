// 采购货源·商家
const api = require('../../../utils/api.js')
const app = getApp()

Page({
  data: {
    f: { grade: false, batch: false, retail: false },
    keyword: '',
    sources: []
  },

  onShow() {
    if (typeof this.getTabBar === 'function' && this.getTabBar()) this.getTabBar().init()
    this.loadProducts()
  },

  // 从API加载货源数据
  loadProducts(grade) {
    const params = { type: 'source', status: 'approved', pageSize: 50 }
    if (grade) params.grade = grade
    api.get('/products', params).then(res => {
      const sources = (res.records || []).map(p => ({
        id: p.id,
        name: p.name,
        supplier: p.seller_name || '供应商',
        stock: p.quantity,
        price: p.price,
        grade: p.grade || '中等',
        qualityReport: p.description || '品质保证',
        location: p.origin || '赣州',
        image: api.getImageUrl(p.image)
      }))
      this.setData({ sources })
    }).catch(() => {
      this.setData({ sources: [] })
    })
  },

  onFilter(e) {
    const key = e.currentTarget.dataset.key
    const f = { ...this.data.f, [key]: !this.data.f[key] }
    this.setData({ f })

    // 根据筛选条件加载
    if (f.grade) {
      this.loadProducts('优等')
    } else {
      this.loadProducts()
    }
  },

  onKeywordInput(e) {
    this.setData({ keyword: e.detail.value })
  },

  onSearch() {
    const keyword = this.data.keyword.trim()
    if (!keyword) {
      this.loadProducts()
      return
    }
    api.get('/products', { type: 'source', status: 'approved', pageSize: 50 }).then(res => {
      const sources = (res.records || [])
        .filter(p => p.name.indexOf(keyword) >= 0 || (p.origin || '').indexOf(keyword) >= 0)
        .map(p => ({
          id: p.id,
          name: p.name,
          supplier: p.seller_name || '供应商',
          stock: p.quantity,
          price: p.price,
          grade: p.grade || '中等',
          qualityReport: p.description || '品质保证',
          location: p.origin || '赣州',
          image: api.getImageUrl(p.image)
        }))
      this.setData({ sources })
    }).catch(() => {})
  },

  onBatchOrder(e) {
    const id = e.currentTarget.dataset.id
    const product = this.data.sources.find(s => s.id === id)
    if (!product) return

    wx.showModal({
      title: '批量订货',
      content: `确认采购 ${product.name}？`,
      success: (res) => {
        if (res.confirm) {
          api.post('/orders', {
            product_id: id,
            quantity: 100,
            address: '默认收货地址'
          }).then(() => {
            wx.showToast({ title: '下单成功', icon: 'success' })
          }).catch(() => {})
        }
      }
    })
  },

  onImgError(e) {
    const idx = e.currentTarget.dataset.idx
    this.setData({ [`sources[${idx}].image`]: '' })
  }
})
