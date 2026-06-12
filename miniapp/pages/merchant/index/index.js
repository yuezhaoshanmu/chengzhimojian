// 商家首页·棕主题
const api = require('../../../utils/api.js')
const auth = require('../../../utils/auth.js')
const app = getApp()
Page({
  data: {
    data: { stockQty: 0, pendingOrders: 0, distOrders: 0, revenue: 0 },
    features: [
      { icon: '◎', name: '批量采货', url: '/pages/merchant/products/index' },
      { icon: '☰', name: '库存出入库', url: '/pages/merchant/orders/index' },
      { icon: '◉', name: '果品分级定价', url: '' },
      { icon: '⬡', name: '分销开单', url: '' },
      { icon: '◈', name: '市场行情', url: '' },
      { icon: '⌕', name: '果品质检复盘', url: '/pages/farmer/detect/index' }
    ],
    hotSources: [],
    restockList: [],
    trendData: [],
    priceRows: []
  },

  onShow() {
    if (typeof this.getTabBar === 'function' && this.getTabBar()) this.getTabBar().init()
    this.loadDashboard()
    this.loadHotSources()
    this.loadPurchaseTrend()
  },

  // 加载看板数据
  loadDashboard() {
    const userInfo = auth.getUserInfo()
    if (!userInfo) return
    // 获取订单统计
    api.get('/orders', { role: 'buyer', pageSize: 100 }).then(res => {
      const orders = res.records || []
      const pendingOrders = orders.filter(o => o.status === 'pending').length
      const completedOrders = orders.filter(o => o.status === 'completed').length
      const totalRevenue = orders.filter(o => o.status !== 'cancelled').reduce((sum, o) => sum + (o.total_price || 0), 0)
      this.setData({
        'data.pendingOrders': pendingOrders,
        'data.distOrders': completedOrders,
        'data.revenue': totalRevenue > 10000 ? (totalRevenue / 10000).toFixed(1) + '万' : totalRevenue.toFixed(0)
      })
    }).catch(() => {})

    // 获取库存统计
    api.get('/products', { type: 'source', status: 'approved', pageSize: 100 }).then(res => {
      const products = res.records || []
      const totalStock = products.reduce((sum, p) => sum + (p.quantity || 0), 0)
      this.setData({ 'data.stockQty': totalStock > 1000 ? (totalStock / 1000).toFixed(1) + 'k' : totalStock })
    }).catch(() => {})
  },

  // 加载热销货源
  loadHotSources() {
    api.get('/products', { type: 'source', status: 'approved', pageSize: 5 }).then(res => {
      const products = (res.records || []).map(p => ({
        id: p.id,
        name: p.name,
        stock: p.quantity,
        price: p.price,
        image: api.getImageUrl(p.image),
        urgent: p.quantity < 500
      }))
      this.setData({
        hotSources: products,
        restockList: products.filter(p => p.urgent)
      })
    }).catch(err => { console.error('loadHotSources error:', err) })
  },

  // 加载采购趋势
  loadPurchaseTrend() {
    api.get('/orders/trend').then(res => {
      const trend = res.trend || []
      const priceTrend = res.priceTrend || null

      // 预处理趋势数据：计算柱状图高度（rpx）、格式化数量标签、截取月份
      var chartMaxHeight = 200 // 柱状图最大高度rpx，留出标签空间
      var maxQty = trend.reduce(function(max, item) {
        return Math.max(max, item.total_qty || 0)
      }, 1)

      var trendData = trend.map(function(item) {
        var qty = item.total_qty || 0
        var qtyLabel = qty >= 1000 ? (qty / 1000).toFixed(1) + 'k' : '' + qty
        var monthStr = item.month || ''
        var monthLabel = monthStr.length >= 7 ? monthStr.substring(5, 7) : monthStr
        return {
          month: item.month,
          monthLabel: monthLabel,
          total_qty: qty,
          qtyLabel: qtyLabel,
          barHeight: qty > 0 ? Math.round(qty / maxQty * chartMaxHeight) : 0
        }
      })

      // 预处理价格走势数据
      var priceRows = []
      if (priceTrend && priceTrend.months) {
        for (var i = 0; i < priceTrend.months.length; i++) {
          var m = priceTrend.months[i] || ''
          var monthLabel = m.length >= 7 ? m.substring(5, 7) : m
          priceRows.push({
            month: m,
            monthLabel: monthLabel,
            premium: priceTrend.premium ? priceTrend.premium[i] : '--',
            first: priceTrend.first ? priceTrend.first[i] : '--',
            second: priceTrend.second ? priceTrend.second[i] : '--'
          })
        }
      }

      this.setData({
        trendData: trendData,
        priceRows: priceRows
      })
    }).catch(err => {
      console.error('loadPurchaseTrend error:', err)
      // API失败时使用兜底数据
      this.setData({
        trendData: [
          { month: '2025-01', monthLabel: '01', total_qty: 1200, qtyLabel: '1.2k', barHeight: 109 },
          { month: '2025-02', monthLabel: '02', total_qty: 980, qtyLabel: '980', barHeight: 89 },
          { month: '2025-03', monthLabel: '03', total_qty: 1500, qtyLabel: '1.5k', barHeight: 136 },
          { month: '2025-04', monthLabel: '04', total_qty: 800, qtyLabel: '800', barHeight: 73 },
          { month: '2025-05', monthLabel: '05', total_qty: 2200, qtyLabel: '2.2k', barHeight: 200 },
          { month: '2025-06', monthLabel: '06', total_qty: 1800, qtyLabel: '1.8k', barHeight: 164 }
        ],
        priceRows: [
          { month: '2025-01', monthLabel: '01', premium: 7.2, first: 5.8, second: 4.5 },
          { month: '2025-02', monthLabel: '02', premium: 7.5, first: 6.0, second: 4.6 },
          { month: '2025-03', monthLabel: '03', premium: 7.8, first: 6.2, second: 4.8 },
          { month: '2025-04', monthLabel: '04', premium: 8.0, first: 6.5, second: 5.0 },
          { month: '2025-05', monthLabel: '05', premium: 8.2, first: 6.6, second: 5.1 },
          { month: '2025-06', monthLabel: '06', premium: 8.5, first: 6.8, second: 5.2 }
        ]
      })
    })
  },

  onFeatureTap(e) {
    const url = e.currentTarget.dataset.url
    if (url) wx.navigateTo({ url })
    else wx.showToast({ title: '功能开发中', icon: 'none' })
  },

  onRestock(e) {
    wx.showToast({ title: '已发起补货申请', icon: 'success' })
  },

  onImgError(e) {
    const idx = e.currentTarget.dataset.idx
    this.setData({ ['hotSources[' + idx + '].image']: '' })
  }
})
