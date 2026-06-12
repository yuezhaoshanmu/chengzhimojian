<template>
  <div class="page-enter">
    <div class="page-header role-page-header">
      <div>
        <h2>摄像头状态</h2>
        <p>监控实时检测节点、重复帧去重、无目标和异常识别统计，并联动巡检任务。</p>
      </div>
      <el-button :loading="loading" @click="loadCameras">
        <el-icon><Refresh /></el-icon>
        刷新状态
      </el-button>
    </div>

    <div class="camera-stats">
      <div class="stat-card">
        <div class="stat-icon blue"><VideoCamera /></div>
        <div class="stat-info"><div class="stat-value">{{ cameras.length }}</div><div class="stat-label">摄像头总数</div></div>
      </div>
      <div class="stat-card">
        <div class="stat-icon green"><CircleCheck /></div>
        <div class="stat-info"><div class="stat-value">{{ onlineCount }}</div><div class="stat-label">在线节点</div></div>
      </div>
      <div class="stat-card">
        <div class="stat-icon red"><Warning /></div>
        <div class="stat-info"><div class="stat-value">{{ abnormalCount }}</div><div class="stat-label">异常 / 离线</div></div>
      </div>
      <div class="stat-card">
        <div class="stat-icon orange"><Filter /></div>
        <div class="stat-info"><div class="stat-value">{{ dedupTotal }}</div><div class="stat-label">今日去重次数</div></div>
      </div>
    </div>

    <div class="page-card">
      <el-table :data="cameras" v-loading="loading" height="590">
        <el-table-column label="当前快照" width="120">
          <template #default="{ row }">
            <el-image
              v-if="imageOf(row)"
              class="camera-image"
              :src="imageOf(row)"
              fit="cover"
              :preview-src-list="[imageOf(row)]"
            />
            <div v-else class="empty-image">无快照</div>
          </template>
        </el-table-column>
        <el-table-column prop="id" label="编号" width="100" />
        <el-table-column prop="name" label="摄像头名称" min-width="170" />
        <el-table-column prop="location" label="所属位置 / 节点" min-width="210" />
        <el-table-column label="在线状态" width="100">
          <template #default="{ row }">
            <el-tag :type="cameraStatusType(row.online_status)" size="small">{{ CAMERA_STATUS[row.online_status as keyof typeof CAMERA_STATUS] || row.online_status }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="实时检测" width="110">
          <template #default="{ row }">
            <el-tag :type="row.realtime_status === 'running' ? 'success' : row.realtime_status === 'stopped' ? 'info' : 'danger'" size="small">
              {{ realtimeLabel(row.realtime_status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="last_heartbeat" label="最近心跳" min-width="150" />
        <el-table-column prop="last_detection_time" label="最近识别" min-width="150" />
        <el-table-column label="今日统计" min-width="190">
          <template #default="{ row }">
            识别 {{ row.today_detection_count || 0 }} / 去重 {{ row.dedup_count || 0 }} / 无目标 {{ row.no_target_count || 0 }} / 异常 {{ row.abnormal_count || 0 }}
          </template>
        </el-table-column>
        <el-table-column label="巡检建议" min-width="190">
          <template #default="{ row }">
            <el-tag :type="priorityType(row.suggestion?.priority)" size="small">{{ row.suggestion?.inspection_type || '例行巡检' }}</el-tag>
            <p class="muted">{{ row.suggestion?.description || '-' }}</p>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="230" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="$router.push(`/technician/cameras/${row.id}`)">详情</el-button>
            <el-button link type="warning" @click="createTask(row)">发起巡检</el-button>
            <el-button v-if="row.online_status !== 'online' || row.abnormal_count > 0 || row.no_target_count > 10" link type="success" @click="markRepaired(row)">标记维修</el-button>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!loading && cameras.length === 0" description="暂无摄像头数据" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { cameraInspectionApi } from '@/api'
import { CAMERA_STATUS, cameraStatusType, priorityType } from '@/utils/business'
import { extractRecords, formatUrl } from '@/utils/records'

const loading = ref(false)
const cameras = ref<any[]>([])

const onlineCount = computed(() => cameras.value.filter(item => item.online_status === 'online').length)
const abnormalCount = computed(() => cameras.value.filter(item => item.online_status !== 'online' || item.realtime_status === 'abnormal').length)
const dedupTotal = computed(() => cameras.value.reduce((sum, item) => sum + Number(item.dedup_count || 0), 0))

function realtimeLabel(status: string) {
  if (status === 'running') return '运行中'
  if (status === 'stopped') return '已停止'
  return '异常'
}

function imageOf(row: any) {
  return formatUrl(row.snapshot_url)
}

async function loadCameras() {
  loading.value = true
  try {
    const res: any = await cameraInspectionApi.getCameras()
    cameras.value = extractRecords(res)
  } catch {
    cameras.value = []
  } finally {
    loading.value = false
  }
}

async function createTask(row: any) {
  const suggestion = row.suggestion || {}
  await cameraInspectionApi.createInspectionTask({
    camera_id: row.id,
    inspection_type: suggestion.inspection_type,
    priority: suggestion.priority,
    description: suggestion.description,
    assignee: '技术运维员'
  })
  ElMessage.success('巡检任务已创建')
}

async function markRepaired(row: any) {
  await ElMessageBox.confirm('确认已完成维修处理？摄像头异常、无目标统计将被重置。', '标记维修', { type: 'warning' })
  await cameraInspectionApi.markCameraRepaired(row.id)
  ElMessage.success('摄像头已标记为处理完成')
  loadCameras()
}

onMounted(loadCameras)
</script>

<style scoped>
.role-page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
}

.camera-stats {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
  margin-bottom: 16px;
}

.stat-icon.blue { background: linear-gradient(135deg, #1E5AAA, #409EFF); }
.stat-icon.green { background: linear-gradient(135deg, #1B8A4D, #67C23A); }
.stat-icon.red { background: linear-gradient(135deg, #C0392B, #F56C6C); }
.stat-icon.orange { background: linear-gradient(135deg, #E67E22, #F0B35D); }

.camera-image,
.empty-image {
  width: 86px;
  height: 62px;
  border-radius: 6px;
  border: 1px solid var(--border-light);
}

.empty-image {
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-secondary);
  background: rgba(10, 22, 40, 0.45);
}

.muted {
  margin-top: 6px;
  color: var(--text-secondary);
  font-size: 13px;
  line-height: 1.5;
}
</style>
