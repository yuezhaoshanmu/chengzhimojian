<template>
  <div class="page-enter">
    <div class="page-header role-page-header">
      <div>
        <h2>农户工作台</h2>
        <p>从小程序农户首页迁移：果园检测、AI 诊断、风险提醒、农事处理闭环。</p>
      </div>
      <div class="header-actions">
        <el-button type="primary" @click="$router.push('/farmer/detect')">
          <el-icon><Camera /></el-icon>
          开始 AI 检测
        </el-button>
        <el-button @click="exportReport">
          <el-icon><Download /></el-icon>
          导出报告
        </el-button>
      </div>
    </div>

    <div class="stats-grid">
      <div class="stat-card">
        <div class="stat-icon blue"><DataAnalysis /></div>
        <div class="stat-info">
          <div class="stat-value">{{ todayCount }}</div>
          <div class="stat-label">今日检测次数</div>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon red"><Warning /></div>
        <div class="stat-info">
          <div class="stat-value">{{ abnormalCount }}</div>
          <div class="stat-label">异常病虫害数量</div>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon orange"><Sunny /></div>
        <div class="stat-info">
          <div class="stat-value">{{ matureCount }}</div>
          <div class="stat-label">成熟果数量</div>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon green"><List /></div>
        <div class="stat-info">
          <div class="stat-value">{{ pendingTasks }}</div>
          <div class="stat-label">待处理任务</div>
        </div>
      </div>
    </div>

    <div class="dashboard-grid">
      <section class="page-card">
        <div class="section-title">
          <span>最近有效检测</span>
          <el-button link type="primary" @click="$router.push('/farmer/history')">查看全部</el-button>
        </div>
        <el-table :data="recentRecords" v-loading="loading" height="360">
          <el-table-column label="标注图" width="92">
            <template #default="{ row }">
              <el-image class="thumb" :src="row.imageUrl" fit="cover" :preview-src-list="[row.imageUrl]" />
            </template>
          </el-table-column>
          <el-table-column prop="createdAt" label="检测时间" min-width="150" />
          <el-table-column prop="objectLabel" label="对象" width="90" />
          <el-table-column prop="diagnosisType" label="诊断类型" min-width="130" />
          <el-table-column label="风险" width="90">
            <template #default="{ row }">
              <el-tag :type="riskTagType(row.riskLevel)" size="small">{{ row.riskLevel }}</el-tag>
            </template>
          </el-table-column>
        </el-table>
      </section>

      <section class="page-card">
        <div class="section-title">
          <span>AI 诊断建议</span>
          <el-tag type="warning" effect="dark">真实检测记录生成</el-tag>
        </div>
        <div class="advice-list">
          <div v-for="item in adviceItems" :key="item.id" class="advice-item">
            <div>
              <strong>{{ item.diagnosisType }}</strong>
              <p>{{ item.advice }}</p>
            </div>
            <el-tag :type="riskTagType(item.riskLevel)" size="small">{{ item.riskLevel }}</el-tag>
          </div>
          <el-empty v-if="!loading && adviceItems.length === 0" description="暂无有效诊断建议" />
        </div>
      </section>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { detectionApi } from '@/api'
import {
  downloadBlob,
  extractRecords,
  isValidHistoryRecord,
  normalizeDetectionRecord,
  riskTagType,
  type NormalizedDetectionRecord
} from '@/utils/records'

const loading = ref(false)
const records = ref<NormalizedDetectionRecord[]>([])

const todayText = new Date().toLocaleDateString('zh-CN', {
  year: 'numeric',
  month: '2-digit',
  day: '2-digit'
}).replace(/\//g, '-')

const todayCount = computed(() => records.value.filter(item => item.createdAt.startsWith(todayText)).length)
const abnormalCount = computed(() => records.value.filter(item => !['低风险', 'low', '健康', '-'].includes(item.riskLevel) && item.diagnosisType !== '健康').length)
const matureCount = computed(() => records.value.filter(item => item.maturity.includes('成熟')).length)
const pendingTasks = computed(() => Math.max(abnormalCount.value, records.value.filter(item => item.riskLevel.includes('中') || item.riskLevel.includes('高')).length))
const recentRecords = computed(() => records.value.slice(0, 8))
const adviceItems = computed(() => records.value.filter(item => item.advice).slice(0, 5))

async function loadRecords() {
  loading.value = true
  try {
    const res: any = await detectionApi.getDetectionRecords({ type: 'all', page: 1, pageSize: 30 })
    records.value = extractRecords(res)
      .filter(isValidHistoryRecord)
      .map(normalizeDetectionRecord)
  } catch {
    records.value = []
  } finally {
    loading.value = false
  }
}

async function exportReport() {
  try {
    const blob = await detectionApi.exportRecentReport() as unknown as Blob
    downloadBlob(blob)
    ElMessage.success('已导出最近 20 条有效检测报告')
  } catch (err: any) {
    ElMessage.error(err?.message || '导出失败')
  }
}

onMounted(loadRecords)
</script>

<style scoped>
.role-page-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.header-actions {
  display: flex;
  gap: 10px;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
  margin-bottom: 16px;
}

.stat-icon.blue { background: linear-gradient(135deg, #1E5AAA, #409EFF); }
.stat-icon.red { background: linear-gradient(135deg, #C0392B, #F56C6C); }
.stat-icon.orange { background: linear-gradient(135deg, #E67E22, #F0B35D); }
.stat-icon.green { background: linear-gradient(135deg, #1B8A4D, #67C23A); }

.dashboard-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.5fr) minmax(360px, 0.8fr);
  gap: 16px;
}

.section-title {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 14px;
  font-weight: 700;
  color: var(--text-primary);
}

.thumb {
  width: 60px;
  height: 46px;
  border-radius: 6px;
  border: 1px solid var(--border-light);
}

.advice-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.advice-item {
  display: flex;
  justify-content: space-between;
  gap: 14px;
  padding: 14px;
  border: 1px solid var(--border-light);
  border-radius: 8px;
  background: rgba(10, 22, 40, 0.45);
}

.advice-item strong {
  color: var(--text-primary);
}

.advice-item p {
  margin-top: 6px;
  color: var(--text-regular);
  line-height: 1.6;
}
</style>
