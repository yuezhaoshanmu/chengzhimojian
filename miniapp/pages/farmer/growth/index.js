// pages/farmer/growth/index.js - 长势产量预测
Page({
  data: {
    orchardList: [
      { id: 1, name: 'A区果园 - 15亩' },
      { id: 2, name: 'B区果园 - 20亩' },
      { id: 3, name: 'C区果园 - 12亩' }
    ],
    orchardIndex: 0,
    chartType: 'yield',
    prediction: {
      yieldPerMu: 3200,
      yieldTrend: 5.2,
      qualityRate: 78,
      qualityTrend: 2.1,
      matureDays: 45,
      matureDate: '预计7月21日'
    },
    dataSource: {
      monitorTime: '10分钟前',
      imageCount: 23,
      imageDiseaseCount: 45,
      videoCount: 8,
      videoFruitCount: 156
    },
    historyList: []
  },

  onLoad() {
    this.loadHistory()
  },

  onReady() {
    this.drawChart()
  },

  // 切换果园
  onOrchardChange(e) {
    const index = e.detail.value
    this.setData({ orchardIndex: index })

    // 模拟不同果园数据
    const predictions = [
      { yieldPerMu: 3200, yieldTrend: 5.2, qualityRate: 78, qualityTrend: 2.1, matureDays: 45, matureDate: '预计7月21日' },
      { yieldPerMu: 2800, yieldTrend: -3.1, qualityRate: 72, qualityTrend: -1.5, matureDays: 52, matureDate: '预计7月28日' },
      { yieldPerMu: 3500, yieldTrend: 8.6, qualityRate: 85, qualityTrend: 4.3, matureDays: 38, matureDate: '预计7月14日' }
    ]
    this.setData({ prediction: predictions[index] })
    this.drawChart()
  },

  // 切换图表类型
  onChartTypeChange(e) {
    const type = e.currentTarget.dataset.type
    this.setData({ chartType: type })
    this.drawChart()
  },

  // 绘制趋势图（使用canvas 2D）
  drawChart() {
    const query = wx.createSelectorQuery()
    query.select('#trendChart')
      .fields({ node: true, size: true })
      .exec((res) => {
        if (!res[0]) return
        const canvas = res[0].node
        const ctx = canvas.getContext('2d')
        const dpr = wx.getWindowInfo().pixelRatio
        const width = res[0].width
        const height = res[0].height

        canvas.width = width * dpr
        canvas.height = height * dpr
        ctx.scale(dpr, dpr)

        // 清空画布
        ctx.clearRect(0, 0, width, height)

        // 模拟数据
        const months = ['1月', '2月', '3月', '4月', '5月', '6月']
        let actualData, predictData
        if (this.data.chartType === 'yield') {
          actualData = [2100, 2400, 2600, 2900, 3100, 3200]
          predictData = [null, null, null, null, 3100, 3200, 3400, 3600]
        } else if (this.data.chartType === 'quality') {
          actualData = [65, 68, 72, 75, 76, 78]
          predictData = [null, null, null, null, 76, 78, 80, 82]
        } else {
          actualData = [3.2, 3.5, 3.8, 4.1, 4.3, 4.5]
          predictData = [null, null, null, null, 4.3, 4.5, 4.7, 4.9]
        }

        const padding = { top: 30, right: 20, bottom: 40, left: 50 }
        const chartW = width - padding.left - padding.right
        const chartH = height - padding.top - padding.bottom

        const maxVal = Math.max(...actualData.filter(v => v !== null)) * 1.2
        const minVal = Math.min(...actualData.filter(v => v !== null)) * 0.8

        // 绘制网格线
        ctx.strokeStyle = '#E4E7ED'
        ctx.lineWidth = 0.5
        for (let i = 0; i <= 4; i++) {
          const y = padding.top + (chartH / 4) * i
          ctx.beginPath()
          ctx.moveTo(padding.left, y)
          ctx.lineTo(width - padding.right, y)
          ctx.stroke()
        }

        // 绘制X轴标签
        ctx.fillStyle = '#909399'
        ctx.font = '10px sans-serif'
        ctx.textAlign = 'center'
        months.forEach((m, i) => {
          const x = padding.left + (chartW / (months.length - 1)) * i
          ctx.fillText(m, x, height - 10)
        })

        // 绘制实际数据线
        ctx.strokeStyle = '#1E5AAA'
        ctx.lineWidth = 2
        ctx.beginPath()
        actualData.forEach((val, i) => {
          if (val === null) return
          const x = padding.left + (chartW / (months.length - 1)) * i
          const y = padding.top + chartH - ((val - minVal) / (maxVal - minVal)) * chartH
          if (i === 0 || actualData[i - 1] === null) {
            ctx.moveTo(x, y)
          } else {
            ctx.lineTo(x, y)
          }
        })
        ctx.stroke()

        // 绘制实际数据点
        ctx.fillStyle = '#1E5AAA'
        actualData.forEach((val, i) => {
          if (val === null) return
          const x = padding.left + (chartW / (months.length - 1)) * i
          const y = padding.top + chartH - ((val - minVal) / (maxVal - minVal)) * chartH
          ctx.beginPath()
          ctx.arc(x, y, 4, 0, Math.PI * 2)
          ctx.fill()
        })

        // 绘制预测虚线
        const lastActualIdx = actualData.length - 1
        const lastActualVal = actualData[lastActualIdx]
        const lastX = padding.left + (chartW / (months.length - 1)) * lastActualIdx
        const lastY = padding.top + chartH - ((lastActualVal - minVal) / (maxVal - minVal)) * chartH

        ctx.strokeStyle = '#E67E22'
        ctx.lineWidth = 2
        ctx.setLineDash([6, 4])
        ctx.beginPath()
        ctx.moveTo(lastX, lastY)

        const predictMonths = ['7月', '8月']
        const predictVals = predictData.filter(v => v !== null).slice(-2)
        predictVals.forEach((val, i) => {
          const x = lastX + (chartW / (months.length - 1)) * (i + 1)
          const y = padding.top + chartH - ((val - minVal) / (maxVal - minVal)) * chartH
          ctx.lineTo(x, y)
        })
        ctx.stroke()
        ctx.setLineDash([])

        // 绘制预测数据点
        ctx.fillStyle = '#E67E22'
        predictVals.forEach((val, i) => {
          const x = lastX + (chartW / (months.length - 1)) * (i + 1)
          const y = padding.top + chartH - ((val - minVal) / (maxVal - minVal)) * chartH
          ctx.beginPath()
          ctx.arc(x, y, 4, 0, Math.PI * 2)
          ctx.fill()
        })

        // 绘制Y轴标签
        ctx.fillStyle = '#909399'
        ctx.font = '10px sans-serif'
        ctx.textAlign = 'right'
        for (let i = 0; i <= 4; i++) {
          const val = minVal + ((maxVal - minVal) / 4) * (4 - i)
          const y = padding.top + (chartH / 4) * i
          ctx.fillText(val.toFixed(0), padding.left - 8, y + 3)
        }
      })
  },

  // 加载历史预测记录
  loadHistory() {
    const historyList = [
      { id: 1, date: '2026-06-01', yieldPerMu: 3100, qualityRate: 76, matureDays: 48 },
      { id: 2, date: '2026-05-15', yieldPerMu: 3000, qualityRate: 74, matureDays: 50 },
      { id: 3, date: '2026-05-01', yieldPerMu: 2900, qualityRate: 72, matureDays: 52 },
      { id: 4, date: '2026-04-15', yieldPerMu: 2700, qualityRate: 70, matureDays: 55 },
      { id: 5, date: '2026-04-01', yieldPerMu: 2500, qualityRate: 68, matureDays: 58 }
    ]
    this.setData({ historyList })
  }
})
