<template>
  <div class="monitor-realtime">
    <div class="page-header">
      <h2>在线实时监测</h2>
      <p>全果园监控流AI实时识别，告警推送与产销预测</p>
    </div>

    <!-- 顶部告警统计卡片 -->
    <div class="alert-stats">
      <div class="alert-stat-card total">
        <div class="alert-icon"><el-icon :size="28"><Bell /></el-icon></div>
        <div class="alert-info">
          <div class="alert-value">{{ alertStats.total }}</div>
          <div class="alert-label">今日告警总数</div>
        </div>
      </div>
      <div class="alert-stat-card pest">
        <div class="alert-icon"><el-icon :size="28"><Warning /></el-icon></div>
        <div class="alert-info">
          <div class="alert-value">{{ alertStats.pest }}</div>
          <div class="alert-label">病虫害告警</div>
        </div>
      </div>
      <div class="alert-stat-card intrude">
        <div class="alert-icon"><el-icon :size="28"><User /></el-icon></div>
        <div class="alert-info">
          <div class="alert-value">{{ alertStats.intrude }}</div>
          <div class="alert-label">闯入告警</div>
        </div>
      </div>
      <div class="alert-stat-card fall">
        <div class="alert-icon"><el-icon :size="28"><Orange /></el-icon></div>
        <div class="alert-info">
          <div class="alert-value">{{ alertStats.fall }}</div>
          <div class="alert-label">落果告警</div>
        </div>
      </div>
    </div>

    <div class="main-layout">
      <!-- 左侧：全区域病害热力图 -->
      <div class="left-panel">
        <div class="chart-box">
          <div class="chart-title">全区域病害热力图</div>
          <div ref="heatmapRef" class="chart-container" style="height:400px"></div>
        </div>
      </div>

      <!-- 右侧：实时告警滚动列表 -->
      <div class="right-panel">
        <div class="alert-panel">
          <div class="panel-header">
            <span class="panel-title">实时告警</span>
            <el-tag type="danger" size="small" effect="dark">实时</el-tag>
          </div>
          <div class="alert-list" ref="alertListRef">
            <div
              v-for="alert in alertList"
              :key="alert.id"
              class="alert-item"
              :class="'level-' + alert.level"
            >
              <div class="alert-level-dot" :class="alert.level"></div>
              <div class="alert-content">
                <div class="alert-title">
                  <el-tag :type="alertLevelTag(alert.level)" size="small">{{ alertLevelLabel(alert.level) }}</el-tag>
                  <span class="alert-type">{{ alert.type }}</span>
                </div>
                <div class="alert-desc">{{ alert.description }}</div>
                <div class="alert-meta">
                  <span>{{ alert.location }}</span>
                  <span>{{ alert.time }}</span>
                </div>
              </div>
              <el-button type="primary" link size="small" @click="handleAlert(alert)">处理</el-button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 底部统计图表 -->
    <div class="bottom-charts">
      <div class="chart-box half-chart">
        <div class="chart-title">日产告警统计</div>
        <div ref="dailyChartRef" class="chart-container" style="height:280px"></div>
      </div>
      <div class="chart-box half-chart">
        <div class="chart-title">月度产区产销预测</div>
        <div ref="monthlyChartRef" class="chart-container" style="height:280px"></div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, onBeforeUnmount, nextTick } from 'vue'
import * as echarts from 'echarts'
import { ElMessage } from 'element-plus'
import { Bell, Warning, User, Orange } from '@element-plus/icons-vue'

// 告警统计
const alertStats = reactive({
  total: 47,
  pest: 28,
  intrude: 8,
  fall: 11
})

// 告警列表
interface AlertItem {
  id: number
  level: 'critical' | 'warning' | 'info'
  type: string
  description: string
  location: string
  time: string
}
const alertList = ref<AlertItem[]>([])
const alertListRef = ref<HTMLElement>()

function alertLevelTag(level: string) {
  if (level === 'critical') return 'danger'
  if (level === 'warning') return 'warning'
  return 'info'
}

function alertLevelLabel(level: string) {
  if (level === 'critical') return '严重'
  if (level === 'warning') return '警告'
  return '提示'
}

function handleAlert(alert: AlertItem) {
  ElMessage.success(`已处理告警：${alert.type} - ${alert.location}`)
}

// 模拟实时告警推送
let alertTimer: ReturnType<typeof setInterval> | null = null
const alertTemplates: Omit<AlertItem, 'id' | 'time'>[] = [
  { level: 'critical', type: '黄龙病', description: '检测到疑似黄龙病感染，叶片斑驳黄化明显', location: '信丰县·大塘埠镇·A区' },
  { level: 'warning', type: '红蜘蛛', description: '红蜘蛛密度上升，建议及时防治', location: '安远县·新龙乡·B区' },
  { level: 'critical', type: '闯入告警', description: '非授权人员进入果园监控区域', location: '寻乌县·文峰乡·A区' },
  { level: 'warning', type: '落果告警', description: '检测到异常落果数量增加', location: '瑞金市·叶坪乡·C区' },
  { level: 'info', type: '溃疡病', description: '溃疡病低风险预警，需持续关注', location: '信丰县·嘉定镇·B区' },
  { level: 'warning', type: '潜叶蛾', description: '潜叶蛾活动迹象增多', location: '安远县·新龙乡·D区' },
  { level: 'critical', type: '闯入告警', description: '夜间异常活动检测', location: '寻乌县·文峰乡·C区' },
  { level: 'info', type: '锈壁虱', description: '锈壁虱初期症状检测', location: '瑞金市·叶坪乡·A区' }
]

function pushAlert() {
  const template = alertTemplates[Math.floor(Math.random() * alertTemplates.length)]
  const now = new Date()
  const timeStr = `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}:${String(now.getSeconds()).padStart(2, '0')}`
  const newAlert: AlertItem = {
    ...template,
    id: Date.now(),
    time: timeStr
  }
  alertList.value.unshift(newAlert)
  if (alertList.value.length > 50) alertList.value.pop()
  // 更新统计
  alertStats.total++
  if (template.type === '闯入告警') alertStats.intrude++
  else if (template.type === '落果告警') alertStats.fall++
  else alertStats.pest++
}

// 图表引用
const heatmapRef = ref<HTMLElement>()
const dailyChartRef = ref<HTMLElement>()
const monthlyChartRef = ref<HTMLElement>()
let heatmapChart: echarts.ECharts | null = null
let dailyChart: echarts.ECharts | null = null
let monthlyChart: echarts.ECharts | null = null

// 病害热力图（散点图模拟）
function renderHeatmap() {
  if (!heatmapRef.value) return
  heatmapChart = echarts.init(heatmapRef.value)

  // 模拟各区域病害数据
  const regions = ['信丰县', '安远县', '寻乌县', '瑞金市', '会昌县', '于都县', '兴国县', '宁都县', '赣县', '南康区']
  const scatterData = regions.map((name, i) => {
    const count = Math.floor(Math.random() * 80) + 20
    return {
      name,
      value: [i * 10 + 5 + Math.random() * 8, Math.random() * 60 + 20, count]
    }
  })

  heatmapChart.setOption({
    tooltip: {
      formatter: (params: any) => {
        return `${params.data.name}<br/>病害指数: ${params.data.value[2]}`
      }
    },
    grid: { left: 60, right: 40, bottom: 40, top: 20 },
    xAxis: {
      type: 'value',
      name: '经度偏移',
      splitLine: { lineStyle: { color: 'rgba(30,90,170,0.1)' } },
      axisLabel: { color: '#6B8299' }
    },
    yAxis: {
      type: 'value',
      name: '纬度偏移',
      splitLine: { lineStyle: { color: 'rgba(30,90,170,0.1)' } },
      axisLabel: { color: '#6B8299' }
    },
    series: [{
      type: 'scatter',
      symbolSize: (val: number[]) => Math.max(val[2] / 3, 12),
      data: scatterData,
      label: {
        show: true,
        formatter: (params: any) => params.data.name,
        position: 'top',
        color: '#D0DCE8',
        fontSize: 11
      },
      itemStyle: {
        color: (params: any) => {
          const val = params.data.value[2]
          if (val >= 70) return '#F56C6C'
          if (val >= 50) return '#E6A23C'
          if (val >= 30) return '#FF8826'
          return '#67C23A'
        },
        shadowBlur: 10,
        shadowColor: 'rgba(0,0,0,0.3)'
      }
    }],
    visualMap: {
      show: true,
      min: 20,
      max: 100,
      right: 10,
      bottom: 10,
      text: ['高', '低'],
      textStyle: { color: '#A0B4C8' },
      inRange: {
        color: ['#67C23A', '#FF8826', '#E6A23C', '#F56C6C']
      },
      calculable: true
    }
  })
}

// 日产告警统计
function renderDailyChart() {
  if (!dailyChartRef.value) return
  dailyChart = echarts.init(dailyChartRef.value)

  const hours = Array.from({ length: 24 }, (_, i) => `${String(i).padStart(2, '0')}:00`)
  const pestData = [2, 1, 0, 0, 1, 3, 5, 8, 12, 15, 10, 8, 6, 9, 11, 7, 5, 8, 10, 6, 4, 3, 2, 1]
  const intrudeData = [0, 0, 0, 1, 0, 0, 0, 1, 2, 1, 0, 0, 0, 1, 0, 0, 1, 2, 1, 0, 0, 1, 0, 0]
  const fallData = [0, 0, 0, 0, 0, 1, 2, 3, 4, 3, 2, 1, 1, 2, 3, 2, 1, 2, 3, 2, 1, 0, 0, 0]

  dailyChart.setOption({
    tooltip: { trigger: 'axis' },
    legend: {
      data: ['病虫害', '闯入', '落果'],
      top: 0,
      textStyle: { color: '#A0B4C8' }
    },
    grid: { left: 50, right: 30, bottom: 30, top: 40 },
    xAxis: {
      type: 'category',
      data: hours,
      axisLabel: { color: '#6B8299', interval: 2, fontSize: 11 }
    },
    yAxis: { type: 'value', name: '次数', axisLabel: { color: '#6B8299' }, splitLine: { lineStyle: { color: 'rgba(30,90,170,0.1)' } } },
    series: [
      {
        name: '病虫害', type: 'bar', stack: 'total', data: pestData,
        itemStyle: { color: '#E6A23C', borderRadius: [0, 0, 0, 0] }
      },
      {
        name: '闯入', type: 'bar', stack: 'total', data: intrudeData,
        itemStyle: { color: '#F56C6C' }
      },
      {
        name: '落果', type: 'bar', stack: 'total', data: fallData,
        itemStyle: { color: '#FF8826', borderRadius: [2, 2, 0, 0] }
      }
    ]
  })
}

// 月度产销预测
function renderMonthlyChart() {
  if (!monthlyChartRef.value) return
  monthlyChart = echarts.init(monthlyChartRef.value)

  const months = ['1月', '2月', '3月', '4月', '5月', '6月', '7月', '8月', '9月', '10月', '11月', '12月']
  const production = [120, 98, 85, 110, 135, 160, 185, 210, 280, 350, 260, 140]
  const sales = [100, 85, 75, 95, 120, 140, 170, 195, 260, 320, 240, 125]
  const forecast = [null, null, null, null, null, null, null, null, null, 350, 260, 140]

  monthlyChart.setOption({
    tooltip: { trigger: 'axis' },
    legend: {
      data: ['实际产量', '实际销量', '预测产量'],
      top: 0,
      textStyle: { color: '#A0B4C8' }
    },
    grid: { left: 50, right: 50, bottom: 30, top: 40 },
    xAxis: { type: 'category', data: months, axisLabel: { color: '#6B8299' } },
    yAxis: [
      { type: 'value', name: '吨', axisLabel: { color: '#6B8299' }, splitLine: { lineStyle: { color: 'rgba(30,90,170,0.1)' } } }
    ],
    series: [
      {
        name: '实际产量', type: 'line', smooth: true, data: production,
        lineStyle: { color: '#1E5AAA', width: 2 },
        itemStyle: { color: '#1E5AAA' },
        areaStyle: { color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: 'rgba(30,90,170,0.25)' },
          { offset: 1, color: 'rgba(30,90,170,0.02)' }
        ]) }
      },
      {
        name: '实际销量', type: 'line', smooth: true, data: sales,
        lineStyle: { color: '#E67E22', width: 2 },
        itemStyle: { color: '#E67E22' },
        areaStyle: { color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: 'rgba(230,126,34,0.2)' },
          { offset: 1, color: 'rgba(230,126,34,0.02)' }
        ]) }
      },
      {
        name: '预测产量', type: 'line', smooth: true, data: forecast,
        lineStyle: { color: '#67C23A', width: 2, type: 'dashed' },
        itemStyle: { color: '#67C23A' }
      }
    ]
  })
}

function handleResize() {
  heatmapChart?.resize()
  dailyChart?.resize()
  monthlyChart?.resize()
}

onMounted(() => {
  // 初始化告警列表
  const now = new Date()
  alertList.value = [
    { id: 1, level: 'critical', type: '黄龙病', description: '检测到疑似黄龙病感染，叶片斑驳黄化明显', location: '信丰县·大塘埠镇·A区', time: `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}:15` },
    { id: 2, level: 'warning', type: '红蜘蛛', description: '红蜘蛛密度上升，建议及时防治', location: '安远县·新龙乡·B区', time: `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}:08` },
    { id: 3, level: 'critical', type: '闯入告警', description: '非授权人员进入果园监控区域', location: '寻乌县·文峰乡·A区', time: `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}:02` },
    { id: 4, level: 'warning', type: '落果告警', description: '检测到异常落果数量增加', location: '瑞金市·叶坪乡·C区', time: `${String(now.getHours() - 1).padStart(2, '0')}:58:45` },
    { id: 5, level: 'info', type: '溃疡病', description: '溃疡病低风险预警，需持续关注', location: '信丰县·嘉定镇·B区', time: `${String(now.getHours() - 1).padStart(2, '0')}:52:30` },
    { id: 6, level: 'warning', type: '潜叶蛾', description: '潜叶蛾活动迹象增多', location: '安远县·新龙乡·D区', time: `${String(now.getHours() - 1).padStart(2, '0')}:45:12` },
    { id: 7, level: 'critical', type: '闯入告警', description: '夜间异常活动检测', location: '寻乌县·文峰乡·C区', time: `${String(now.getHours() - 1).padStart(2, '0')}:30:55` },
    { id: 8, level: 'info', type: '锈壁虱', description: '锈壁虱初期症状检测', location: '瑞金市·叶坪乡·A区', time: `${String(now.getHours() - 1).padStart(2, '0')}:22:18` }
  ]

  // 渲染图表
  nextTick(() => {
    renderHeatmap()
    renderDailyChart()
    renderMonthlyChart()
  })

  // 模拟实时告警推送（每8秒一条）
  alertTimer = setInterval(pushAlert, 8000)

  window.addEventListener('resize', handleResize)
})

onBeforeUnmount(() => {
  if (alertTimer) clearInterval(alertTimer)
  window.removeEventListener('resize', handleResize)
  heatmapChart?.dispose()
  dailyChart?.dispose()
  monthlyChart?.dispose()
})
</script>

<style scoped>
.monitor-realtime {
  animation: pageFadeIn 0.35s ease;
}

/* 告警统计卡片 */
.alert-stats {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 16px;
}
.alert-stat-card {
  background: var(--bg-white);
  border-radius: 8px;
  padding: 20px 24px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.2);
  border: 1px solid var(--border-light);
  display: flex;
  align-items: center;
  gap: 16px;
}
.alert-icon {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  flex-shrink: 0;
}
.alert-stat-card.total .alert-icon { background: linear-gradient(135deg, #1E5AAA, #2B6CB0); }
.alert-stat-card.pest .alert-icon { background: linear-gradient(135deg, #E6A23C, #F0C78A); }
.alert-stat-card.intrude .alert-icon { background: linear-gradient(135deg, #F56C6C, #F89898); }
.alert-stat-card.fall .alert-icon { background: linear-gradient(135deg, #E67E22, #F39C12); }

.alert-info .alert-value {
  font-size: 28px;
  font-weight: 700;
  color: var(--text-primary);
  line-height: 1.2;
}
.alert-stat-card.total .alert-value { color: #409EFF; }
.alert-stat-card.pest .alert-value { color: #E6A23C; }
.alert-stat-card.intrude .alert-value { color: #F56C6C; }
.alert-stat-card.fall .alert-value { color: #E67E22; }
.alert-info .alert-label {
  font-size: 13px;
  color: var(--text-secondary);
  margin-top: 4px;
}

/* 主布局 */
.main-layout {
  display: flex;
  gap: 16px;
  margin-bottom: 16px;
}
.left-panel { flex: 1; min-width: 0; }
.right-panel { width: 380px; flex-shrink: 0; }

/* 告警面板 */
.alert-panel {
  background: var(--bg-white);
  border-radius: 8px;
  padding: 16px;
  border: 1px solid var(--border-light);
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.2);
  height: 100%;
  display: flex;
  flex-direction: column;
}
.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}
.panel-title {
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
}
.alert-list {
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-height: 380px;
}
.alert-item {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 10px 12px;
  border-radius: 6px;
  border-left: 3px solid transparent;
  transition: background 0.2s;
}
.alert-item:hover {
  background: rgba(30, 90, 170, 0.08);
}
.alert-item.level-critical {
  border-left-color: #F56C6C;
  background: rgba(245, 108, 108, 0.06);
}
.alert-item.level-warning {
  border-left-color: #E6A23C;
  background: rgba(230, 162, 60, 0.04);
}
.alert-item.level-info {
  border-left-color: #409EFF;
  background: rgba(64, 158, 255, 0.04);
}

.alert-level-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  margin-top: 6px;
  flex-shrink: 0;
}
.alert-level-dot.critical { background: #F56C6C; box-shadow: 0 0 6px rgba(245, 108, 108, 0.5); }
.alert-level-dot.warning { background: #E6A23C; box-shadow: 0 0 6px rgba(230, 162, 60, 0.5); }
.alert-level-dot.info { background: #409EFF; }

.alert-content { flex: 1; min-width: 0; }
.alert-title {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 4px;
}
.alert-type {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
}
.alert-desc {
  font-size: 12px;
  color: var(--text-regular);
  margin-bottom: 4px;
  line-height: 1.5;
}
.alert-meta {
  display: flex;
  gap: 12px;
  font-size: 11px;
  color: var(--text-secondary);
}

/* 底部图表 */
.bottom-charts {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}

@keyframes pulse {
  0% { opacity: 1; }
  50% { opacity: 0.5; }
  100% { opacity: 1; }
}
.alert-item.level-critical .alert-level-dot {
  animation: pulse 1.5s infinite;
}

@media (max-width: 1366px) {
  .alert-stats { grid-template-columns: repeat(2, 1fr); }
  .right-panel { width: 320px; }
}
</style>
