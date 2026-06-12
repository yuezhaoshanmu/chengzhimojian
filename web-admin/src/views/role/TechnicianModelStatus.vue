<template>
  <div class="page-enter">
    <div class="page-header role-page-header">
      <div>
        <h2>模型运行状态</h2>
        <p>查看后端 ModelManager 当前加载状态、模型文件路径、文件大小和最近修改时间。</p>
      </div>
      <el-button @click="loadStatus" :loading="loading">
        <el-icon><Refresh /></el-icon>
        刷新模型
      </el-button>
    </div>

    <div class="page-card summary-card">
      <el-descriptions :column="4" border>
        <el-descriptions-item label="推理设备">{{ status.device || '-' }}</el-descriptions-item>
        <el-descriptions-item label="orange_date 专用">{{ status.orange_date_only ? '是' : '否' }}</el-descriptions-item>
        <el-descriptions-item label="已加载模型">{{ loadedCount }}</el-descriptions-item>
        <el-descriptions-item label="模型总数">{{ details.length }}</el-descriptions-item>
      </el-descriptions>
    </div>

    <div class="page-card">
      <el-table :data="details" v-loading="loading" height="560">
        <el-table-column prop="task" label="任务标识" width="170" />
        <el-table-column label="加载状态" width="110">
          <template #default="{ row }">
            <el-tag :type="row.loaded ? 'success' : 'danger'">{{ row.loaded ? '已加载' : '未加载' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="文件状态" width="110">
          <template #default="{ row }">
            <el-tag :type="row.exists ? 'success' : 'warning'">{{ row.exists ? '存在' : '缺失' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="size_mb" label="大小(MB)" width="110" />
        <el-table-column prop="modified_at" label="修改时间" width="170" />
        <el-table-column prop="message" label="加载消息" min-width="180" />
        <el-table-column prop="path" label="模型路径" min-width="320" show-overflow-tooltip />
      </el-table>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { opsApi } from '@/api'
import { unwrapApiData } from '@/utils/apiData'

const loading = ref(false)
const status = ref<any>({})
const details = computed(() => status.value.details || [])
const loadedCount = computed(() => details.value.filter((item: any) => item.loaded).length)

async function loadStatus() {
  loading.value = true
  try {
    const res: any = await opsApi.getModelStatus()
    status.value = unwrapApiData(res) || {}
  } catch {
    status.value = {}
  } finally {
    loading.value = false
  }
}

onMounted(loadStatus)
</script>

<style scoped>
.role-page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
}

.summary-card {
  margin-bottom: 16px;
}
</style>
