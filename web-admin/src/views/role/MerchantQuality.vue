<template>
  <div class="page-enter">
    <div class="page-header">
      <h2>果品质量检测</h2>
      <p>面向采购和入库决策的质量总览，展示品质等级、成熟度、大小等级和标注图。</p>
    </div>

    <div class="quality-grid">
      <section class="page-card">
        <div class="section-title">品质等级</div>
        <div v-for="item in qualityRows" :key="item.label" class="metric-row">
          <span>{{ item.label }}</span>
          <el-progress :percentage="item.percent" :color="item.color" />
        </div>
      </section>
      <section class="page-card">
        <div class="section-title">成熟度</div>
        <div v-for="item in maturityRows" :key="item.label" class="metric-row">
          <span>{{ item.label }}</span>
          <el-progress :percentage="item.percent" color="#E67E22" />
        </div>
      </section>
      <section class="page-card">
        <div class="section-title">大小等级</div>
        <div v-for="item in sizeRows" :key="item.label" class="metric-row">
          <span>{{ item.label }}</span>
          <el-progress :percentage="item.percent" color="#409EFF" />
        </div>
      </section>
    </div>

    <section class="page-card">
      <div class="section-title with-action">
        <span>最近质检样本</span>
        <el-button @click="loadRecords" :loading="loading">
          <el-icon><Refresh /></el-icon>
          刷新
        </el-button>
      </div>
      <el-table :data="records.slice(0, 12)" v-loading="loading" height="420">
        <el-table-column label="标注图" width="110">
          <template #default="{ row }"><el-image class="thumb" :src="row.imageUrl" fit="cover" :preview-src-list="[row.imageUrl]" /></template>
        </el-table-column>
        <el-table-column prop="createdAt" label="检测时间" min-width="150" />
        <el-table-column prop="qualityGrade" label="品质等级" width="110" />
        <el-table-column prop="maturity" label="成熟度" width="110" />
        <el-table-column prop="sizeGrade" label="大小等级" width="110" />
        <el-table-column prop="diagnosisType" label="诊断类型" min-width="150" />
        <el-table-column label="置信度" width="100">
          <template #default="{ row }">{{ percent(row.confidence) }}</template>
        </el-table-column>
      </el-table>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { detectionApi } from '@/api'
import { extractRecords, isValidHistoryRecord, normalizeDetectionRecord, percent, type NormalizedDetectionRecord } from '@/utils/records'

const loading = ref(false)
const records = ref<NormalizedDetectionRecord[]>([])

const qualityRows = computed(() => [
  row('优等', countBy('qualityGrade', '优'), '#67C23A'),
  row('中等', countBy('qualityGrade', '中'), '#E6A23C'),
  row('次果/风险', records.value.filter(item => item.qualityGrade.includes('次') || item.riskLevel.includes('高')).length, '#F56C6C')
])

const maturityRows = computed(() => [
  row('成熟', countBy('maturity', '成熟'), '#E67E22'),
  row('转色', countBy('maturity', '转'), '#409EFF'),
  row('未成熟', countBy('maturity', '未'), '#909399')
])

const sizeRows = computed(() => [
  row('大果', countBy('sizeGrade', '大'), '#409EFF'),
  row('中果', countBy('sizeGrade', '中'), '#67C23A'),
  row('小果', countBy('sizeGrade', '小'), '#E6A23C')
])

function countBy(field: keyof NormalizedDetectionRecord, keyword: string) {
  return records.value.filter(item => String(item[field]).includes(keyword)).length
}

function row(label: string, value: number, color: string) {
  const percentValue = records.value.length ? Math.round(value / records.value.length * 100) : 0
  return { label: `${label}（${value}）`, percent: percentValue, color }
}

async function loadRecords() {
  loading.value = true
  try {
    const res: any = await detectionApi.getDetectionRecords({ type: 'all', page: 1, pageSize: 100 })
    records.value = extractRecords(res).filter(isValidHistoryRecord).map(normalizeDetectionRecord)
  } catch {
    records.value = []
  } finally {
    loading.value = false
  }
}

onMounted(loadRecords)
</script>

<style scoped>
.quality-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
  margin-bottom: 16px;
}

.section-title {
  margin-bottom: 14px;
  font-weight: 700;
  color: var(--text-primary);
}

.section-title.with-action {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.metric-row {
  display: grid;
  grid-template-columns: 120px minmax(0, 1fr);
  align-items: center;
  gap: 12px;
  margin-bottom: 14px;
  color: var(--text-regular);
}

.thumb {
  width: 74px;
  height: 54px;
  border-radius: 6px;
  border: 1px solid var(--border-light);
}
</style>
