<template>
  <div class="prediction-page">
    <div class="page-header">
      <h2>大数据预测分析</h2>
      <p>基于AI模型的产量、价格、风险智能预测</p>
    </div>

    <!-- 产量预测 -->
    <div class="chart-box" style="margin-bottom: 20px">
      <div class="chart-title">产量预测 <span class="chart-subtitle">— 基于历史数据与气象模型的脐橙产量预测</span></div>
      <div ref="productionRef" class="chart-container" style="height: 420px"></div>
      <div class="chart-conclusion">
        <el-icon color="#2D8B56"><InfoFilled /></el-icon>
        <span>预测结论：2026年赣南脐橙总产量预计达 <b>185万吨</b>，同比增长3.2%，主要受惠于今年春季降水充沛、气温适宜。</span>
      </div>
    </div>

    <!-- 价格走势预测 -->
    <div class="chart-box" style="margin-bottom: 20px">
      <div class="chart-title">价格走势预测 <span class="chart-subtitle">— 实际价格与AI预测价格对比</span></div>
      <div ref="priceRef" class="chart-container" style="height: 420px"></div>
      <div class="chart-conclusion">
        <el-icon color="#FF8826"><InfoFilled /></el-icon>
        <span>预测结论：预计下半年脐橙批发价在 <b>4.5-6.2元/斤</b> 区间波动，11月采摘季可能出现短期回落，建议提前布局销售渠道。</span>
      </div>
    </div>

    <!-- 滞销风险 + 病虫害爆发风险 -->
    <div class="risk-row">
      <!-- 滞销风险 -->
      <div class="chart-box half-chart">
        <div class="chart-title">滞销风险评估</div>
        <div class="risk-cards">
          <div class="risk-card" v-for="item in salesRisks" :key="item.name"
            :class="'risk-' + item.level">
            <div class="risk-name">{{ item.name }}</div>
            <div class="risk-level">{{ item.levelText }}</div>
            <div class="risk-desc">{{ item.desc }}</div>
          </div>
        </div>
      </div>

      <!-- 病虫害爆发风险 -->
      <div class="chart-box half-chart">
        <div class="chart-title">病虫害爆发风险</div>
        <el-table :data="pestRisks" stripe style="width: 100%">
          <el-table-column prop="area" label="区域" width="90" />
          <el-table-column prop="pest" label="病虫害" width="90" />
          <el-table-column prop="risk" label="风险等级" width="90">
            <template #default="{ row }">
              <el-tag :type="riskTagType(row.risk)" size="small">{{ row.risk }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="probability" label="概率" width="70" />
          <el-table-column prop="advice" label="建议" min-width="120" show-overflow-tooltip />
        </el-table>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount, nextTick } from 'vue'
import * as echarts from 'echarts'
import { predictionApi } from '@/api'

const productionRef = ref<HTMLElement>()
const priceRef = ref<HTMLElement>()
let productionChart: echarts.ECharts | null = null
let priceChart: echarts.ECharts | null = null

// 滞销风险数据
const salesRisks = ref([
  { name: '信丰县', level: 'low', levelText: '低风险', desc: '销售渠道稳定，需求旺盛' },
  { name: '安远县', level: 'medium', levelText: '中风险', desc: '产量增长较快，需关注市场消化能力' },
  { name: '寻乌县', level: 'high', levelText: '高风险', desc: '产量大幅增加，建议提前对接收购商' },
  { name: '瑞金市', level: 'low', levelText: '低风险', desc: '品牌效应强，市场认可度高' }
])

// 病虫害风险数据
const pestRisks = ref([
  { area: '信丰县', pest: '黄龙病', risk: '高', probability: '65%', advice: '加强木虱监测，及时清除病树' },
  { area: '安远县', pest: '红蜘蛛', risk: '中', probability: '45%', advice: '释放捕食螨，做好预防' },
  { area: '寻乌县', pest: '溃疡病', risk: '高', probability: '58%', advice: '加强药剂防治，注意修剪' },
  { area: '于都县', pest: '潜叶蛾', risk: '低', probability: '25%', advice: '常规监测即可' }
])

function riskTagType(risk: string) {
  const map: Record<string, string> = { '高': 'danger', '中': 'warning', '低': 'success' }
  return map[risk] || 'info'
}

// 渲染产量预测图
function renderProductionChart() {
  nextTick(() => {
    if (!productionRef.value) return
    productionChart = echarts.init(productionRef.value)
    const years = ['2021', '2022', '2023', '2024', '2025', '2026(预测)']
    const actual = [165, 170, 172, 178, 180, null]
    const predicted = [null, null, null, null, 180, 185]
    const upper = [null, null, null, null, 180, 192]
    const lower = [null, null, null, null, 180, 178]
    productionChart.setOption({
      tooltip: { trigger: 'axis' },
      legend: { data: ['实际产量', '预测产量', '预测区间'], top: 0 },
      grid: { left: 60, right: 30, bottom: 30, top: 40 },
      xAxis: { type: 'category', data: years },
      yAxis: { type: 'value', name: '产量(万吨)', min: 150 },
      series: [
        {
          name: '实际产量', type: 'line', data: actual,
          lineStyle: { color: '#2D8B56', width: 2 },
          itemStyle: { color: '#2D8B56' }
        },
        {
          name: '预测产量', type: 'line', data: predicted,
          lineStyle: { color: '#FF8826', width: 2, type: 'dashed' },
          itemStyle: { color: '#FF8826' }
        },
        {
          name: '预测区间', type: 'line', data: upper,
          lineStyle: { opacity: 0 },
          stack: 'confidence',
          symbol: 'none'
        },
        {
          name: '', type: 'line', data: lower.map((v, i) => upper[i] !== null && v !== null ? (upper[i] as number) - v : null),
          lineStyle: { opacity: 0 },
          areaStyle: { color: 'rgba(255,136,38,0.15)' },
          stack: 'confidence',
          symbol: 'none'
        }
      ]
    })
  })
}

// 渲染价格预测图
function renderPriceChart() {
  nextTick(() => {
    if (!priceRef.value) return
    priceChart = echarts.init(priceRef.value)
    const months = ['1月', '2月', '3月', '4月', '5月', '6月', '7月', '8月', '9月', '10月', '11月', '12月']
    const actual = [5.2, 5.0, 4.8, 4.5, 4.3, 4.2, null, null, null, null, null, null]
    const predicted = [null, null, null, null, null, 4.2, 4.5, 4.8, 5.2, 5.5, 4.8, 4.5]
    priceChart.setOption({
      tooltip: { trigger: 'axis' },
      legend: { data: ['实际价格', '预测价格'], top: 0 },
      grid: { left: 60, right: 30, bottom: 30, top: 40 },
      xAxis: { type: 'category', data: months },
      yAxis: { type: 'value', name: '价格(元/斤)', min: 3, max: 7 },
      series: [
        {
          name: '实际价格', type: 'line', data: actual, smooth: true,
          lineStyle: { color: '#2D8B56', width: 2 },
          itemStyle: { color: '#2D8B56' },
          areaStyle: { color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(45,139,86,0.15)' },
            { offset: 1, color: 'rgba(45,139,86,0.02)' }
          ])}
        },
        {
          name: '预测价格', type: 'line', data: predicted, smooth: true,
          lineStyle: { color: '#FF8826', width: 2, type: 'dashed' },
          itemStyle: { color: '#FF8826' }
        }
      ]
    })
  })
}

function handleResize() {
  productionChart?.resize()
  priceChart?.resize()
}

onMounted(() => {
  renderProductionChart()
  renderPriceChart()
  window.addEventListener('resize', handleResize)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  productionChart?.dispose()
  priceChart?.dispose()
})
</script>

<style scoped>
.prediction-page {
  animation: pageFadeIn 0.35s ease;
}
.chart-subtitle {
  font-size: 13px;
  font-weight: 400;
  color: var(--text-secondary);
  margin-left: 8px;
}
.chart-conclusion {
  margin-top: 12px;
  padding: 12px 16px;
  background: rgba(30, 90, 170, 0.08);
  border-radius: 6px;
  font-size: 13px;
  color: var(--text-regular);
  display: flex;
  align-items: flex-start;
  gap: 8px;
  line-height: 1.6;
  border: 1px solid rgba(30, 90, 170, 0.1);
}
.chart-conclusion b {
  color: var(--accent);
}

.risk-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  margin-bottom: 20px;
}
.half-chart {
  margin-bottom: 0;
}

.risk-cards {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}
.risk-card {
  padding: 16px;
  border-radius: 8px;
  border-left: 4px solid;
  background: rgba(10, 22, 40, 0.55);
}
.risk-card.risk-low {
  background: rgba(103, 194, 58, 0.08);
  border-color: #67C23A;
}
.risk-card.risk-medium {
  background: rgba(230, 162, 60, 0.08);
  border-color: #E6A23C;
}
.risk-card.risk-high {
  background: rgba(245, 108, 108, 0.08);
  border-color: #F56C6C;
}
.risk-name {
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 4px;
}
.risk-level {
  font-size: 13px;
  font-weight: 600;
  margin-bottom: 4px;
}
.risk-low .risk-level { color: #67C23A; }
.risk-medium .risk-level { color: #E6A23C; }
.risk-high .risk-level { color: #F56C6C; }
.risk-desc {
  font-size: 12px;
  color: var(--text-secondary);
  line-height: 1.5;
}

@media (max-width: 1366px) {
  .risk-row { grid-template-columns: 1fr; }
}
</style>
