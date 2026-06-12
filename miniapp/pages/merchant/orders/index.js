const api = require('../../../utils/api.js')
const app = getApp()

Page({
  data: {
    tab: 'all',
    orders: [],
    orderSummary: { total: 0, pending: 0, completed: 0 }
  },

  onShow() {
    if (typeof this.getTabBar === 'function' && this.getTabBar()) this.getTabBar().init()
    this.loadOrders()
  },

  loadOrders() {
    api.get('/orders', { role: 'seller', pageSize: 50 }).then(res => {
      const orders = (res.records || []).map(o => ({
        ...o,
        product_image: api.getImageUrl(o.product_image)
      }))
      const pending = orders.filter(o => o.status === 'pending').length
      const completed = orders.filter(o => o.status === 'completed').length
      this.setData({
        orders,
        'orderSummary.total': orders.length,
        'orderSummary.pending': pending,
        'orderSummary.completed': completed
      })
    }).catch(err => { console.error('loadOrders error:', err) })
  },

  onTab(e) {
    this.setData({ tab: e.currentTarget.dataset.tab })
  },

  onConfirmOrder(e) {
    const id = e.currentTarget.dataset.id
    api.put('/orders/' + id + '/status', { status: 'paid' }).then(() => {
      wx.showToast({ title: '已确认', icon: 'success' })
      this.loadOrders()
    }).catch(() => {})
  },

  onShipOrder(e) {
    const id = e.currentTarget.dataset.id
    api.put('/orders/' + id + '/status', { status: 'shipped' }).then(() => {
      wx.showToast({ title: '已发货', icon: 'success' })
      this.loadOrders()
    }).catch(() => {})
  },

  onImgError(e) {
    const idx = e.currentTarget.dataset.idx
    this.setData({ ['orders[' + idx + '].product_image']: '' })
  }
})
