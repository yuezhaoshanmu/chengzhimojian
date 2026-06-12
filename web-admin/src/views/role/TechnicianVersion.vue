<template>
  <div class="page-enter">
    <div class="page-header role-page-header">
      <div>
        <h2>模型版本管理</h2>
        <p>只读查看当前部署模型文件、最近训练输出目录和训练产物完整性。</p>
      </div>
      <el-button @click="loadStatus" :loading="loading">
        <el-icon><Refresh /></el-icon>
        刷新版本
      </el-button>
    </div>

    <div class="version-grid">
      <section class="page-card">
        <div class="section-title">最近训练输出</div>
        <el-descriptions :column="1" border>
          <el-descriptions-item label="训练根目录">{{ training.root || '-' }}</el-descriptions-item>
          <el-descriptions-item label="最新目录">{{ training.latest?.path || '暂无' }}</el-descriptions-item>
          <el-descriptions-item label="修改时间">{{ training.latest?.modified_at || '-' }}</el-descriptions-item>
          <el-descriptions-item label="args.yaml">{{ training.latest?.has_args_yaml ? '存在' : '缺失' }}</el-descriptions-item>
          <el-descriptions-item label="results.csv">{{ training.latest?.has_results_csv ? '存在' : '缺失' }}</el-descriptions-item>
          <el-descriptions-item label="best.pt">{{ training.latest?.best?.exists ? `${training.latest.best.size_mb} MB` : '缺失' }}</el-descriptions-item>
          <el-descriptions-item label="last.pt">{{ training.latest?.last?.exists ? `${training.latest.last.size_mb} MB` : '缺失' }}</el-descriptions-item>
        </el-descriptions>
      </section>

      <section class="page-card">
        <div class="section-title">部署模型清单</div>
        <el-table :data="modelDetails" v-loading="loading" height="460">
          <el-table-column prop="task" label="任务" width="160" />
          <el-table-column label="状态" width="100">
            <template #default="{ row }">
              <el-tag :type="row.loaded ? 'success' : 'danger'">{{ row.loaded ? '已加载' : '未加载' }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="size_mb" label="大小(MB)" width="110" />
          <el-table-column prop="modified_at" label="修改时间" width="170" />
          <el-table-column prop="path" label="路径" min-width="260" show-overflow-tooltip />
        </el-table>
      </section>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { opsApi } from '@/api'
import { unwrapApiData } from '@/utils/apiData'

const loading = ref(false)
const status = ref<any>({})
const training = computed(() => status.value.training || {})
const modelDetails = computed(() => status.value.model?.details || [])

async function loadStatus() {
  loading.value = true
  try {
    const res: any = await opsApi.getStatus()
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
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.version-grid {
  display: grid;
  grid-template-columns: 420px minmax(0, 1fr);
  gap: 16px;
}

.section-title {
  color: var(--text-primary);
  font-weight: 700;
  margin-bottom: 14px;
}
</style>
