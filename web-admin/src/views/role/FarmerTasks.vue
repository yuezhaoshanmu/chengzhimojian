<template>
  <div class="page-enter">
    <div class="page-header role-page-header">
      <div>
        <h2>农事任务 / 处理建议</h2>
        <p>根据有效 AI 诊断记录生成待处理任务，形成“检测 → 建议 → 处理”的 Web 闭环。</p>
      </div>
      <el-button @click="loadTasks" :loading="loading">
        <el-icon><Refresh /></el-icon>
        刷新任务
      </el-button>
    </div>

    <el-alert
      class="todo-alert"
      type="info"
      :closable="false"
      show-icon
      title="TODO: 等待后端农事任务接口接入；当前任务由真实检测历史中的诊断建议自动派生。"
    />

    <div class="task-grid" v-loading="loading">
      <section v-for="task in tasks" :key="task.id" class="page-card task-card">
        <div class="task-top">
          <div>
            <h3>{{ task.title }}</h3>
            <p>{{ task.source }}</p>
          </div>
          <el-tag :type="task.priorityType">{{ task.priority }}</el-tag>
        </div>
        <p class="task-advice">{{ task.advice }}</p>
        <div class="task-meta">
          <span>建议完成：{{ task.deadline }}</span>
          <el-button size="small" type="primary" plain @click="finishTask(task)">标记处理</el-button>
        </div>
      </section>
      <el-empty v-if="!loading && tasks.length === 0" description="暂无待处理任务" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { detectionApi } from '@/api'
import { extractRecords, isValidHistoryRecord, normalizeDetectionRecord, riskTagType } from '@/utils/records'

interface FarmerTask {
  id: string | number
  title: string
  source: string
  advice: string
  priority: string
  priorityType: string
  deadline: string
}

const loading = ref(false)
const tasks = ref<FarmerTask[]>([])

async function loadTasks() {
  loading.value = true
  try {
    const res: any = await detectionApi.getDetectionRecords({ type: 'all', page: 1, pageSize: 30 })
    tasks.value = extractRecords(res)
      .filter(isValidHistoryRecord)
      .map(normalizeDetectionRecord)
      .filter(item => item.diagnosisType !== '健康' || item.riskLevel.includes('中') || item.riskLevel.includes('高'))
      .slice(0, 12)
      .map(item => ({
        id: item.id,
        title: `${item.objectLabel} ${item.diagnosisType} 处理`,
        source: `来源：${item.createdAt} AI 检测`,
        advice: item.advice,
        priority: item.riskLevel.includes('高') ? '高优先级' : item.riskLevel.includes('中') ? '中优先级' : '常规巡查',
        priorityType: riskTagType(item.riskLevel),
        deadline: item.riskLevel.includes('高') ? '24小时内' : item.riskLevel.includes('中') ? '3天内' : '7天内'
      }))
  } catch {
    tasks.value = []
  } finally {
    loading.value = false
  }
}

function finishTask(task: FarmerTask) {
  tasks.value = tasks.value.filter(item => item.id !== task.id)
  ElMessage.success('已在前端标记处理，后续可接入后端任务状态接口')
}

onMounted(loadTasks)
</script>

<style scoped>
.role-page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
}

.todo-alert {
  margin-bottom: 16px;
}

.task-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
}

.task-card {
  min-height: 210px;
}

.task-top,
.task-meta {
  display: flex;
  justify-content: space-between;
  gap: 12px;
}

.task-top h3 {
  color: var(--text-primary);
  font-size: 17px;
  margin-bottom: 6px;
}

.task-top p,
.task-meta {
  color: var(--text-secondary);
}

.task-advice {
  margin: 18px 0;
  color: var(--text-regular);
  line-height: 1.7;
}

.task-meta {
  align-items: center;
}
</style>
