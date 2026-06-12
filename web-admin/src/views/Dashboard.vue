<template>
  <div class="dashboard">
    <div class="page-header">
      <h2>数据总览</h2>
      <p>系统核心运营数据实时监控</p>
    </div>

    <!-- 四大核心数据卡片 -->
    <div class="stat-row">
      <div class="stat-card">
        <div class="stat-icon" style="background: linear-gradient(135deg, #2D8B56, #3DA66A)">
          <el-icon :size="28"><User /></el-icon>
        </div>
        <div class="stat-info">
          <div class="stat-value">{{ (data.user_count || data.total_users || 0).toLocaleString() }}</div>
          <div class="stat-label">总用户数</div>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon" style="background: linear-gradient(135deg, #FF8826, #FFA857)">
          <el-icon :size="28"><OfficeBuilding /></el-icon>
        </div>
        <div class="stat-info">
          <div class="stat-value">{{ (data.orchard_count || data.total_orchards || 0).toLocaleString() }}</div>
          <div class="stat-label">果园总数</div>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon" style="background: linear-gradient(135deg, #409EFF, #66B1FF)">
          <el-icon :size="28"><View /></el-icon>
        </div>
        <div class="stat-info">
          <div class="stat-value">{{ (data.detection_count || data.total_detections || 0).toLocaleString() }}</div>
          <div class="stat-label">AI检测次数</div>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon" style="background: linear-gradient(135deg, #E6A23C, #F0C78A)">
          <el-icon :size="28"><Money /></el-icon>
        </div>
        <div class="stat-info">
          <div class="stat-value">¥{{ formatMoney(data.total_amount || data.total_revenue) }}</div>
          <div class="stat-label">交易总额</div>
        </div>
      </div>
    </div>

    <!-- 趋势图 -->
    <div class="chart-box trend-chart">
      <div class="chart-title">近期趋势</div>
      <div ref="trendChartRef" class="chart-container"></div>
    </div>

    <!-- 饼图区域 -->
    <div class="chart-row">
      <div class="chart-box half-chart">
        <div class="chart-title">病虫害类型占比</div>
        <div ref="pestPieRef" class="chart-container"></div>
      </div>
      <div class="chart-box half-chart">
        <div class="chart-title">果品品质等级分布</div>
        <div ref="qualityPieRef" class="chart-container"></div>
      </div>
    </div>

    <!-- 最新动态 -->
    <div class="chart-box">
      <div class="chart-title">最新动态</div>
      <el-table :data="data.latest_activities || []" stripe style="width: 100%">
        <el-table-column prop="type" label="类型" width="100">
          <template #default="{ row }">
            <el-tag :type="activityTagType(row.type)" size="small">{{ row.type }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="content" label="内容" min-width="300" />
        <el-table-column prop="user" label="操作人" width="120" />
        <el-table-column prop="time" label="时间" width="180" />
      </el-table>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount } from 'vue'
import * as echarts from 'echarts'
import { dashboardApi } from '@/api'

const data = ref<any>({})
const trendChartRef = ref<HTMLElement>()
const pestPieRef = ref<HTMLElement>()
const qualityPieRef = ref<HTMLElement>()

let trendChart: echarts.ECharts | null = null
let pestPieChart: echarts.ECharts | null = null
let qualityPieChart: echarts.ECharts | null = null

// 格式化金额
function formatMoney(val: number | undefined) {
  if (!val) return '0'
  if (val >= 10000) return (val / 10000).toFixed(1) + '万'
  return val.toLocaleString()
}

// 动态类型标签
function activityTagType(type: string) {
  const map: Record<string, string> = {
    '检测': 'primary',
    '审核': 'warning',
    '订单': 'success',
    '注册': 'info'
  }
  return map[type] || 'info'
}

// 加载数据
async function loadData() {
  try {
    const res: any = await dashboardApi.getData()
    if (res.code === 0 && res.data) {
      // 保留 mock 结构 + 覆盖真实数值
      const d = res.data
      data.value = {
        ...getMockData(),
        total_users: d.user_count || 0,
        total_orchards: d.orchard_count || 0,
        total_detections: d.detection_count || 0,
        total_revenue: d.total_amount || 0
      }
    }
  } catch { data.value = getMockData() }
  if (!data.value || !data.value.recent_trends) data.value = getMockData()
  renderCharts(data.value)
}

// 获取模拟数据
function getMockData() {
  return {
    total_users: 1286,
    total_orchards: 358,
    total_detections: 28453,
    total_revenue: 1568000,
    recent_trends: {
      detections: [120, 132, 101, 134, 190, 230, 210, 182, 191, 234, 260, 280],
      orders: [20, 18, 25, 30, 28, 35, 42, 38, 45, 50, 48, 55]
    },
    pest_distribution: {
      '黄龙病': 35,
      '溃疡病': 25,
      '红蜘蛛': 20,
      '潜叶蛾': 12,
      '其他': 8
    },
    quality_distribution: {
      '优等': 45,
      '中等': 35,
      '次果': 20
    },
    latest_activities: [
      { type: '检测', content: '农户张三提交了脐橙品质检测', user: '张三', time: '2026-06-06 10:30' },
      { type: '审核', content: '商品"赣南精品脐橙5斤装"通过审核', user: '管理员', time: '2026-06-06 10:15' },
      { type: '订单', content: '订单#20260606001已完成交易', user: '系统', time: '2026-06-06 09:50' },
      { type: '注册', content: '新农户李四完成注册', user: '李四', time: '2026-06-06 09:30' },
      { type: '检测', content: '发现疑似黄龙病感染，已标记异常', user: 'AI系统', time: '2026-06-06 09:10' }
    ]
  }
}

// 渲染图表
function renderCharts(d: any) {
  renderTrendChart(d.recent_trends)
  renderPestPie(d.pest_distribution)
  renderQualityPie(d.quality_distribution)
}

// 趋势折线图
function renderTrendChart(trends: any) {
  if (!trendChartRef.value) return
  trendChart = echarts.init(trendChartRef.value)
  const months = ['1月', '2月', '3月', '4月', '5月', '6月', '7月', '8月', '9月', '10月', '11月', '12月']
  trendChart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: ['检测量', '订单量'], top: 0 },
    grid: { left: 50, right: 50, bottom: 30, top: 40 },
    xAxis: { type: 'category', data: months, boundaryGap: false },
    yAxis: [
      { type: 'value', name: '检测量', position: 'left' },
      { type: 'value', name: '订单量', position: 'right' }
    ],
    series: [
      {
        name: '检测量',
        type: 'line',
        smooth: true,
        data: trends?.detections || [],
        lineStyle: { color: '#2D8B56', width: 2 },
        itemStyle: { color: '#2D8B56' },
        areaStyle: { color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: 'rgba(45,139,86,0.25)' },
          { offset: 1, color: 'rgba(45,139,86,0.02)' }
        ])}
      },
      {
        name: '订单量',
        type: 'line',
        smooth: true,
        yAxisIndex: 1,
        data: trends?.orders || [],
        lineStyle: { color: '#FF8826', width: 2 },
        itemStyle: { color: '#FF8826' },
        areaStyle: { color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: 'rgba(255,136,38,0.2)' },
          { offset: 1, color: 'rgba(255,136,38,0.02)' }
        ])}
      }
    ]
  })
}

// 病虫害饼图
function renderPestPie(distribution: any) {
  if (!pestPieRef.value) return
  pestPieChart = echarts.init(pestPieRef.value)
  const pieData = distribution ? Object.entries(distribution).map(([name, value]) => ({ name, value })) : []
  pestPieChart.setOption({
    tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
    legend: { orient: 'vertical', right: 10, top: 'center' },
    color: ['#2D8B56', '#FF8826', '#409EFF', '#E6A23C', '#909399'],
    series: [{
      type: 'pie',
      radius: ['40%', '70%'],
      center: ['40%', '50%'],
      avoidLabelOverlap: false,
      label: { show: false },
      emphasis: { label: { show: true, fontSize: 14, fontWeight: 'bold' } },
      labelLine: { show: false },
      data: pieData
    }]
  })
}

// 品质环形图
function renderQualityPie(distribution: any) {
  if (!qualityPieRef.value) return
  qualityPieChart = echarts.init(qualityPieRef.value)
  const pieData = distribution ? Object.entries(distribution).map(([name, value]) => ({ name, value })) : []
  qualityPieChart.setOption({
    tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
    legend: { orient: 'vertical', right: 10, top: 'center' },
    color: ['#67C23A', '#409EFF', '#F56C6C'],
    series: [{
      type: 'pie',
      radius: ['45%', '70%'],
      center: ['40%', '50%'],
      avoidLabelOverlap: false,
      label: { show: false },
      emphasis: { label: { show: true, fontSize: 14, fontWeight: 'bold' } },
      labelLine: { show: false },
      data: pieData
    }]
  })
}

// 窗口自适应
function handleResize() {
  trendChart?.resize()
  pestPieChart?.resize()
  qualityPieChart?.resize()
}

onMounted(() => {
  loadData()
  window.addEventListener('resize', handleResize)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  trendChart?.dispose()
  pestPieChart?.dispose()
  qualityPieChart?.dispose()
})
</script>

<style scoped>
.dashboard {
  animation: pageFadeIn 0.35s ease;
}

.stat-row {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 16px;
}

.trend-chart {
  margin-bottom: 16px;
}
.trend-chart .chart-container {
  height: 320px;
}

.chart-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  margin-bottom: 16px;
}
.half-chart .chart-container {
  height: 300px;
}

/* 响应式适配 */
@media (max-width: 1366px) {
  .stat-row {
    grid-template-columns: repeat(2, 1fr);
  }
}
</style>
