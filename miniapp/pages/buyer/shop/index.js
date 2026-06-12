// pages/buyer/shop/index.js — 店铺管理（零售模式）
const api = require('../../../utils/api.js')

Page({
  data: {
    shopInfo: {
      name: '橙香阁·赣南脐橙专营',
      isOpen: true,
      onSale: 0,
      todayOrders: 15,
      todayRevenue: '1,280'
    },
    funcTab: 'add',
    categories: ['鲜果直发', '礼盒装', '尝鲜装', '精品果', '有机果'],
    form: {
      name: '',
      categoryIndex: 0,
      price: '',
      spec: '',
      stock: '',
      images: [1],
      desc: ''
    },
    products: []
  },

  onLoad() { this.loadProducts() },

  async loadProducts() {
    try {
      const res = await api.get('/products', { type: 'goods', status: 'approved', pageSize: 50 })
      const items = res && (res.records || res.items) || []
      const products = items.map(p => ({
        id: p.id,
        name: p.name,
        spec: p.unit || '份',
        price: p.price,
        stock: p.quantity,
        image: api.getImageUrl(p.image)
      }))
      this.setData({ products, 'shopInfo.onSale': products.length })
    } catch (err) {
      console.error('加载商品失败', err)
    }
  },

  onToggleShop() {
    this.setData({ 'shopInfo.isOpen': !this.data.shopInfo.isOpen })
    wx.showToast({ title: this.data.shopInfo.isOpen ? '已开业' : '已打烊', icon: 'success' })
  },

  onFuncTab(e) { this.setData({ funcTab: e.currentTarget.dataset.tab }) },

  onFormInput(e) {
    const field = e.currentTarget.dataset.field
    this.setData({ [`form.${field}`]: e.detail.value })
  },

  onCategoryPick(e) {
    this.setData({ 'form.categoryIndex': e.detail.value })
  },

  onAddImage() {
    wx.showToast({ title: '选择图片', icon: 'none' })
  },

  onSubmitProduct() {
    const { form } = this.data
    if (!form.name) { wx.showToast({ title: '请输入商品名称', icon: 'none' }); return }
    if (!form.price) { wx.showToast({ title: '请输入售价', icon: 'none' }); return }
    if (!form.stock) { wx.showToast({ title: '请输入库存', icon: 'none' }); return }
    wx.showToast({ title: '上架成功', icon: 'success' })
    this.setData({
      form: { name: '', categoryIndex: 0, price: '', spec: '', stock: '', images: [1], desc: '' }
    })
  },

  onEditProduct(e) { wx.showToast({ title: '编辑商品', icon: 'none' }) },
  onOffShelf(e) {
    wx.showModal({
      title: '确认下架', content: '确定下架该商品？',
      success: r => { if (r.confirm) wx.showToast({ title: '已下架', icon: 'success' }) }
    })
  },

  onStockMinus(e) {
    const id = e.currentTarget.dataset.id
    const products = this.data.products.map(p => {
      if (p.id === id && p.stock > 0) p.stock--
      return p
    })
    this.setData({ products })
  },

  onStockPlus(e) {
    const id = e.currentTarget.dataset.id
    const products = this.data.products.map(p => {
      if (p.id === id) p.stock++
      return p
    })
    this.setData({ products })
  },

  onEditPrice(e) { wx.showToast({ title: '修改价格', icon: 'none' }) }
})
