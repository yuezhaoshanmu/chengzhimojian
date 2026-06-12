<template>
  <div class="page-enter">
    <div class="page-header role-page-header">
      <div>
        <h2>检测接口状态 / 实时检测状态</h2>
        <p>检查检测历史、Excel 导出、运维状态与实时防抖去重配置。</p>
      </div>
      <el-button @click="runChecks" :loading="checking">
        <el-icon><Refresh /></el-icon>
        重新检测
      </el-button>
    </div>

    <div class="status-grid">
      <section v-for="item in checks" :key="item.name" class="page-card status-card">
        <div class="status-title">
          <strong>{{ item.name }}</strong>
          <el-tag :type="item.ok ? 'success' : 'danger'">{{ item.ok ? '正常' : '异常' }}</el-tag>
        </div>
        <p>{{ item.desc }}</p>
        <code>{{ item.endpoint }}</code>
      </section>
    </div>

    <section class="page-card">
      <div class="section-title">实时防抖去重配置</div>
      <el-descriptions :column="3" border>
        <el-descriptions-item label="捕获间隔">{{ dedup.capture_interval || 3000 }} ms</el-descriptions-item>
        <el-descriptions-item label="最小保存间隔">{{ dedup.min_save_interval || 8000 }} ms</el-descriptions-item>
        <el-descriptions-item label="最近对比条数">{{ dedup.recent_compare_count || 5 }}</el-descriptions-item>
        <el-descriptions-item label="imageSimilarity">{{ dedup.image_similarity || 0.9 }}</el-descriptions-item>
        <el-descriptions-item label="hashDistance">{{ dedup.hash_distance || 8 }}</el-descriptions-item>
        <el-descriptions-item label="SSIM">{{ dedup.ssim || 0.88 }}</el-descriptions-item>
        <el-descriptions-item label="主框 IoU">{{ dedup.main_iou || 0.8 }}</el-descriptions-item>
        <el-descriptions-item label="平均 IoU">{{ dedup.avg_iou || 0.75 }}</el-descriptions-item>
        <el-descriptions-item label="置信度差异">{{ dedup.confidence_diff || 0.15 }}</el-descriptions-item>
      </el-descriptions>
    </section>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { detectionApi, opsApi } from '@/api'
import { unwrapApiData } from '@/utils/apiData'

const checking = ref(false)
const dedup = ref<any>({})
const checks = ref([
  { name: '检测历史接口', endpoint: '/api/detection/records', ok: false, desc: '用于农户历史、商户批次和运维异常排查。' },
  { name: 'Excel 导出接口', endpoint: '/api/detection/export-recent', ok: false, desc: '导出最近 20 条有效检测记录，包含嵌入标注图。' },
  { name: '运维状态接口', endpoint: '/api/ops/status', ok: false, desc: '读取模型、数据集、去重和日志摘要。' }
])

async function runChecks() {
  checking.value = true
  const next = checks.value.map(item => ({ ...item, ok: false }))
  try {
    await detectionApi.getDetectionRecords({ type: 'all', page: 1, pageSize: 1 })
    next[0].ok = true
  } catch {
    next[0].ok = false
  }
  try {
    const blob = await detectionApi.exportRecentReport() as unknown as Blob
    next[1].ok = blob instanceof Blob
  } catch {
    next[1].ok = false
  }
  try {
    const res: any = await opsApi.getStatus()
    dedup.value = unwrapApiData(res)?.dedup || {}
    next[2].ok = true
  } catch {
    next[2].ok = false
  }
  checks.value = next
  checking.value = false
}

onMounted(runChecks)
</script>

<style scoped>
.role-page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
}

.status-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
  margin-bottom: 16px;
}

.status-card {
  min-height: 180px;
}

.status-title {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 14px;
}

.status-title strong,
.section-title {
  color: var(--text-primary);
  font-weight: 700;
}

.status-card p {
  color: var(--text-regular);
  line-height: 1.7;
  margin-bottom: 16px;
}

.status-card code {
  color: #f0b36b;
}

.section-title {
  margin-bottom: 16px;
}
</style>
