<template>
  <div class="page-enter">
    <div class="page-header role-page-header">
      <div>
        <h2>批次采购 / 收购管理</h2>
        <p>商户可查看平台有效检测批次，按品质、成熟度、大小等级筛选，不能修改原始 AI 结果。</p>
      </div>
      <el-button type="primary" @click="exportReport">
        <el-icon><Download /></el-icon>
        导出质检报告
      </el-button>
    </div>

    <div class="filter-bar">
      <el-select v-model="filters.quality" placeholder="品质等级" clearable style="width: 150px">
        <el-option label="优等" value="优" />
        <el-option label="中等" value="中" />
        <el-option label="次果" value="次" />
      </el-select>
      <el-select v-model="filters.maturity" placeholder="成熟度" clearable style="width: 150px">
        <el-option label="成熟" value="成熟" />
        <el-option label="未成熟" value="未" />
        <el-option label="转色" value="转" />
      </el-select>
      <el-select v-model="filters.size" placeholder="大小等级" clearable style="width: 150px">
        <el-option label="大果" value="大" />
        <el-option label="中果" value="中" />
        <el-option label="小果" value="小" />
      </el-select>
      <el-input v-model="filters.keyword" placeholder="搜索诊断 / 风险" clearable style="width: 220px" />
      <el-button @click="loadRecords" :loading="loading">
        <el-icon><Refresh /></el-icon>
        刷新
      </el-button>
    </div>

    <div class="page-card">
      <el-table :data="filteredRecords" v-loading="loading" height="560">
        <el-table-column type="index" label="序号" width="70" />
        <el-table-column label="批次号" min-width="130">
          <template #default="{ row }">CZMJ-{{ row.id }}</template>
        </el-table-column>
        <el-table-column label="标注图" width="112">
          <template #default="{ row }">
            <el-image class="thumb" :src="row.imageUrl" fit="cover" :preview-src-list="[row.imageUrl]" />
          </template>
        </el-table-column>
        <el-table-column prop="createdAt" label="检测时间" min-width="150" />
        <el-table-column prop="qualityGrade" label="品质等级" width="110">
          <template #default="{ row }"><el-tag :type="qualityTagType(row.qualityGrade)" size="small">{{ row.qualityGrade }}</el-tag></template>
        </el-table-column>
        <el-table-column prop="maturity" label="成熟度" width="110" />
        <el-table-column prop="sizeGrade" label="大小等级" width="110" />
        <el-table-column prop="diagnosisType" label="诊断类型" min-width="150" />
        <el-table-column label="风险" width="100">
          <template #default="{ row }"><el-tag :type="riskTagType(row.riskLevel)" size="small">{{ row.riskLevel }}</el-tag></template>
        </el-table-column>
        <el-table-column label="综合置信度" width="120">
          <template #default="{ row }">{{ percent(row.confidence) }}</template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!loading && filteredRecords.length === 0" description="暂无符合条件的有效批次" />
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
const filters = reactive({ quality: '', maturity: '', size: '', keyword: '' })

const filteredRecords = computed(() => {
  const keyword = filters.keyword.trim()
  return records.value.filter(item => {
    if (filters.quality && !item.qualityGrade.includes(filters.quality)) return false
    if (filters.maturity && !item.maturity.includes(filters.maturity)) return false
    if (filters.size && !item.sizeGrade.includes(filters.size)) return false
    if (keyword && !`${item.diagnosisType}${item.riskLevel}`.includes(keyword)) return false
    return true
  })
})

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

async function exportReport() {
  try {
    const blob = await detectionApi.exportRecentReport() as unknown as Blob
    downloadBlob(blob, '橙智眸鉴_商户批次质检报告')
    ElMessage.success('已导出最近 20 条有效质检报告')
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

.thumb {
  width: 72px;
  height: 52px;
  border-radius: 6px;
  border: 1px solid var(--border-light);
}
</style>
