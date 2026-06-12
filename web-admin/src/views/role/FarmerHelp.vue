<template>
  <div class="page-enter">
    <div class="page-header">
      <h2>问题上报 / 技术求助</h2>
      <p>迁移小程序“报修/求助”入口，支持把 AI 检测问题转交给技术运维。</p>
    </div>

    <el-alert
      class="todo-alert"
      type="info"
      :closable="false"
      show-icon
      title="TODO: 等待后端技术求助工单接口接入；当前提交会保存在本页面临时列表，便于 Web 流程演示。"
    />

    <div class="help-grid">
      <section class="page-card">
        <div class="section-title">提交技术求助</div>
        <el-form :model="form" label-width="92px">
          <el-form-item label="问题类型">
            <el-select v-model="form.type" style="width: 100%">
              <el-option label="AI 识别不准" value="misdetect" />
              <el-option label="病害处理咨询" value="disease" />
              <el-option label="果园设备故障" value="device" />
              <el-option label="采摘/批次问题" value="batch" />
            </el-select>
          </el-form-item>
          <el-form-item label="关联果园">
            <el-input v-model="form.orchard" placeholder="果园名称或地块编号" />
          </el-form-item>
          <el-form-item label="紧急程度">
            <el-radio-group v-model="form.priority">
              <el-radio-button label="普通" />
              <el-radio-button label="紧急" />
              <el-radio-button label="严重" />
            </el-radio-group>
          </el-form-item>
          <el-form-item label="问题描述">
            <el-input v-model="form.description" type="textarea" :rows="6" placeholder="请描述现场现象、检测结果或需要协助的事项" />
          </el-form-item>
          <el-form-item>
            <el-button type="primary" @click="submitHelp">提交求助</el-button>
            <el-button @click="$router.push('/farmer/history')">选择检测记录</el-button>
          </el-form-item>
        </el-form>
      </section>

      <section class="page-card">
        <div class="section-title">最近求助</div>
        <el-table :data="tickets" height="360">
          <el-table-column prop="createdAt" label="时间" width="150" />
          <el-table-column prop="type" label="类型" width="120" />
          <el-table-column prop="priority" label="紧急程度" width="100">
            <template #default="{ row }">
              <el-tag :type="row.priority === '严重' ? 'danger' : row.priority === '紧急' ? 'warning' : 'info'" size="small">{{ row.priority }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="description" label="描述" min-width="180" />
          <el-table-column prop="status" label="状态" width="110" />
        </el-table>
        <el-empty v-if="tickets.length === 0" description="暂无求助记录" />
      </section>
    </div>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'

const form = reactive({
  type: 'misdetect',
  orchard: '',
  priority: '普通',
  description: ''
})

const typeMap: Record<string, string> = {
  misdetect: 'AI 识别不准',
  disease: '病害处理咨询',
  device: '果园设备故障',
  batch: '采摘/批次问题'
}

const tickets = ref<any[]>([])

function submitHelp() {
  if (!form.description.trim()) {
    ElMessage.warning('请填写问题描述')
    return
  }
  tickets.value.unshift({
    id: Date.now(),
    createdAt: new Date().toLocaleString(),
    type: typeMap[form.type],
    priority: form.priority,
    description: form.description,
    status: '待运维接入'
  })
  Object.assign(form, { type: 'misdetect', orchard: '', priority: '普通', description: '' })
  ElMessage.success('求助已记录，后续可转交技术运维端处理')
}
</script>

<style scoped>
.todo-alert {
  margin-bottom: 16px;
}

.help-grid {
  display: grid;
  grid-template-columns: minmax(360px, 0.8fr) minmax(0, 1.2fr);
  gap: 16px;
}

.section-title {
  margin-bottom: 16px;
  font-weight: 700;
  color: var(--text-primary);
}
</style>
