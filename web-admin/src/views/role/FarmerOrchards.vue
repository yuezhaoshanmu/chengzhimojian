<template>
  <div class="page-enter">
    <div class="page-header role-page-header">
      <div>
        <h2>果园 / 果树信息</h2>
        <p>迁移小程序农户果园能力：果园基础档案、设备在线率、最近检测情况。</p>
      </div>
      <el-button type="primary" @click="dialogVisible = true">
        <el-icon><Plus /></el-icon>
        新增果园
      </el-button>
    </div>

    <div class="orchard-grid" v-loading="loading">
      <section v-for="item in orchards" :key="item.id" class="page-card orchard-card">
        <div class="orchard-title">
          <div>
            <h3>{{ item.name }}</h3>
            <p>{{ item.address || item.location || '暂无地址' }}</p>
          </div>
          <el-tag :type="Number(item.device_online_rate || 0) >= 80 ? 'success' : 'warning'">
            设备在线率 {{ item.device_online_rate || 0 }}%
          </el-tag>
        </div>
        <div class="orchard-metrics">
          <div>
            <strong>{{ item.area || 0 }}</strong>
            <span>亩</span>
          </div>
          <div>
            <strong>{{ item.tree_count || 0 }}</strong>
            <span>果树</span>
          </div>
          <div>
            <strong>{{ item.device_total || 0 }}</strong>
            <span>设备</span>
          </div>
        </div>
        <div class="orchard-footer">
          <span>最近检测：{{ item.last_detection_time || '暂无' }}</span>
          <el-button link type="primary" @click="$router.push('/farmer/detect')">去检测</el-button>
        </div>
      </section>
      <el-empty v-if="!loading && orchards.length === 0" description="暂无果园信息" />
    </div>

    <el-dialog v-model="dialogVisible" title="新增果园" width="520px">
      <el-form :model="form" label-width="86px">
        <el-form-item label="果园名称">
          <el-input v-model="form.name" placeholder="如：信丰示范果园" />
        </el-form-item>
        <el-form-item label="面积(亩)">
          <el-input-number v-model="form.area" :min="0" :precision="1" style="width: 100%" />
        </el-form-item>
        <el-form-item label="果树数量">
          <el-input-number v-model="form.tree_count" :min="0" style="width: 100%" />
        </el-form-item>
        <el-form-item label="所在区域">
          <el-input v-model="form.location" placeholder="如：赣州市信丰县" />
        </el-form-item>
        <el-form-item label="详细地址">
          <el-input v-model="form.address" type="textarea" :rows="3" placeholder="果园道路、地块编号等" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="createOrchard">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { orchardApi } from '@/api'

const loading = ref(false)
const saving = ref(false)
const dialogVisible = ref(false)
const orchards = ref<any[]>([])
const form = reactive({
  name: '',
  area: 0,
  tree_count: 0,
  location: '',
  address: ''
})

async function loadOrchards() {
  loading.value = true
  try {
    const res: any = await orchardApi.getList()
    orchards.value = Array.isArray(res.data) ? res.data : []
  } catch {
    orchards.value = []
  } finally {
    loading.value = false
  }
}

async function createOrchard() {
  if (!form.name.trim()) {
    ElMessage.warning('请填写果园名称')
    return
  }
  saving.value = true
  try {
    const res: any = await orchardApi.create(form)
    if (res.code === 0) {
      ElMessage.success('果园已创建')
      dialogVisible.value = false
      Object.assign(form, { name: '', area: 0, tree_count: 0, location: '', address: '' })
      loadOrchards()
    }
  } catch {
    ElMessage.error('保存失败')
  } finally {
    saving.value = false
  }
}

onMounted(loadOrchards)
</script>

<style scoped>
.role-page-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.orchard-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
}

.orchard-card {
  min-height: 220px;
}

.orchard-title {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 22px;
}

.orchard-title h3 {
  color: var(--text-primary);
  font-size: 18px;
  margin-bottom: 8px;
}

.orchard-title p,
.orchard-footer {
  color: var(--text-secondary);
}

.orchard-metrics {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
  margin-bottom: 18px;
}

.orchard-metrics div {
  padding: 14px;
  border-radius: 8px;
  background: rgba(10, 22, 40, 0.5);
  border: 1px solid var(--border-light);
}

.orchard-metrics strong {
  display: block;
  font-size: 26px;
  color: var(--text-primary);
}

.orchard-metrics span {
  color: var(--text-secondary);
}

.orchard-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
</style>
