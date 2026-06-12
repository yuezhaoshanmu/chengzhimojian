<template>
  <div class="page-enter">
    <div class="page-header role-page-header">
      <div>
        <h2>系统日志</h2>
        <p>查看后端输出日志摘要，辅助定位模型加载、检测接口和导出异常。</p>
      </div>
      <el-button @click="loadLogs" :loading="loading">
        <el-icon><Refresh /></el-icon>
        刷新日志
      </el-button>
    </div>

    <section class="page-card">
      <el-descriptions :column="2" border>
        <el-descriptions-item label="当前日志">{{ logs.active_file || '暂无' }}</el-descriptions-item>
        <el-descriptions-item label="发现日志文件">{{ logs.files?.length || 0 }}</el-descriptions-item>
      </el-descriptions>
    </section>

    <section class="page-card log-card">
      <div class="section-title">最近日志尾部</div>
      <pre v-if="logs.lines?.length" class="log-box">{{ logs.lines.join('\n') }}</pre>
      <el-empty v-else description="暂无可读取日志" />
    </section>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { opsApi } from '@/api'
import { unwrapApiData } from '@/utils/apiData'

const loading = ref(false)
const logs = ref<any>({})

async function loadLogs() {
  loading.value = true
  try {
    const res: any = await opsApi.getLogs()
    logs.value = unwrapApiData(res) || {}
  } catch {
    logs.value = {}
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

.log-card {
  margin-top: 16px;
}

.section-title {
  color: var(--text-primary);
  font-weight: 700;
  margin-bottom: 14px;
}

.log-box {
  min-height: 420px;
  max-height: 620px;
  overflow: auto;
  padding: 16px;
  border-radius: 8px;
  background: #071120;
  border: 1px solid var(--border-light);
  color: #b8cadc;
  line-height: 1.65;
  white-space: pre-wrap;
}
</style>
