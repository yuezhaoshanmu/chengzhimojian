<template>
  <div class="page-enter">
    <div class="page-header role-page-header">
      <div>
        <h2>巡检任务</h2>
        <p>处理摄像头离线、无目标偏高、识别异常和例行巡检任务。</p>
      </div>
      <div class="header-actions">
        <el-button :loading="loading" @click="loadData">
          <el-icon><Refresh /></el-icon>
          刷新
        </el-button>
        <el-button type="primary" @click="openCreateDialog">
          <el-icon><Plus /></el-icon>
          新建巡检
        </el-button>
      </div>
    </div>

    <div class="filter-bar">
      <el-select v-model="filters.status" placeholder="任务状态" clearable style="width: 150px">
        <el-option v-for="(label, key) in INSPECTION_STATUS" :key="key" :label="label" :value="key" />
      </el-select>
      <el-select v-model="filters.priority" placeholder="优先级" clearable style="width: 140px">
        <el-option label="高" value="high" />
        <el-option label="中" value="medium" />
        <el-option label="普通" value="normal" />
      </el-select>
      <el-input v-model="filters.keyword" placeholder="搜索摄像头 / 巡检类型 / 人员" clearable style="width: 300px" />
    </div>

    <div class="page-card">
      <el-table :data="filteredTasks" v-loading="loading" height="590">
        <el-table-column prop="id" label="任务编号" min-width="180" />
        <el-table-column prop="camera_name" label="摄像头" min-width="160" />
        <el-table-column prop="inspection_type" label="巡检类型" min-width="140" />
        <el-table-column label="优先级" width="90">
          <template #default="{ row }">
            <el-tag :type="priorityType(row.priority)" size="small">{{ priorityLabel(row.priority) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="inspectionStatusType(row.status)" size="small">{{ statusLabel(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="assignee" label="巡检人员" width="120" />
        <el-table-column prop="plan_time" label="计划时间" min-width="150" />
        <el-table-column label="巡检要求" min-width="260">
          <template #default="{ row }"><span class="muted">{{ row.description || '-' }}</span></template>
        </el-table-column>
        <el-table-column label="操作" width="220" fixed="right">
          <template #default="{ row }">
            <el-button v-if="row.status === 'pending'" link type="primary" @click="startTask(row)">开始</el-button>
            <el-button v-if="row.status === 'pending' || row.status === 'processing'" link type="success" @click="completeTask(row)">完成</el-button>
            <el-button v-if="row.status === 'pending' || row.status === 'processing'" link type="warning" @click="cancelTask(row)">取消</el-button>
            <el-button link @click="openDetail(row)">详情</el-button>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!loading && filteredTasks.length === 0" description="暂无巡检任务" />
    </div>

    <el-dialog v-model="dialogVisible" title="新建巡检任务" width="640px">
      <el-form :model="taskForm" label-position="top">
        <el-form-item label="选择摄像头">
          <el-select v-model="taskForm.camera_id" filterable style="width: 100%" @change="fillSuggestion">
            <el-option v-for="camera in cameras" :key="camera.id" :label="`${camera.id} ${camera.name}`" :value="camera.id" />
          </el-select>
        </el-form-item>
        <div class="dialog-grid">
          <el-form-item label="巡检类型">
            <el-select v-model="taskForm.inspection_type" style="width: 100%">
              <el-option label="例行巡检" value="例行巡检" />
              <el-option label="离线排查" value="离线排查" />
              <el-option label="画面模糊排查" value="画面模糊排查" />
              <el-option label="识别异常排查" value="识别异常排查" />
              <el-option label="网络异常排查" value="网络异常排查" />
              <el-option label="模型误识别排查" value="模型误识别排查" />
            </el-select>
          </el-form-item>
          <el-form-item label="优先级">
            <el-select v-model="taskForm.priority" style="width: 100%">
              <el-option label="高" value="high" />
              <el-option label="中" value="medium" />
              <el-option label="普通" value="normal" />
            </el-select>
          </el-form-item>
          <el-form-item label="巡检人员">
            <el-input v-model="taskForm.assignee" />
          </el-form-item>
          <el-form-item label="计划时间">
            <el-date-picker
              v-model="taskForm.plan_time"
              type="datetime"
              value-format="YYYY-MM-DD HH:mm:ss"
              style="width: 100%"
            />
          </el-form-item>
        </div>
        <el-form-item label="巡检要求">
          <el-input v-model="taskForm.description" type="textarea" :rows="4" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submitTask">创建任务</el-button>
      </template>
    </el-dialog>

    <el-drawer v-model="detailVisible" title="巡检任务详情" size="520px">
      <div v-if="currentTask" class="detail-panel">
        <el-descriptions :column="1" border>
          <el-descriptions-item label="任务编号">{{ currentTask.id }}</el-descriptions-item>
          <el-descriptions-item label="摄像头">{{ currentTask.camera_name }}</el-descriptions-item>
          <el-descriptions-item label="巡检类型">{{ currentTask.inspection_type }}</el-descriptions-item>
          <el-descriptions-item label="状态">{{ statusLabel(currentTask.status) }}</el-descriptions-item>
          <el-descriptions-item label="优先级">{{ priorityLabel(currentTask.priority) }}</el-descriptions-item>
          <el-descriptions-item label="巡检人员">{{ currentTask.assignee }}</el-descriptions-item>
          <el-descriptions-item label="巡检要求">{{ currentTask.description }}</el-descriptions-item>
          <el-descriptions-item label="巡检结果">{{ currentTask.result || '-' }}</el-descriptions-item>
        </el-descriptions>
        <div class="section-title">操作记录</div>
        <el-timeline>
          <el-timeline-item v-for="log in currentTask.logs || []" :key="`${log.time}-${log.action}`" :timestamp="log.time">
            {{ log.action }}（{{ log.operator }}）
          </el-timeline-item>
        </el-timeline>
      </div>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { cameraInspectionApi } from '@/api'
import { INSPECTION_STATUS, inspectionStatusType, priorityType } from '@/utils/business'
import { extractRecords } from '@/utils/records'

const loading = ref(false)
const saving = ref(false)
const dialogVisible = ref(false)
const detailVisible = ref(false)
const tasks = ref<any[]>([])
const cameras = ref<any[]>([])
const currentTask = ref<any>(null)
const filters = reactive({ status: '', priority: '', keyword: '' })
const taskForm = reactive<any>({
  camera_id: '',
  inspection_type: '例行巡检',
  priority: 'normal',
  assignee: '技术运维员',
  plan_time: '',
  description: ''
})

const filteredTasks = computed(() => {
  const keyword = filters.keyword.trim()
  return tasks.value.filter(item => {
    if (filters.status && item.status !== filters.status) return false
    if (filters.priority && item.priority !== filters.priority) return false
    if (keyword && !`${item.camera_name || ''}${item.inspection_type || ''}${item.assignee || ''}`.includes(keyword)) return false
    return true
  })
})

function statusLabel(status: string) {
  return INSPECTION_STATUS[status as keyof typeof INSPECTION_STATUS] || status
}

function priorityLabel(priority: string) {
  if (priority === 'high') return '高'
  if (priority === 'medium') return '中'
  return '普通'
}

function resetForm() {
  Object.assign(taskForm, {
    camera_id: cameras.value[0]?.id || '',
    inspection_type: '例行巡检',
    priority: 'normal',
    assignee: '技术运维员',
    plan_time: '',
    description: ''
  })
  fillSuggestion()
}

function fillSuggestion() {
  const camera = cameras.value.find(item => item.id === taskForm.camera_id)
  const suggestion = camera?.suggestion || {}
  taskForm.inspection_type = suggestion.inspection_type || taskForm.inspection_type || '例行巡检'
  taskForm.priority = suggestion.priority || taskForm.priority || 'normal'
  taskForm.description = suggestion.description || taskForm.description || ''
}

function openCreateDialog() {
  resetForm()
  dialogVisible.value = true
}

function openDetail(row: any) {
  currentTask.value = row
  detailVisible.value = true
}

async function loadData() {
  loading.value = true
  try {
    const [taskRes, cameraRes] = await Promise.all([
      cameraInspectionApi.getInspectionTasks(),
      cameraInspectionApi.getCameras()
    ])
    tasks.value = extractRecords(taskRes)
    cameras.value = extractRecords(cameraRes)
  } catch {
    tasks.value = []
    cameras.value = []
  } finally {
    loading.value = false
  }
}

async function submitTask() {
  if (!taskForm.camera_id) {
    ElMessage.warning('请选择摄像头')
    return
  }
  saving.value = true
  try {
    await cameraInspectionApi.createInspectionTask({ ...taskForm })
    ElMessage.success('巡检任务已创建')
    dialogVisible.value = false
    loadData()
  } finally {
    saving.value = false
  }
}

async function startTask(row: any) {
  await cameraInspectionApi.startInspectionTask(row.id)
  ElMessage.success('巡检任务已开始处理')
  loadData()
}

async function completeTask(row: any) {
  const result = await ElMessageBox.prompt('填写巡检处理结果', '完成巡检', {
    confirmButtonText: '完成',
    cancelButtonText: '取消',
    inputValue: '已完成现场检查并处理异常'
  })
  await cameraInspectionApi.completeInspectionTask(row.id, { result: result.value })
  ElMessage.success('巡检任务已完成')
  loadData()
}

async function cancelTask(row: any) {
  await ElMessageBox.confirm('确认取消该巡检任务？', '取消任务', { type: 'warning' })
  await cameraInspectionApi.cancelInspectionTask(row.id)
  ElMessage.success('巡检任务已取消')
  loadData()
}

onMounted(loadData)
</script>

<style scoped>
.role-page-header,
.header-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.muted {
  color: var(--text-secondary);
  line-height: 1.6;
}

.dialog-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0 14px;
}

.detail-panel {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.section-title {
  color: var(--text-primary);
  font-weight: 700;
}
</style>
