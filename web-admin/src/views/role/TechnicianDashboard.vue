<template>
  <div class="page-enter">
    <div class="page-header role-page-header">
      <div>
        <h2>技术运维工作台</h2>
        <p>集中查看模型运行、接口健康、摄像头/实时检测、异常记录、数据集和导出状态。</p>
      </div>
      <el-button @click="loadAll" :loading="loading">
        <el-icon><Refresh /></el-icon>
        刷新状态
      </el-button>
    </div>

    <div class="stats-grid">
      <div class="stat-card">
        <div class="stat-icon green"><Cpu /></div>
        <div class="stat-info"><div class="stat-value">{{ loadedModelCount }}</div><div class="stat-label">已加载模型</div></div>
      </div>
      <div class="stat-card">
        <div class="stat-icon blue"><Connection /></div>
        <div class="stat-info"><div class="stat-value">{{ apiHealth }}</div><div class="stat-label">检测接口状态</div></div>
      </div>
      <div class="stat-card">
        <div class="stat-icon red"><Warning /></div>
        <div class="stat-info"><div class="stat-value">{{ invalidCount }}</div><div class="stat-label">最近异常记录</div></div>
      </div>
      <div class="stat-card">
        <div class="stat-icon orange"><Timer /></div>
        <div class="stat-info"><div class="stat-value">{{ dedup?.capture_interval || 3000 }}ms</div><div class="stat-label">实时捕获间隔</div></div>
      </div>
    </div>

    <div class="ops-grid">
      <section class="page-card">
        <div class="section-title">模型版本</div>
        <el-table :data="modelDetails.slice(0, 6)" height="320" v-loading="loading">
          <el-table-column prop="task" label="任务" width="150" />
          <el-table-column label="状态" width="90">
            <template #default="{ row }">
              <el-tag :type="row.loaded ? 'success' : 'danger'" size="small">{{ row.loaded ? '已加载' : '未加载' }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="path" label="模型路径" min-width="260" show-overflow-tooltip />
        </el-table>
      </section>

      <section class="page-card">
        <div class="section-title">实时检测去重配置</div>
        <div class="config-list">
          <div><span>最小保存间隔</span><strong>{{ dedup?.min_save_interval || 8000 }}ms</strong></div>
          <div><span>最近对比记录数</span><strong>{{ dedup?.recent_compare_count || 5 }}</strong></div>
          <div><span>图像相似度阈值</span><strong>{{ dedup?.image_similarity || 0.9 }}</strong></div>
          <div><span>SSIM 阈值</span><strong>{{ dedup?.ssim || 0.88 }}</strong></div>
          <div><span>主框 IoU</span><strong>{{ dedup?.main_iou || 0.8 }}</strong></div>
          <div><span>平均 IoU</span><strong>{{ dedup?.avg_iou || 0.75 }}</strong></div>
        </div>
      </section>
    </div>

    <section class="page-card">
      <div class="section-title with-action">
        <span>最近无目标 / 失败 / 异常检测记录</span>
        <el-button link type="primary" @click="$router.push('/technician/feedback')">处理反馈</el-button>
      </div>
      <el-table :data="invalidRecords" height="300">
        <el-table-column prop="created_at" label="时间" min-width="150" />
        <el-table-column prop="status" label="状态" width="110" />
        <el-table-column prop="disease_type" label="诊断" min-width="160" />
        <el-table-column prop="source" label="来源" width="100" />
        <el-table-column label="图片" width="120">
          <template #default="{ row }">
            <el-image v-if="row.annotated_image_url || row.image_url" class="thumb" :src="row.annotated_image_url || row.image_url" fit="cover" />
            <span v-else>-</span>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!loading && invalidRecords.length === 0" description="最近没有落库异常记录；无目标实时帧已被过滤不保存" />
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { alertApi, maintenanceApi, opsApi } from '@/api'
import { unwrapApiData } from '@/utils/apiData'

const loading = ref(false)
const ops = ref<any>({})
const maintenance = ref<any>({})
const realtime = ref<any>({})

const modelDetails = computed(() => ops.value?.model?.details || [])
const dedup = computed(() => ops.value?.dedup)
const invalidRecords = computed(() => ops.value?.invalid_records || [])
const loadedModelCount = computed(() => modelDetails.value.filter((item: any) => item.loaded).length)
const invalidCount = computed(() => invalidRecords.value.length)
const apiHealth = computed(() => realtime.value ? '正常' : '待确认')

async function loadAll() {
  loading.value = true
  try {
    const [opsRes, maintRes, realtimeRes] = await Promise.allSettled([
      opsApi.getStatus(),
      maintenanceApi.getStats(),
      alertApi.getRealtime()
    ])
    ops.value = opsRes.status === 'fulfilled' ? unwrapApiData(opsRes.value) || {} : {}
    maintenance.value = maintRes.status === 'fulfilled' ? unwrapApiData(maintRes.value) || {} : {}
    realtime.value = realtimeRes.status === 'fulfilled' ? unwrapApiData(realtimeRes.value) || {} : {}
  } finally {
    loading.value = false
  }
}

onMounted(loadAll)
</script>

<style scoped>
.role-page-header,
.section-title.with-action {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}
.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
  margin-bottom: 16px;
}
.stat-icon.green { background: linear-gradient(135deg, #1B8A4D, #67C23A); }
.stat-icon.blue { background: linear-gradient(135deg, #1E5AAA, #409EFF); }
.stat-icon.red { background: linear-gradient(135deg, #C0392B, #F56C6C); }
.stat-icon.orange { background: linear-gradient(135deg, #E67E22, #F0B35D); }
.ops-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.3fr) minmax(360px, 0.8fr);
  gap: 16px;
  margin-bottom: 16px;
}
.section-title {
  margin-bottom: 14px;
  color: var(--text-primary);
  font-weight: 700;
}
.config-list {
  display: grid;
  gap: 12px;
}
.config-list div {
  display: flex;
  justify-content: space-between;
  padding: 12px 14px;
  border: 1px solid var(--border-light);
  border-radius: 8px;
  background: rgba(10, 22, 40, 0.45);
}
.config-list span {
  color: var(--text-regular);
}
.config-list strong {
  color: var(--text-primary);
}
.thumb {
  width: 72px;
  height: 48px;
  border-radius: 6px;
}
</style>
