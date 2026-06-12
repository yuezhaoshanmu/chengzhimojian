<template>
  <div class="page-enter">
    <div class="page-header role-page-header">
      <div>
        <h2>质检报告查看</h2>
        <p>导出最近 20 条有效检测记录，Excel 中由后端真正嵌入 AI 检测标注图片。</p>
      </div>
      <el-button type="primary" @click="exportReport">
        <el-icon><Download /></el-icon>
        导出最近20条
      </el-button>
    </div>

    <div class="report-grid">
      <section class="page-card report-card">
        <div class="report-icon"><Document /></div>
        <h3>最近20次检测报告</h3>
        <p>字段包含检测时间、识别对象、诊断类型、品质等级、成熟度、大小等级、风险等级、综合置信度、检测数量、综合建议和 AI 标注图片。</p>
        <el-button type="primary" @click="exportReport">下载 Excel</el-button>
      </section>

      <section class="page-card">
        <div class="section-title">报告数据预览</div>
        <el-table :data="records" v-loading="loading" height="420">
          <el-table-column prop="createdAt" label="检测时间" min-width="150" />
          <el-table-column prop="objectLabel" label="对象" width="90" />
          <el-table-column prop="diagnosisType" label="诊断类型" min-width="150" />
          <el-table-column prop="qualityGrade" label="品质" width="100" />
          <el-table-column prop="maturity" label="成熟度" width="110" />
          <el-table-column prop="sizeGrade" label="大小" width="100" />
        </el-table>
      </section>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { detectionApi } from '@/api'
import { downloadBlob, extractRecords, isValidHistoryRecord, normalizeDetectionRecord, type NormalizedDetectionRecord } from '@/utils/records'

const loading = ref(false)
const records = ref<NormalizedDetectionRecord[]>([])

async function loadRecords() {
  loading.value = true
  try {
    const res: any = await detectionApi.getDetectionRecords({ type: 'all', page: 1, pageSize: 20 })
    records.value = extractRecords(res).filter(isValidHistoryRecord).map(normalizeDetectionRecord)
  } catch {
    records.value = []
  } finally {
    loading.value = false
  }
}

async function exportReport() {
  try {
    const blob = await detectionApi.exportRecentReport() as unknown as Blob
    downloadBlob(blob, '橙智眸鉴_商户质检报告')
    ElMessage.success('Excel 报告已导出')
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

.report-grid {
  display: grid;
  grid-template-columns: 360px minmax(0, 1fr);
  gap: 16px;
}

.report-card {
  min-height: 300px;
}

.report-icon {
  width: 56px;
  height: 56px;
  border-radius: 8px;
  background: linear-gradient(135deg, #1E5AAA, #E67E22);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 28px;
  color: #fff;
  margin-bottom: 22px;
}

.report-card h3,
.section-title {
  color: var(--text-primary);
  font-weight: 700;
  margin-bottom: 14px;
}

.report-card p {
  color: var(--text-regular);
  line-height: 1.8;
  margin-bottom: 22px;
}
</style>
