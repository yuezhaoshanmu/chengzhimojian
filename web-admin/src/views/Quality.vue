<template>
  <div class="quality-page">
    <div class="page-header">
      <h2>果品品质监管</h2>
      <p>脐橙品质等级统计、果园评分排行与问题溯源</p>
    </div>

    <!-- 品质占比统计看板 -->
    <div class="stat-row">
      <div class="stat-card">
        <div class="stat-icon" style="background: linear-gradient(135deg, #67C23A, #85CE61)">
          <el-icon :size="24"><Medal /></el-icon>
        </div>
        <div class="stat-info">
          <div class="stat-value">{{ qualityData.excellent || 0 }}%</div>
          <div class="stat-label">优等果占比</div>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon" style="background: linear-gradient(135deg, #409EFF, #66B1FF)">
          <el-icon :size="24"><Goods /></el-icon>
        </div>
        <div class="stat-info">
          <div class="stat-value">{{ qualityData.medium || 0 }}%</div>
          <div class="stat-label">中等果占比</div>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon" style="background: linear-gradient(135deg, #F56C6C, #F89898)">
          <el-icon :size="24"><WarningFilled /></el-icon>
        </div>
        <div class="stat-info">
          <div class="stat-value">{{ qualityData.poor || 0 }}%</div>
          <div class="stat-label">次果占比</div>
        </div>
      </div>
    </div>

    <!-- 图表区域 -->
    <div class="chart-row">
      <div class="chart-box half-chart">
        <div class="chart-title">品质等级分布</div>
        <div ref="qualityPieRef" class="chart-container"></div>
      </div>
      <div class="chart-box half-chart">
        <div class="chart-title">月度品质波动曲线</div>
        <div ref="qualityTrendRef" class="chart-container"></div>
      </div>
    </div>

    <!-- 果园品质评分排行 -->
    <div class="page-card" style="margin-bottom: 16px">
      <div class="card-title">果园品质评分排行</div>
      <el-table :data="orchardRanking" stripe style="width: 100%">
        <el-table-column type="index" label="排名" width="70">
          <template #default="{ $index }">
            <span :class="['rank-badge', $index < 3 ? 'top' : '']">{{ $index + 1 }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="name" label="果园名称" min-width="160" />
        <el-table-column prop="owner" label="负责人" width="100" />
        <el-table-column prop="score" label="品质评分" width="120">
          <template #default="{ row }">
            <span :style="{ color: row.score >= 85 ? '#2D8B56' : row.score >= 70 ? '#E6A23C' : '#F56C6C', fontWeight: 600 }">
              {{ row.score }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="excellent_rate" label="优等率" width="100">
          <template #default="{ row }">{{ row.excellent_rate }}%</template>
        </el-table-column>
        <el-table-column prop="total_detections" label="检测次数" width="100" />
        <el-table-column prop="last_detection" label="最近检测" width="170" />
      </el-table>
    </div>

    <!-- 低品质果品问题溯源 -->
    <div class="page-card">
      <div class="card-title">低品质果品问题溯源</div>
      <el-table :data="lowQualityList" stripe style="width: 100%">
        <el-table-column prop="orchard" label="果园" width="140" />
        <el-table-column prop="issue" label="问题类型" width="120">
          <template #default="{ row }">
            <el-tag :type="issueTagType(row.issue)" size="small">{{ row.issue }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="description" label="问题描述" min-width="200" show-overflow-tooltip />
        <el-table-column prop="count" label="涉及数量" width="100" />
        <el-table-column prop="time" label="发现时间" width="170" />
        <el-table-column label="操作" width="80">
          <template #default>
            <el-button type="primary" link size="small">查看</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount, nextTick } from 'vue'
import * as echarts from 'echarts'
import { dashboardApi } from '@/api'

const qualityData = ref({ excellent: 45, medium: 35, poor: 20 })
const qualityPieRef = ref<HTMLElement>()
const qualityTrendRef = ref<HTMLElement>()
let qualityPieChart: echarts.ECharts | null = null
let qualityTrendChart: echarts.ECharts | null = null

// 果园排行模拟数据
const orchardRanking = ref([
  { name: '信丰绿源脐橙园', owner: '张三', score: 92, excellent_rate: 68, total_detections: 156, last_detection: '2026-06-05' },
  { name: '安远金果农场', owner: '李四', score: 88, excellent_rate: 62, total_detections: 132, last_detection: '2026-06-04' },
  { name: '寻乌蜜橙基地', owner: '王五', score: 85, excellent_rate: 58, total_detections: 98, last_detection: '2026-06-03' },
  { name: '瑞金红壤果园', owner: '赵六', score: 78, excellent_rate: 45, total_detections: 87, last_detection: '2026-06-02' },
  { name: '于都丰产园', owner: '钱七', score: 72, excellent_rate: 38, total_detections: 65, last_detection: '2026-06-01' }
])

// 低品质溯源模拟数据
const lowQualityList = ref([
  { orchard: '于都丰产园', issue: '病虫害', description: '黄龙病感染导致果实偏小、糖度不足', count: 23, time: '2026-06-05 14:20' },
  { orchard: '瑞金红壤果园', issue: '营养不足', description: '缺镁导致叶片黄化、果实品质下降', count: 15, time: '2026-06-04 10:30' },
  { orchard: '于都丰产园', issue: '日灼', description: '高温日灼导致果面灼伤', count: 8, time: '2026-06-03 16:45' }
])

function issueTagType(issue: string) {
  const map: Record<string, string> = { '病虫害': 'danger', '营养不足': 'warning', '日灼': 'info' }
  return map[issue] || 'info'
}

// 渲染品质饼图
function renderQualityPie() {
  nextTick(() => {
    if (!qualityPieRef.value) return
    qualityPieChart = echarts.init(qualityPieRef.value)
    qualityPieChart.setOption({
      tooltip: { trigger: 'item', formatter: '{b}: {c}% ({d}%)' },
      legend: { orient: 'vertical', right: 10, top: 'center' },
      color: ['#67C23A', '#409EFF', '#F56C6C'],
      series: [{
        type: 'pie', radius: ['45%', '70%'], center: ['40%', '50%'],
        label: { show: false },
        emphasis: { label: { show: true, fontSize: 14, fontWeight: 'bold' } },
        data: [
          { name: '优等', value: qualityData.value.excellent },
          { name: '中等', value: qualityData.value.medium },
          { name: '次果', value: qualityData.value.poor }
        ]
      }]
    })
  })
}

// 渲染品质趋势
function renderQualityTrend() {
  nextTick(() => {
    if (!qualityTrendRef.value) return
    qualityTrendChart = echarts.init(qualityTrendRef.value)
    const months = ['1月', '2月', '3月', '4月', '5月', '6月', '7月', '8月', '9月', '10月', '11月', '12月']
    qualityTrendChart.setOption({
      tooltip: { trigger: 'axis' },
      legend: { data: ['优等率', '中等率', '次果率'], top: 0 },
      grid: { left: 50, right: 30, bottom: 30, top: 40 },
      xAxis: { type: 'category', data: months, boundaryGap: false },
      yAxis: { type: 'value', name: '占比%', max: 100 },
      series: [
        { name: '优等率', type: 'line', smooth: true, data: [42, 44, 46, 48, 45, 43, 40, 42, 46, 48, 50, 52],
          lineStyle: { color: '#67C23A' }, itemStyle: { color: '#67C23A' } },
        { name: '中等率', type: 'line', smooth: true, data: [35, 34, 33, 32, 35, 37, 38, 36, 34, 32, 30, 28],
          lineStyle: { color: '#409EFF' }, itemStyle: { color: '#409EFF' } },
        { name: '次果率', type: 'line', smooth: true, data: [23, 22, 21, 20, 20, 20, 22, 22, 20, 20, 20, 20],
          lineStyle: { color: '#F56C6C' }, itemStyle: { color: '#F56C6C' } }
      ]
    })
  })
}

function handleResize() {
  qualityPieChart?.resize()
  qualityTrendChart?.resize()
}

onMounted(() => {
  renderQualityPie()
  renderQualityTrend()
  window.addEventListener('resize', handleResize)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  qualityPieChart?.dispose()
  qualityTrendChart?.dispose()
})
</script>

<style scoped>
.quality-page {
  animation: pageFadeIn 0.35s ease;
}
.stat-row {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
  margin-bottom: 16px;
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
.card-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 16px;
}
.rank-badge {
  display: inline-block;
  width: 24px;
  height: 24px;
  line-height: 24px;
  text-align: center;
  border-radius: 50%;
  font-size: 12px;
  font-weight: 600;
  color: var(--text-secondary);
  background: var(--bg-gray);
}
.rank-badge.top {
  color: #fff;
  background: #2D8B56;
}
</style>
