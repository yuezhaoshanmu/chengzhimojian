<template>
  <div class="page-enter">
    <div class="page-header">
      <h2>溯源信息查看</h2>
      <p>商户端只读查看检测批次、质量标签与流转节点，避免改动原始检测结果。</p>
    </div>

    <el-alert
      class="todo-alert"
      type="info"
      :closable="false"
      show-icon
      title="TODO: 等待后端批次溯源码、入库出库和订单流转接口接入；当前溯源卡片由有效检测记录派生。"
    />

    <div class="trace-grid" v-loading="loading">
      <section v-for="item in traces" :key="item.id" class="page-card trace-card">
        <div class="trace-title">
          <div>
            <h3>{{ item.batchNo }}</h3>
            <p>{{ item.createdAt }}</p>
          </div>
          <el-tag type="success">可采购</el-tag>
        </div>
        <el-image class="trace-image" :src="item.imageUrl" fit="cover" :preview-src-list="[item.imageUrl]" />
        <el-steps :active="3" simple class="trace-steps">
          <el-step title="AI质检" />
          <el-step title="批次入库" />
          <el-step title="商户查看" />
        </el-steps>
        <div class="trace-tags">
          <el-tag>{{ item.qualityGrade }}</el-tag>
          <el-tag type="warning">{{ item.maturity }}</el-tag>
          <el-tag type="info">{{ item.sizeGrade }}</el-tag>
        </div>
      </section>
      <el-empty v-if="!loading && traces.length === 0" description="暂无可溯源批次" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { detectionApi } from '@/api'
import { extractRecords, isValidHistoryRecord, normalizeDetectionRecord } from '@/utils/records'

const loading = ref(false)
const traces = ref<any[]>([])

async function loadTraces() {
  loading.value = true
  try {
    const res: any = await detectionApi.getDetectionRecords({ type: 'all', page: 1, pageSize: 24 })
    traces.value = extractRecords(res)
      .filter(isValidHistoryRecord)
      .map(normalizeDetectionRecord)
      .map(item => ({ ...item, batchNo: `TRACE-CZMJ-${item.id}` }))
  } catch {
    traces.value = []
  } finally {
    loading.value = false
  }
}

onMounted(loadTraces)
</script>

<style scoped>
.todo-alert {
  margin-bottom: 16px;
}

.trace-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
}

.trace-card {
  min-height: 360px;
}

.trace-title {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 14px;
}

.trace-title h3 {
  color: var(--text-primary);
  margin-bottom: 6px;
}

.trace-title p {
  color: var(--text-secondary);
}

.trace-image {
  width: 100%;
  height: 150px;
  border-radius: 8px;
  border: 1px solid var(--border-light);
  margin-bottom: 14px;
}

.trace-steps {
  margin-bottom: 14px;
}

.trace-tags {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}
</style>
