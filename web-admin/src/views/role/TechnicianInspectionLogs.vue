<template>
  <div class="page-enter">
    <div class="page-header role-page-header">
      <div>
        <h2>巡检日志</h2>
        <p>记录巡检任务从创建到完成的操作轨迹，便于排查摄像头与实时检测异常。</p>
      </div>
      <el-button :loading="loading" @click="loadLogs">
        <el-icon><Refresh /></el-icon>
        刷新日志
      </el-button>
    </div>

    <div class="filter-bar">
      <el-input v-model="keyword" placeholder="搜索任务编号 / 操作 / 人员" clearable style="width: 320px" />
    </div>

    <div class="page-card">
      <el-table :data="filteredLogs" v-loading="loading" height="620">
        <el-table-column prop="time" label="时间" min-width="160" />
        <el-table-column prop="task_id" label="任务编号" min-width="190" />
        <el-table-column prop="action" label="操作内容" min-width="220" />
        <el-table-column prop="operator" label="操作人员" width="140" />
      </el-table>
      <el-empty v-if="!loading && filteredLogs.length === 0" description="暂无巡检日志" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { cameraInspectionApi } from '@/api'
import { extractRecords } from '@/utils/records'

const loading = ref(false)
const keyword = ref('')
const logs = ref<any[]>([])

const filteredLogs = computed(() => {
  const value = keyword.value.trim()
  if (!value) return logs.value
  return logs.value.filter(item => `${item.task_id || ''}${item.action || ''}${item.operator || ''}`.includes(value))
})

async function loadLogs() {
  loading.value = true
  try {
    const res: any = await cameraInspectionApi.getInspectionLogs()
    logs.value = extractRecords(res)
  } catch {
    logs.value = []
  } finally {
    loading.value = false
  }
}

onMounted(loadLogs)
</script>

<style scoped>
.role-page-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}
</style>
