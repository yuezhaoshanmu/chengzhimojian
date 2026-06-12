<template>
  <div class="page-enter">
    <div class="page-header role-page-header">
      <div>
        <h2>摄像头详情</h2>
        <p>查看单个实时检测节点的状态、异常统计、防抖去重和巡检记录。</p>
      </div>
      <div class="header-actions">
        <el-button @click="$router.push('/technician/cameras')">返回列表</el-button>
        <el-button type="primary" @click="createTask">发起巡检</el-button>
      </div>
    </div>

    <div v-loading="loading" class="detail-layout">
      <section class="page-card">
        <div class="section-title">基础信息</div>
        <el-image
          v-if="imageOf(camera)"
          class="snapshot"
          :src="imageOf(camera)"
          fit="cover"
          :preview-src-list="[imageOf(camera)]"
        />
        <div v-else class="snapshot empty-image">暂无快照</div>
        <el-descriptions :column="1" border>
          <el-descriptions-item label="摄像头编号">{{ camera.id || '-' }}</el-descriptions-item>
          <el-descriptions-item label="摄像头名称">{{ camera.name || '-' }}</el-descriptions-item>
          <el-descriptions-item label="所属位置">{{ camera.location || '-' }}</el-descriptions-item>
          <el-descriptions-item label="果园 / 节点">{{ camera.orchard_name || '-' }}</el-descriptions-item>
          <el-descriptions-item label="在线状态">
            <el-tag :type="cameraStatusType(camera.online_status)" size="small">{{ statusLabel(camera.online_status) }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="实时检测">{{ realtimeLabel(camera.realtime_status) }}</el-descriptions-item>
          <el-descriptions-item label="最近心跳">{{ camera.last_heartbeat || '-' }}</el-descriptions-item>
          <el-descriptions-item label="最近识别">{{ camera.last_detection_time || '-' }}</el-descriptions-item>
        </el-descriptions>
      </section>

      <section class="page-card">
        <div class="section-title">检测与异常统计</div>
        <div class="metric-grid">
          <div class="metric-card">
            <span>今日识别次数</span>
            <strong>{{ camera.today_detection_count || 0 }}</strong>
          </div>
          <div class="metric-card">
            <span>重复帧去重次数</span>
            <strong>{{ camera.dedup_count || 0 }}</strong>
          </div>
          <div class="metric-card">
            <span>无目标次数</span>
            <strong>{{ camera.no_target_count || 0 }}</strong>
          </div>
          <div class="metric-card">
            <span>异常次数</span>
            <strong>{{ camera.abnormal_count || 0 }}</strong>
          </div>
        </div>

        <el-alert
          class="suggestion"
          type="warning"
          show-icon
          :closable="false"
          :title="camera.suggestion?.inspection_type || '例行巡检'"
          :description="camera.suggestion?.description || '摄像头运行基本正常，建议按计划例行巡检。'"
        />

        <div class="section-title">巡检记录</div>
        <el-table :data="camera.inspection_records || []" height="280">
          <el-table-column prop="id" label="任务编号" min-width="170" />
          <el-table-column prop="inspection_type" label="巡检类型" min-width="140" />
          <el-table-column label="状态" width="100">
            <template #default="{ row }">
              <el-tag :type="inspectionStatusType(row.status)" size="small">{{ INSPECTION_STATUS[row.status as keyof typeof INSPECTION_STATUS] || row.status }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="assignee" label="巡检人员" width="110" />
          <el-table-column prop="created_at" label="创建时间" min-width="150" />
        </el-table>
        <el-empty v-if="!loading && (!camera.inspection_records || camera.inspection_records.length === 0)" description="暂无巡检记录" />
      </section>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { cameraInspectionApi } from '@/api'
import { CAMERA_STATUS, INSPECTION_STATUS, cameraStatusType, inspectionStatusType } from '@/utils/business'
import { formatUrl } from '@/utils/records'
import { unwrapApiData } from '@/utils/apiData'

const route = useRoute()
const loading = ref(false)
const camera = reactive<any>({})

function statusLabel(status: string) {
  return CAMERA_STATUS[status as keyof typeof CAMERA_STATUS] || status || '-'
}

function realtimeLabel(status: string) {
  if (status === 'running') return '运行中'
  if (status === 'stopped') return '已停止'
  if (status === 'abnormal') return '异常'
  return status || '-'
}

function imageOf(row: any) {
  return formatUrl(row?.snapshot_url)
}

async function loadCamera() {
  loading.value = true
  try {
    const res: any = await cameraInspectionApi.getCamera(String(route.params.id))
    Object.assign(camera, unwrapApiData(res) || {})
  } finally {
    loading.value = false
  }
}

async function createTask() {
  const suggestion = camera.suggestion || {}
  await cameraInspectionApi.createInspectionTask({
    camera_id: camera.id,
    inspection_type: suggestion.inspection_type,
    priority: suggestion.priority,
    description: suggestion.description,
    assignee: '技术运维员'
  })
  ElMessage.success('巡检任务已创建')
  loadCamera()
}

onMounted(loadCamera)
</script>

<style scoped>
.role-page-header,
.header-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.detail-layout {
  display: grid;
  grid-template-columns: 400px minmax(0, 1fr);
  gap: 16px;
}

.section-title {
  color: var(--text-primary);
  font-weight: 700;
  margin-bottom: 14px;
}

.snapshot {
  width: 100%;
  height: 250px;
  border-radius: 8px;
  border: 1px solid var(--border-light);
  margin-bottom: 16px;
}

.empty-image {
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(10, 22, 40, 0.45);
  color: var(--text-secondary);
}

.metric-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
  margin-bottom: 16px;
}

.metric-card {
  padding: 16px;
  border: 1px solid var(--border-light);
  border-radius: 8px;
  background: rgba(10, 22, 40, 0.38);
}

.metric-card span {
  color: var(--text-secondary);
  font-size: 13px;
}

.metric-card strong {
  display: block;
  color: var(--text-primary);
  font-size: 24px;
  margin-top: 8px;
}

.suggestion {
  margin-bottom: 18px;
}
</style>
