<template>
  <div class="pest-page">
    <div class="page-header">
      <h2>病虫害监管</h2>
      <p>病虫害检测记录、区域分布、趋势分析与知识库管理</p>
    </div>

    <el-tabs v-model="activeTab" type="border-card">
      <!-- Tab1: 检测记录台账 -->
      <el-tab-pane label="检测记录台账" name="records">
        <div class="filter-bar">
          <el-select v-model="recordFilter.type" placeholder="检测类型" clearable style="width: 130px">
            <el-option label="病虫害" value="pest" />
            <el-option label="品质" value="quality" />
          </el-select>
          <el-input v-model="recordFilter.user" placeholder="农户ID" clearable style="width: 150px" />
          <el-button type="primary" @click="loadRecords">查询</el-button>
        </div>
        <el-table :data="records" stripe v-loading="recordLoading">
          <el-table-column label="原图" width="90">
            <template #default="{ row }">
              <el-image v-if="row.image" :src="row.image" style="width:60px;height:60px;border-radius:4px" fit="cover"
                :preview-src-list="[row.image]" preview-teleported />
              <div v-else style="width:60px;height:60px;border-radius:4px;background:var(--bg-gray);display:flex;align-items:center;justify-content:center;color:var(--text-placeholder);font-size:20px">
                <el-icon><Picture /></el-icon>
              </div>
            </template>
          </el-table-column>
          <el-table-column prop="result" label="AI检测结果" min-width="140" />
          <el-table-column prop="confidence" label="置信度" width="100">
            <template #default="{ row }">
              <span :style="{ color: row.confidence >= 0.8 ? '#2D8B56' : row.confidence >= 0.5 ? '#E6A23C' : '#F56C6C' }">
                {{ (row.confidence * 100).toFixed(1) }}%
              </span>
            </template>
          </el-table-column>
          <el-table-column prop="user_name" label="农户" width="100" />
          <el-table-column prop="created_at" label="检测时间" width="170" />
          <el-table-column prop="is_anomalous" label="异常标记" width="100">
            <template #default="{ row }">
              <el-tag :type="row.is_anomalous ? 'danger' : 'info'" size="small">
                {{ row.is_anomalous ? '异常' : '正常' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="100">
            <template #default="{ row }">
              <el-button
                :type="row.is_anomalous ? 'info' : 'danger'"
                link size="small"
                @click="toggleAnomalous(row)"
              >
                {{ row.is_anomalous ? '取消标记' : '标记异常' }}
              </el-button>
            </template>
          </el-table-column>
        </el-table>
        <div class="pagination-wrap">
          <el-pagination
            v-model:current-page="recordPage"
            :page-size="10"
            :total="recordTotal"
            layout="total, prev, pager, next"
            @current-change="loadRecords"
          />
        </div>
      </el-tab-pane>

      <!-- Tab2: 区域分布统计 -->
      <el-tab-pane label="区域分布统计" name="distribution">
        <div class="chart-row">
          <div class="chart-box half-chart">
            <div class="chart-title">赣南各县区病虫害分布</div>
            <div v-if="distributionLoading" style="height:320px;display:flex;align-items:center;justify-content:center">
              <el-icon class="is-loading" :size="24" color="var(--accent)"><Loading /></el-icon>
            </div>
            <template v-else>
              <div v-if="areaDistributionData.length === 0" class="chart-empty">暂无数据</div>
              <div v-else ref="areaBarRef" class="chart-container"></div>
            </template>
          </div>
          <div class="chart-box half-chart">
            <div class="chart-title">病种分布</div>
            <div v-if="distributionLoading" style="height:320px;display:flex;align-items:center;justify-content:center">
              <el-icon class="is-loading" :size="24" color="var(--accent)"><Loading /></el-icon>
            </div>
            <template v-else>
              <div v-if="typeDistributionData.length === 0" class="chart-empty">暂无数据</div>
              <div v-else ref="typePieRef" class="chart-container"></div>
            </template>
          </div>
        </div>
        <!-- 区域-病种热力图 -->
        <div class="chart-box" style="margin-top:16px">
          <div class="chart-title">区域×病种 热力分布</div>
          <div v-if="heatmapLoading" style="height:360px;display:flex;align-items:center;justify-content:center">
            <el-icon class="is-loading" :size="24" color="var(--accent)"><Loading /></el-icon>
          </div>
          <template v-else>
            <div v-if="heatmapData.length === 0" class="chart-empty">暂无数据</div>
            <div v-else ref="heatmapRef" class="chart-container" style="height:360px"></div>
          </template>
        </div>
      </el-tab-pane>

      <!-- Tab3: 趋势分析 -->
      <el-tab-pane label="趋势分析" name="trend">
        <div class="chart-box">
          <div class="chart-title">月度病虫害趋势（按病害类型）</div>
          <div v-if="trendLoading" style="height:360px;display:flex;align-items:center;justify-content:center">
            <el-icon class="is-loading" :size="24" color="var(--accent)"><Loading /></el-icon>
          </div>
          <template v-else>
            <div v-if="trendData.length === 0" class="chart-empty">暂无数据</div>
            <div v-else ref="trendLineRef" class="chart-container" style="height: 360px"></div>
          </template>
        </div>
        <div class="season-cards">
          <div class="season-card" v-for="s in seasonData" :key="s.name">
            <div class="season-name">{{ s.name }}</div>
            <div class="season-pest">{{ s.pests }}</div>
            <div class="season-level" :style="{ color: s.color }">{{ s.level }}</div>
          </div>
        </div>
      </el-tab-pane>

      <!-- Tab4: 知识库管理 -->
      <el-tab-pane label="知识库管理" name="knowledge">
        <div class="filter-bar">
          <el-input v-model="knowledgeKeyword" placeholder="搜索病害名称" clearable style="width: 240px">
            <template #prefix><el-icon><Search /></el-icon></template>
          </el-input>
          <el-button type="primary" @click="loadKnowledge">查询</el-button>
          <el-button type="primary" @click="openKnowledgeForm()">新增知识</el-button>
        </div>
        <el-table :data="knowledgeList" stripe v-loading="knowledgeLoading">
          <el-table-column prop="name" label="病害名称" width="130" />
          <el-table-column prop="symptoms" label="症状描述" min-width="200" show-overflow-tooltip />
          <el-table-column prop="season" label="高发季节" width="100" />
          <el-table-column prop="prevention" label="防治方案" min-width="200" show-overflow-tooltip />
          <el-table-column label="参考图" width="90">
            <template #default="{ row }">
              <el-image v-if="row.reference_image" :src="row.reference_image"
                style="width:50px;height:50px;border-radius:4px" fit="cover"
                :preview-src-list="[row.reference_image]" preview-teleported />
              <span v-else style="color:#C0C4CC">无</span>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="150" fixed="right">
            <template #default="{ row }">
              <el-button type="primary" link size="small" @click="openKnowledgeForm(row)">编辑</el-button>
              <el-button type="danger" link size="small" @click="deleteKnowledge(row)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
        <div class="pagination-wrap">
          <el-pagination
            v-model:current-page="knowledgePage"
            :page-size="10"
            :total="knowledgeTotal"
            layout="total, prev, pager, next"
            @current-change="loadKnowledge"
          />
        </div>
      </el-tab-pane>
    </el-tabs>

    <!-- 知识库新增/编辑弹窗 -->
    <el-dialog v-model="knowledgeFormVisible" :title="knowledgeForm.id ? '编辑知识' : '新增知识'" width="600px">
      <el-form ref="knowledgeFormRef" :model="knowledgeForm" :rules="knowledgeRules" label-width="90px">
        <el-form-item label="病害名称" prop="name">
          <el-input v-model="knowledgeForm.name" placeholder="请输入病害名称" />
        </el-form-item>
        <el-form-item label="症状描述" prop="symptoms">
          <el-input v-model="knowledgeForm.symptoms" type="textarea" :rows="3" placeholder="请输入症状描述" />
        </el-form-item>
        <el-form-item label="高发季节" prop="season">
          <el-input v-model="knowledgeForm.season" placeholder="如：春夏季" />
        </el-form-item>
        <el-form-item label="防治方案" prop="prevention">
          <el-input v-model="knowledgeForm.prevention" type="textarea" :rows="3" placeholder="请输入防治方案" />
        </el-form-item>
        <el-form-item label="参考图URL">
          <el-input v-model="knowledgeForm.reference_image" placeholder="图片URL地址" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="knowledgeFormVisible = false">取消</el-button>
        <el-button type="primary" @click="submitKnowledge">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, onBeforeUnmount, watch, nextTick } from 'vue'
import * as echarts from 'echarts'
import { ElMessage, ElMessageBox } from 'element-plus'
import type { FormInstance, FormRules } from 'element-plus'
import { pestApi, detectionApi } from '@/api'

const activeTab = ref('records')

// ===== Tab1: 检测记录 =====
const recordLoading = ref(false)
const records = ref<any[]>([])
const recordPage = ref(1)
const recordTotal = ref(0)
const recordFilter = reactive({ type: '', user: '' })

async function loadRecords() {
  recordLoading.value = true
  try {
    const res: any = await detectionApi.getRecords({
      type: recordFilter.type || undefined,
      user_id: recordFilter.user ? Number(recordFilter.user) : undefined,
      page: recordPage.value,
      pageSize: 10
    })
    if (res.code === 0) {
      records.value = res.data.records || res.data.items || []
      recordTotal.value = res.data.total || 0
    }
  } catch {
    records.value = []
    recordTotal.value = 0
  } finally {
    recordLoading.value = false
  }
}

async function toggleAnomalous(row: any) {
  try {
    const res: any = await detectionApi.flagRecord(row.id, !row.is_anomalous)
    if (res.code === 0) {
      row.is_anomalous = !row.is_anomalous
      ElMessage.success('操作成功')
    }
  } catch {
    ElMessage.error('操作失败，请重试')
  }
}

// ===== Tab2: 区域分布 =====
const areaBarRef = ref<HTMLElement>()
const typePieRef = ref<HTMLElement>()
const heatmapRef = ref<HTMLElement>()
let areaBarChart: echarts.ECharts | null = null
let typePieChart: echarts.ECharts | null = null
let heatmapChart: echarts.ECharts | null = null
const distributionLoading = ref(false)
const heatmapLoading = ref(false)
const areaDistributionData = ref<any[]>([])
const typeDistributionData = ref<any[]>([])
const heatmapData = ref<any[]>([])

async function loadDistribution() {
  distributionLoading.value = true
  heatmapLoading.value = true
  try {
    // 获取统计概览（病种分布+区域分布）
    const statsRes: any = await pestApi.getStatistics()
    const statsData = statsRes.data || statsRes
    typeDistributionData.value = statsData.type_distribution || []
    areaDistributionData.value = statsData.area_distribution || []

    // 获取区域热力图数据
    const regionRes: any = await pestApi.getAreaHeatmap()
    const regionData = regionRes.data || regionRes
    heatmapData.value = Array.isArray(regionData) ? regionData : []
  } catch {
    areaDistributionData.value = []
    typeDistributionData.value = []
    heatmapData.value = []
  } finally {
    distributionLoading.value = false
    heatmapLoading.value = false
  }

  // 等待 DOM 更新后渲染图表（此时 v-else 分支已渲染，chart-container 元素存在）
  await nextTick()
  renderDistributionCharts()
}

function renderDistributionCharts() {
  // 销毁旧图表实例
  areaBarChart?.dispose(); areaBarChart = null
  typePieChart?.dispose(); typePieChart = null
  heatmapChart?.dispose(); heatmapChart = null

  // 区域柱状图
  const areaDist = areaDistributionData.value
  if (areaBarRef.value && areaDist.length > 0) {
    areaBarChart = echarts.init(areaBarRef.value)
    const areas = areaDist.map((i: any) => i.orchard_name || i.address || '未知')
    const counts = areaDist.map((i: any) => i.count)
    areaBarChart.setOption({
      tooltip: { trigger: 'axis' },
      grid: { left: 100, right: 20, bottom: 30, top: 20 },
      xAxis: { type: 'value', axisLabel: { color: '#A0B4C8' }, splitLine: { lineStyle: { color: 'rgba(30,90,170,0.1)' } } },
      yAxis: { type: 'category', data: areas.reverse(), axisLabel: { fontSize: 11, color: '#A0B4C8' } },
      series: [{
        type: 'bar',
        data: counts.reverse(),
        barWidth: 16,
        itemStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 1, 0, [
            { offset: 0, color: '#1E5AAA' }, { offset: 1, color: '#E67E22' }
          ]),
          borderRadius: [0, 4, 4, 0]
        }
      }]
    })
  }

  // 病种饼图
  const typeDist = typeDistributionData.value
  if (typePieRef.value && typeDist.length > 0) {
    typePieChart = echarts.init(typePieRef.value)
    typePieChart.setOption({
      tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
      legend: { orient: 'vertical', right: 10, top: 'center', textStyle: { color: '#A0B4C8' } },
      color: ['#E67E22', '#1E5AAA', '#409EFF', '#E6A23C', '#909399', '#67C23A', '#F56C6C', '#9B59B6'],
      series: [{
        type: 'pie', radius: ['40%', '70%'], center: ['40%', '50%'],
        label: { show: false },
        emphasis: { label: { show: true, fontSize: 14, fontWeight: 'bold', color: '#D0DCE8' } },
        data: typeDist.map((i: any) => ({ name: i.pest_type, value: i.count }))
      }]
    })
  }

  // 区域×病种热力图
  const regions = heatmapData.value
  if (heatmapRef.value && regions.length > 0) {
    heatmapChart = echarts.init(heatmapRef.value)

    const areaNames = regions.map((r: any) => r.region)
    const diseaseSet = new Set<string>()
    regions.forEach((r: any) => {
      (r.type_breakdown || []).forEach((t: any) => diseaseSet.add(t.pest_type))
    })
    const diseaseNames = [...diseaseSet]
    const maxCount = Math.max(...regions.flatMap((r: any) => (r.type_breakdown || []).map((t: any) => t.count)), 1)

    const seriesData: number[][] = []
    regions.forEach((r: any, yIdx: number) => {
      (r.type_breakdown || []).forEach((t: any) => {
        const xIdx = diseaseNames.indexOf(t.pest_type)
        seriesData.push([xIdx, yIdx, t.count])
      })
    })

    heatmapChart.setOption({
      tooltip: {
        formatter: (p: any) => {
          const d = p.data
          return `${areaNames[d[1]]} - ${diseaseNames[d[0]]}<br/>发病数：${d[2]}`
        }
      },
      grid: { left: 100, right: 80, bottom: 40, top: 10 },
      xAxis: {
        type: 'category', data: diseaseNames,
        axisLabel: { color: '#A0B4C8', fontSize: 11, rotate: 30 },
        splitArea: { show: true, areaStyle: { color: ['rgba(30,90,170,0.03)', 'rgba(30,90,170,0.06)'] } }
      },
      yAxis: {
        type: 'category', data: areaNames,
        axisLabel: { color: '#A0B4C8', fontSize: 11 }
      },
      visualMap: {
        min: 0, max: maxCount,
        calculable: true, orient: 'vertical', right: 0, top: 'center',
        inRange: { color: ['#0C1A32', '#1E5AAA', '#E67E22', '#F56C6C'] },
        textStyle: { color: '#A0B4C8' }
      },
      series: [{
        type: 'heatmap', data: seriesData,
        label: { show: true, color: '#D0DCE8', fontSize: 11 },
        emphasis: { itemStyle: { shadowBlur: 10, shadowColor: 'rgba(0,0,0,0.5)' } }
      }]
    })
  }
}

// ===== Tab3: 趋势分析 =====
const trendLineRef = ref<HTMLElement>()
let trendLineChart: echarts.ECharts | null = null
const trendLoading = ref(false)
const trendData = ref<any[]>([])
const seasonData = ref<any[]>([])

async function loadTrend() {
  trendLoading.value = true
  try {
    const res: any = await pestApi.getTrend()
    const data = res.data || res
    const trendList = Array.isArray(data) ? data : (data.monthly_trend || [])
    trendData.value = trendList
  } catch {
    trendData.value = []
  } finally {
    trendLoading.value = false
  }

  // 等待 DOM 更新后渲染图表
  await nextTick()
  if (trendData.value.length > 0) {
    renderTrendChartFromData(trendData.value)
  }

  // 同时加载季节风险数据
  loadSeasonData()
}

async function loadSeasonData() {
  try {
    const res: any = await pestApi.getSeasonAnalysis()
    const data = res.data || res
    if (Array.isArray(data) && data.length > 0) {
      seasonData.value = data
    }
  } catch {
    // 保持默认空数组
  }
}

function renderTrendChartFromData(trendList: any[]) {
  if (!trendLineRef.value) return

  // 销毁旧图表
  trendLineChart?.dispose()
  trendLineChart = echarts.init(trendLineRef.value)

  // 提取月份列表
  const months = trendList.map((i: any) => i.month)

  // 收集所有病害类型
  const diseaseSet = new Set<string>()
  trendList.forEach((i: any) => {
    (i.type_breakdown || []).forEach((t: any) => diseaseSet.add(t.pest_type))
  })
  const diseaseNames = [...diseaseSet]
  const colors = ['#E67E22', '#1E5AAA', '#67C23A', '#F56C6C', '#409EFF', '#E6A23C', '#9B59B6', '#909399']

  // 如果有按类型分类的数据，绘制多线图
  if (diseaseNames.length > 0) {
    const series = diseaseNames.map((name, idx) => {
      const data = months.map((month, mIdx) => {
        const item = trendList[mIdx]
        const found = (item.type_breakdown || []).find((t: any) => t.pest_type === name)
        return found ? found.count : 0
      })
      return {
        name,
        type: 'line' as const,
        smooth: true,
        data,
        lineStyle: { color: colors[idx % colors.length], width: 2 },
        itemStyle: { color: colors[idx % colors.length] },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: colors[idx % colors.length] + '26' },
            { offset: 1, color: 'rgba(0,0,0,0)' }
          ])
        }
      }
    })

    trendLineChart.setOption({
      tooltip: { trigger: 'axis' },
      legend: {
        data: diseaseNames,
        textStyle: { color: '#A0B4C8' },
        bottom: 0
      },
      grid: { left: 50, right: 30, bottom: 50, top: 20 },
      xAxis: { type: 'category', data: months, boundaryGap: false, axisLabel: { color: '#A0B4C8' } },
      yAxis: { type: 'value', name: '发病数', axisLabel: { color: '#A0B4C8' }, splitLine: { lineStyle: { color: 'rgba(30,90,170,0.1)' } } },
      series
    })
  } else {
    // 单线图
    const counts = trendList.map((i: any) => i.total_count)
    trendLineChart.setOption({
      tooltip: { trigger: 'axis' },
      grid: { left: 50, right: 30, bottom: 30, top: 20 },
      xAxis: { type: 'category', data: months, boundaryGap: false, axisLabel: { color: '#A0B4C8' } },
      yAxis: { type: 'value', name: '发病数', axisLabel: { color: '#A0B4C8' }, splitLine: { lineStyle: { color: 'rgba(30,90,170,0.1)' } } },
      series: [{
        type: 'line', smooth: true, data: counts,
        lineStyle: { color: '#E67E22', width: 2 },
        itemStyle: { color: '#E67E22' },
        areaStyle: { color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: 'rgba(230,126,34,0.3)' },
          { offset: 1, color: 'rgba(230,126,34,0.02)' }
        ])}
      }]
    })
  }
}

// ===== Tab4: 知识库管理 =====
const knowledgeLoading = ref(false)
const knowledgeList = ref<any[]>([])
const knowledgePage = ref(1)
const knowledgeTotal = ref(0)
const knowledgeKeyword = ref('')
const knowledgeFormVisible = ref(false)
const knowledgeFormRef = ref<FormInstance>()
const knowledgeForm = reactive({
  id: 0, name: '', symptoms: '', season: '', prevention: '', reference_image: ''
})
const knowledgeRules: FormRules = {
  name: [{ required: true, message: '请输入病害名称', trigger: 'blur' }],
  symptoms: [{ required: true, message: '请输入症状描述', trigger: 'blur' }],
  prevention: [{ required: true, message: '请输入防治方案', trigger: 'blur' }]
}

async function loadKnowledge() {
  knowledgeLoading.value = true
  try {
    const res: any = await pestApi.getKnowledge({
      keyword: knowledgeKeyword.value || undefined,
      page: knowledgePage.value,
      pageSize: 10
    })
    if (res.code === 0) {
      knowledgeList.value = res.data.records || res.data.items || []
      knowledgeTotal.value = res.data.total || 0
    }
  } catch {
    knowledgeList.value = []
    knowledgeTotal.value = 0
  } finally {
    knowledgeLoading.value = false
  }
}

function openKnowledgeForm(row?: any) {
  if (row) {
    Object.assign(knowledgeForm, row)
  } else {
    Object.assign(knowledgeForm, { id: 0, name: '', symptoms: '', season: '', prevention: '', reference_image: '' })
  }
  knowledgeFormVisible.value = true
}

async function submitKnowledge() {
  const valid = await knowledgeFormRef.value?.validate().catch(() => false)
  if (!valid) return
  try {
    const api = knowledgeForm.id
      ? pestApi.updateKnowledge(knowledgeForm.id, knowledgeForm)
      : pestApi.addKnowledge(knowledgeForm)
    const res: any = await api
    if (res.code === 0) {
      ElMessage.success(knowledgeForm.id ? '更新成功' : '新增成功')
      knowledgeFormVisible.value = false
      loadKnowledge()
    }
  } catch {
    ElMessage.error('操作失败，请重试')
  }
}

async function deleteKnowledge(row: any) {
  try {
    await ElMessageBox.confirm(`确定删除"${row.name}"吗？`, '删除确认', { type: 'warning' })
    const res: any = await pestApi.deleteKnowledge(row.id)
    if (res.code === 0) {
      ElMessage.success('删除成功')
      loadKnowledge()
    }
  } catch {
    // 用户取消
  }
}

// 图表自适应
function handleResize() {
  areaBarChart?.resize()
  typePieChart?.resize()
  heatmapChart?.resize()
  trendLineChart?.resize()
}

// 切换Tab时加载对应数据
watch(activeTab, (val) => {
  if (val === 'distribution') loadDistribution()
  if (val === 'trend') loadTrend()
})

onMounted(() => {
  loadRecords()
  window.addEventListener('resize', handleResize)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  areaBarChart?.dispose()
  typePieChart?.dispose()
  heatmapChart?.dispose()
  trendLineChart?.dispose()
})
</script>

<style scoped>
.pest-page {
  animation: pageFadeIn 0.35s ease;
}
.chart-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  margin-bottom: 16px;
}
.half-chart .chart-container {
  height: 320px;
}
.chart-empty {
  height: 320px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-secondary);
  font-size: 14px;
}
.season-cards {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-top: 16px;
}
.season-card {
  background: var(--bg-white);
  border-radius: 8px;
  padding: 20px;
  box-shadow: 0 1px 4px rgba(0,0,0,0.2);
  border: 1px solid var(--border-light);
  text-align: center;
}
.season-name {
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 8px;
}
.season-pest {
  font-size: 13px;
  color: var(--text-regular);
  margin-bottom: 8px;
}
.season-level {
  font-size: 14px;
  font-weight: 600;
}

@media (max-width: 1366px) {
  .season-cards { grid-template-columns: repeat(2, 1fr); }
}
</style>
