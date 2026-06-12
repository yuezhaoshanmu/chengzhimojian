// pages/buyer/stats/index.js — 数据看板
Page({
  data: {
    timeRange: 'month',
    purchaseStats: {},
    hotCategories: [],
    priceForecast: [],
    priceInsight: '',
    transactions: [],
    trendData: [],
    chartWidth: 0
  },

  onReady() {
    this.drawTrendChart()
  },

  onShow() {
    if (typeof this.getTabBar === 'function' && this.getTabBar()) this.getTabBar().init()
    this.loadData()
  },

  onTimeRange(e) {
    this.setData({ timeRange: e.currentTarget.dataset.range })
    this.loadData()
  },

  loadData() {
    const { timeRange } = this.data
    const multiplier = timeRange === 'week' ? 0.3 : timeRange === 'month' ? 1 : 12

    // 生成趋势数据
    const hours = ['06/01','06/02','06/03','06/04','06/05','06/06','06/07']
    const baseValues = [4200, 3800, 5100, 2900, 6300, 4700, 5800]
    const trendData = hours.map((label, i) => ({
      label,
      value: Math.round(baseValues[i] * multiplier)
    }))

    this.setData({
      purchaseStats: {
        totalAmount: (125800 * multiplier).toFixed(0).replace(/\B(?=(\d{3})+(?!\d))/g, ','),
        orderCount: Math.round(45 * multiplier),
        avgPrice: (4.8 * (1 + Math.random() * 0.2)).toFixed(1)
      },
      hotCategories: [
        { name: '纽荷尔脐橙', sales: 8500, percent: 95 },
        { name: '赣南脐橙', sales: 6200, percent: 72 },
        { name: '有机脐橙', sales: 3800, percent: 45 },
        { name: '奉节脐橙', sales: 2100, percent: 25 },
        { name: '脐橙鲜榨汁', sales: 1200, percent: 14 }
      ],
      priceForecast: [
        { label: '纽荷尔脐橙', price: '5.8', percent: 85, color: '#1A73E8' },
        { label: '赣南脐橙', price: '3.9', percent: 58, color: '#FF6D00' },
        { label: '有机脐橙', price: '8.5', percent: 95, color: '#43A047' },
        { label: '普通脐橙', price: '2.8', percent: 40, color: '#909399' }
      ],
      priceInsight: '预计未来一周纽荷尔脐橙价格小幅上涨，建议适时增加采购量锁定成本。有机脐橙供需稳定，价格波动较小。',
      trendData,
      transactions: [
        { id: 1, type: 'purchase', desc: '纽荷尔脐橙500斤·信丰县', amount: '2,900', time: '06-07 10:30' },
        { id: 2, type: 'sale', desc: '赣南脐橙精选5斤装×8', amount: '319.2', time: '06-07 09:15' },
        { id: 3, type: 'purchase', desc: '赣南脐橙800斤·安远县', amount: '3,120', time: '06-06 14:20' },
        { id: 4, type: 'sale', desc: '纽荷尔脐橙10斤礼盒×3', amount: '204', time: '06-06 11:30' },
        { id: 5, type: 'sale', desc: '有机脐橙3斤尝鲜装×12', amount: '358.8', time: '06-05 16:45' },
        { id: 6, type: 'purchase', desc: '有机脐橙300斤·寻乌县', amount: '2,550', time: '06-05 09:15' }
      ]
    }, () => {
      this.drawTrendChart()
    })
  },

  drawTrendChart() {
    const data = this.data.trendData
    if (data.length === 0) return

    const ctx = wx.createCanvasContext('trendChart')
    const dpr = wx.getSystemInfoSync().pixelRatio

    const w = 340   // 对应 680rpx / 2
    const h = 160   // 对应 320rpx / 2
    const padding = { top: 20, right: 10, bottom: 20, left: 42 }
    const chartW = w - padding.left - padding.right
    const chartH = h - padding.top - padding.bottom

    // 计算 Y 轴范围
    const maxVal = Math.max(...data.map(d => d.value))
    const yMax = Math.ceil(maxVal / 1000) * 1000
    const stepX = chartW / (data.length - 1)

    // Y 轴网格线和标签
    ctx.setStrokeStyle('#F0F2F5')
    ctx.setLineWidth(1)
    for (let i = 0; i <= 4; i++) {
      const y = padding.top + (chartH / 4) * i
      const val = yMax - (yMax / 4) * i
      ctx.beginPath()
      ctx.moveTo(padding.left, y)
      ctx.lineTo(w - padding.right, y)
      ctx.stroke()
      ctx.setFillStyle('#909399')
      ctx.setFontSize(10)
      ctx.setTextAlign('right')
      ctx.setTextBaseline('middle')
      ctx.fillText('¥' + val, padding.left - 4, y)
    }

    // X 轴标签
    data.forEach((d, i) => {
      const x = padding.left + stepX * i
      ctx.setFillStyle('#909399')
      ctx.setFontSize(9)
      ctx.setTextAlign('center')
      ctx.setTextBaseline('top')
      ctx.fillText(d.label, x, h - padding.bottom + 4)
    })

    // 渐变填充区域
    if (data.length > 1) {
      const grd = ctx.createLinearGradient(0, padding.top, 0, h - padding.bottom)
      grd.addColorStop(0, 'rgba(26, 115, 232, 0.15)')
      grd.addColorStop(1, 'rgba(26, 115, 232, 0.00)')
      ctx.setFillStyle(grd)
      ctx.beginPath()
      data.forEach((d, i) => {
        const x = padding.left + stepX * i
        const y = padding.top + chartH - (d.value / yMax) * chartH
        if (i === 0) ctx.moveTo(x, y)
        else ctx.lineTo(x, y)
      })
      ctx.lineTo(padding.left + stepX * (data.length - 1), h - padding.bottom)
      ctx.lineTo(padding.left, h - padding.bottom)
      ctx.closePath()
      ctx.fill()
    }

    // 折线
    ctx.setStrokeStyle('#1A73E8')
    ctx.setLineWidth(2)
    ctx.setLineCap('round')
    ctx.setLineJoin('round')
    ctx.beginPath()
    data.forEach((d, i) => {
      const x = padding.left + stepX * i
      const y = padding.top + chartH - (d.value / yMax) * chartH
      if (i === 0) ctx.moveTo(x, y)
      else ctx.lineTo(x, y)
    })
    ctx.stroke()

    // 数据点
    data.forEach((d, i) => {
      const x = padding.left + stepX * i
      const y = padding.top + chartH - (d.value / yMax) * chartH
      ctx.beginPath()
      ctx.arc(x, y, 2.5, 0, Math.PI * 2)
      ctx.setFillStyle('#FFFFFF')
      ctx.fill()
      ctx.setStrokeStyle('#1A73E8')
      ctx.setLineWidth(1.5)
      ctx.stroke()
    })

    ctx.draw()
  }
})