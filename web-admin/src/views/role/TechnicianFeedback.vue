<template>
  <div class="page-enter">
    <div class="page-header role-page-header">
      <div>
        <h2>误识别反馈处理</h2>
        <p>技术运维可查看失败/无目标/异常记录，并标记需要复核的有效检测结果。</p>
      </div>
      <el-button @click="loadData" :loading="loading">
        <el-icon><Refresh /></el-icon>
        刷新
      </el-button>
    </div>

    <div class="feedback-grid">
      <section class="page-card">
        <div class="section-title">异常 / 失败记录</div>
        <el-table :data="invalidRecords" v-loading="loading" height="420">
          <el-table-column prop="created_at" label="时间" min-width="150" />
          <el-table-column prop="status" label="状态" width="110" />
          <el-table-column prop="disease_type" label="诊断" min-width="150" />
          <el-table-column prop="source" label="来源" width="100" />
        </el-table>
        <el-empty v-if="!loading && invalidRecords.length === 0" description="暂无落库异常记录" />
      </section>

      <section class="page-card">
        <div class="section-title">有效记录复核</div>
        <el-table :data="validRecords" v-loading="loading" height="420">
          <el-table-column prop="createdAt" label="时间" min-width="150" />
          <el-table-column prop="diagnosisType" label="诊断" min-width="140" />
          <el-table-column prop="riskLevel" label="风险" width="90" />
          <el-table-column label="操作" width="120">
            <template #default="{ row }">
              <el-button size="small" type="warning" plain @click="flag(row)">标记异常</el-button>
            </template>
          </el-table-column>
        </el-table>
      </section>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { detectionApi, opsApi } from '@/api'
import { extractRecords, isValidHistoryRecord, normalizeDetectionRecord, type NormalizedDetectionRecord } from '@/utils/records'
import { unwrapApiData } from '@/utils/apiData'

const loading = ref(false)
const invalidRecords = ref<any[]>([])
const validRecords = ref<NormalizedDetectionRecord[]>([])

async function loadData() {
  loading.value = true
  try {
    const [invalidRes, recordsRes] = await Promise.allSettled([
      opsApi.getInvalidRecords(),
      detectionApi.getDetectionRecords({ type: 'all', page: 1, pageSize: 40 })
    ])
    invalidRecords.value = invalidRes.status === 'fulfilled' ? (unwrapApiData(invalidRes.value) || []) : []
    validRecords.value = recordsRes.status === 'fulfilled'
      ? extractRecords(recordsRes.value).filter(isValidHistoryRecord).map(normalizeDetectionRecord).slice(0, 20)
      : []
  } finally {
    loading.value = false
  }
}

async function flag(row: NormalizedDetectionRecord) {
  try {
    const res: any = await detectionApi.flagRecord(Number(row.id), true)
    if (res.code === 0) {
      ElMessage.success('已标记为异常复核')
    }
  } catch {
    ElMessage.error('标记失败')
  }
}

onMounted(loadData)
</script>

<style scoped>
.role-page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
}

.feedback-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
}

.section-title {
  color: var(--text-primary);
  font-weight: 700;
  margin-bottom: 14px;
}
</style>
