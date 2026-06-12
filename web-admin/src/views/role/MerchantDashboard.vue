<template>
  <div class="page-enter">
    <div class="page-header role-page-header">
      <div>
        <h2>商户工作台</h2>
        <p>从小程序商户/采购端迁移：批次质量、成熟度、大小等级、风险预警与报告下载。</p>
      </div>
      <el-button type="primary" @click="$router.push('/merchant/batches')">
        <el-icon><Goods /></el-icon>
        查看供应批次
      </el-button>
    </div>

    <div class="stats-grid">
      <div class="stat-card">
        <div class="stat-icon blue"><Box /></div>
        <div class="stat-info"><div class="stat-value">{{ records.length }}</div><div class="stat-label">最近批次</div></div>
      </div>
      <div class="stat-card">
        <div class="stat-icon green"><Medal /></div>
        <div class="stat-info"><div class="stat-value">{{ premiumRate }}%</div><div class="stat-label">优果率</div></div>
      </div>
      <div class="stat-card">
        <div class="stat-icon red"><Warning /></div>
        <div class="stat-info"><div class="stat-value">{{ defectRate }}%</div><div class="stat-label">劣果率/风险率</div></div>
      </div>
      <div class="stat-card">
        <div class="stat-icon orange"><Download /></div>
        <div class="stat-info"><div class="stat-value">20</div><div class="stat-label">报告导出上限</div></div>
      </div>
    </div>

    <div class="dashboard-grid">
      <section class="page-card">
        <div class="section-title">质量等级分布</div>
        <div v-for="item in qualityDistribution" :key="item.label" class="metric-row">
          <span>{{ item.label }}</span>
          <el-progress :percentage="item.percent" :color="item.color" />
        </div>
      </section>
      <section class="page-card">
        <div class="section-title">成熟度 / 大小分布</div>
        <div v-for="item in maturityDistribution" :key="item.label" class="metric-row">
          <span>{{ item.label }}</span>
          <el-progress :percentage="item.percent" color="#E67E22" />
        </div>
      </section>
    </div>

    <section class="page-card table-card">
      <div class="section-title">
        <span>风险批次预警</span>
        <el-button link type="primary" @click="$router.push('/merchant/reports')">下载质检报告</el-button>
      </div>
      <el-table :data="riskRecords" v-loading="loading" height="320">
        <el-table-column prop="createdAt" label="检测时间" min-width="150" />
        <el-table-column prop="diagnosisType" label="诊断类型" min-width="150" />
        <el-table-column prop="qualityGrade" label="品质" width="100" />
        <el-table-column prop="maturity" label="成熟度" width="110" />
        <el-table-column prop="sizeGrade" label="大小等级" width="110" />
        <el-table-column label="风险" width="100">
          <template #default="{ row }"><el-tag :type="riskTagType(row.riskLevel)" size="small">{{ row.riskLevel }}</el-tag></template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!loading && riskRecords.length === 0" description="暂无风险批次" />
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { detectionApi } from '@/api'
import { extractRecords, isValidHistoryRecord, normalizeDetectionRecord, riskTagType, type NormalizedDetectionRecord } from '@/utils/records'

const loading = ref(false)
const records = ref<NormalizedDetectionRecord[]>([])

const premiumRate = computed(() => ratio(records.value.filter(item => item.qualityGrade.includes('优')).length))
const defectRate = computed(() => ratio(records.value.filter(item => item.qualityGrade.includes('次') || item.riskLevel.includes('高')).length))
const riskRecords = computed(() => records.value.filter(item => item.riskLevel.includes('中') || item.riskLevel.includes('高') || item.qualityGrade.includes('次')).slice(0, 10))

const qualityDistribution = computed(() => [
  distributionItem('优等果', records.value.filter(item => item.qualityGrade.includes('优')).length, '#67C23A'),
  distributionItem('中等果', records.value.filter(item => item.qualityGrade.includes('中')).length, '#E6A23C'),
  distributionItem('次果/风险果', records.value.filter(item => item.qualityGrade.includes('次') || item.riskLevel.includes('高')).length, '#F56C6C')
])

const maturityDistribution = computed(() => [
  distributionItem('成熟', records.value.filter(item => item.maturity.includes('成熟')).length, '#E67E22'),
  distributionItem('未成熟/转色', records.value.filter(item => item.maturity.includes('未') || item.maturity.includes('转')).length, '#409EFF'),
  distributionItem('大果/中果', records.value.filter(item => item.sizeGrade.includes('大') || item.sizeGrade.includes('中')).length, '#67C23A')
])

function ratio(value: number) {
  return records.value.length ? Math.round(value / records.value.length * 100) : 0
}

function distributionItem(label: string, value: number, color: string) {
  return { label: `${label}（${value}）`, percent: ratio(value), color }
}

async function loadRecords() {
  loading.value = true
  try {
    const res: any = await detectionApi.getDetectionRecords({ type: 'all', page: 1, pageSize: 80 })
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
.role-page-header,
.section-title {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}
.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
  margin-bottom: 16px;
}
.stat-icon.blue { background: linear-gradient(135deg, #1E5AAA, #409EFF); }
.stat-icon.green { background: linear-gradient(135deg, #1B8A4D, #67C23A); }
.stat-icon.red { background: linear-gradient(135deg, #C0392B, #F56C6C); }
.stat-icon.orange { background: linear-gradient(135deg, #E67E22, #F0B35D); }
.dashboard-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
  margin-bottom: 16px;
}
.section-title {
  margin-bottom: 14px;
  font-weight: 700;
  color: var(--text-primary);
}
.metric-row {
  display: grid;
  grid-template-columns: 150px minmax(0, 1fr);
  align-items: center;
  gap: 14px;
  margin-bottom: 14px;
  color: var(--text-regular);
}
.table-card {
  margin-top: 16px;
}
</style>
