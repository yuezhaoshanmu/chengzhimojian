<template>
  <div class="page-enter">
    <div class="page-header role-page-header">
      <div>
        <h2>检测历史</h2>
        <p>仅展示已保存、含目标、含诊断和有效标注图的 AI 检测记录。</p>
      </div>
      <div class="header-actions">
        <el-button @click="$router.push('/farmer/detect')">
          <el-icon><Camera /></el-icon>
          新增检测
        </el-button>
        <el-button type="primary" @click="exportReport">
          <el-icon><Download /></el-icon>
          导出最近20条
        </el-button>
      </div>
    </div>

    <div class="filter-bar">
      <el-select v-model="filters.quality" placeholder="品质等级" clearable style="width: 150px">
        <el-option label="优等" value="优" />
        <el-option label="中等" value="中" />
        <el-option label="次果" value="次" />
      </el-select>
      <el-select v-model="filters.risk" placeholder="风险等级" clearable style="width: 150px">
        <el-option label="低风险" value="低" />
        <el-option label="中风险" value="中" />
        <el-option label="高风险" value="高" />
      </el-select>
      <el-input v-model="filters.keyword" placeholder="搜索诊断类型 / 成熟度" clearable style="width: 240px" />
      <el-button @click="loadRecords" :loading="loading">
        <el-icon><Refresh /></el-icon>
        刷新
      </el-button>
    </div>

    <div class="page-card">
      <el-table :data="filteredRecords" v-loading="loading" height="560">
        <el-table-column type="index" label="序号" width="70" />
        <el-table-column label="AI 标注图" width="120">
          <template #default="{ row }">
            <el-image class="record-image" :src="row.imageUrl" fit="cover" :preview-src-list="[row.imageUrl]" />
          </template>
        </el-table-column>
        <el-table-column prop="createdAt" label="检测时间" min-width="150" />
        <el-table-column prop="objectLabel" label="识别对象" width="100" />
        <el-table-column prop="diagnosisType" label="病虫害诊断类型" min-width="150" />
        <el-table-column label="品质" width="100">
          <template #default="{ row }">
            <el-tag :type="qualityTagType(row.qualityGrade)" size="small">{{ row.qualityGrade }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="maturity" label="成熟度" width="110" />
        <el-table-column prop="sizeGrade" label="大小等级" width="110" />
        <el-table-column label="风险" width="100">
          <template #default="{ row }">
            <el-tag :type="riskTagType(row.riskLevel)" size="small">{{ row.riskLevel }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="综合置信度" width="120">
          <template #default="{ row }">{{ percent(row.confidence) }}</template>
        </el-table-column>
        <el-table-column prop="detectionCount" label="检测数量" width="100" />
        <el-table-column label="建议" min-width="220">
          <template #default="{ row }">
            <span class="advice-text">{{ row.advice }}</span>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!loading && filteredRecords.length === 0" description="暂无有效检测记录" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { detectionApi } from '@/api'
import {
  downloadBlob,
  extractRecords,
  isValidHistoryRecord,
  normalizeDetectionRecord,
  percent,
  qualityTagType,
  riskTagType,
  type NormalizedDetectionRecord
} from '@/utils/records'

const loading = ref(false)
const records = ref<NormalizedDetectionRecord[]>([])
const filters = reactive({ quality: '', risk: '', keyword: '' })

const filteredRecords = computed(() => {
  const keyword = filters.keyword.trim()
  return records.value.filter(item => {
    if (filters.quality && !item.qualityGrade.includes(filters.quality)) return false
    if (filters.risk && !item.riskLevel.includes(filters.risk)) return false
    if (keyword && !`${item.diagnosisType}${item.maturity}${item.sizeGrade}`.includes(keyword)) return false
    return true
  })
})

async function loadRecords() {
  loading.value = true
  try {
    const res: any = await detectionApi.getDetectionRecords({ type: 'all', page: 1, pageSize: 80 })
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
  justify-content: space-between;
  align-items: center;
  gap: 16px;
}

.header-actions {
  display: flex;
  gap: 10px;
}

.record-image {
  width: 82px;
  height: 58px;
  border-radius: 6px;
  border: 1px solid var(--border-light);
}

.advice-text {
  color: var(--text-regular);
  line-height: 1.5;
}
</style>
