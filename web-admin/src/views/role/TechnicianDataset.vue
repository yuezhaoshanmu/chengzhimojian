<template>
  <div class="page-enter">
    <div class="page-header role-page-header">
      <div>
        <h2>数据集状态</h2>
        <p>只读查看当前后端 orange_date 数据集目录和类别图片数量。</p>
      </div>
      <el-button @click="loadDataset" :loading="loading">
        <el-icon><Refresh /></el-icon>
        刷新数据集
      </el-button>
    </div>

    <div class="page-card summary-card">
      <el-descriptions :column="3" border>
        <el-descriptions-item label="数据集根目录">{{ dataset.root || '-' }}</el-descriptions-item>
        <el-descriptions-item label="目录存在">{{ dataset.exists ? '是' : '否' }}</el-descriptions-item>
        <el-descriptions-item label="图片总数">{{ dataset.total_images || 0 }}</el-descriptions-item>
      </el-descriptions>
    </div>

    <div class="dataset-grid" v-loading="loading">
      <section v-for="group in dataset.groups || []" :key="group.name" class="page-card">
        <div class="section-title">
          <span>{{ group.name }}</span>
          <el-tag :type="group.exists ? 'success' : 'danger'">{{ group.image_count }} 张</el-tag>
        </div>
        <el-table :data="group.classes" height="360">
          <el-table-column prop="name" label="类别" width="160" />
          <el-table-column prop="image_count" label="图片数" width="100" />
          <el-table-column prop="path" label="路径" min-width="260" show-overflow-tooltip />
        </el-table>
      </section>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { opsApi } from '@/api'
import { unwrapApiData } from '@/utils/apiData'

const loading = ref(false)
const dataset = ref<any>({})

async function loadDataset() {
  loading.value = true
  try {
    const res: any = await opsApi.getDatasetStatus()
    dataset.value = unwrapApiData(res) || {}
  } catch {
    dataset.value = {}
  } finally {
    loading.value = false
  }
}

onMounted(loadDataset)
</script>

<style scoped>
.role-page-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.summary-card {
  margin-bottom: 16px;
}

.dataset-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
}

.section-title {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 14px;
  color: var(--text-primary);
  font-weight: 700;
}
</style>
