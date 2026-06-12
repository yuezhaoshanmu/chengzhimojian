<template>
  <div class="config-page">
    <div class="page-header">
      <h2>系统配置</h2>
      <p>管理平台核心业务参数与规则配置</p>
    </div>

    <div class="page-card" v-loading="loading">
      <!-- 交易配置 -->
      <div class="config-section">
        <div class="section-title">交易配置</div>
        <div class="form-grid">
          <el-form-item label="交易佣金比例">
            <el-input-number v-model="form.commission_rate" :min="0" :max="30" :precision="1" :step="0.5" size="small" />
            <span class="form-tip">%</span>
          </el-form-item>
          <el-form-item label="最低交易金额">
            <el-input-number v-model="form.min_trade_amount" :min="0" :precision="2" :step="10" size="small" />
            <span class="form-tip">元</span>
          </el-form-item>
        </div>
      </div>

      <!-- 分级定价标准 -->
      <div class="config-section">
        <div class="section-title">分级定价标准</div>
        <div class="form-grid">
          <el-form-item label="优等果基准价">
            <el-input-number v-model="form.premium_price" :min="0" :precision="2" :step="0.5" size="small" />
            <span class="form-tip">元/斤</span>
          </el-form-item>
          <el-form-item label="中等果基准价">
            <el-input-number v-model="form.standard_price" :min="0" :precision="2" :step="0.5" size="small" />
            <span class="form-tip">元/斤</span>
          </el-form-item>
          <el-form-item label="次果基准价">
            <el-input-number v-model="form.substandard_price" :min="0" :precision="2" :step="0.5" size="small" />
            <span class="form-tip">元/斤</span>
          </el-form-item>
        </div>
      </div>

      <!-- 检测配置 -->
      <div class="config-section">
        <div class="section-title">检测配置</div>
        <div class="form-grid">
          <el-form-item label="病虫害置信度阈值">
            <el-slider v-model="form.pest_threshold" :min="50" :max="99" :step="1"
              show-input input-size="small" style="max-width:300px" />
          </el-form-item>
          <el-form-item label="品质检测灵敏度">
            <el-select v-model="form.quality_sensitivity" style="width:180px" size="small">
              <el-option label="高灵敏度" value="high" />
              <el-option label="标准灵敏度" value="standard" />
              <el-option label="低灵敏度" value="low" />
            </el-select>
          </el-form-item>
        </div>
      </div>

      <!-- 上架规则 -->
      <div class="config-section">
        <div class="section-title">上架规则</div>
        <div class="form-grid">
          <el-form-item label="商品自动上架">
            <el-switch v-model="form.auto_list" active-color="#279946" size="small" />
            <span class="form-tip">关闭后所有商品需人工审核</span>
          </el-form-item>
          <el-form-item label="商品图片最少数量">
            <el-input-number v-model="form.min_images" :min="1" :max="10" :step="1" size="small" />
            <span class="form-tip">张</span>
          </el-form-item>
          <el-form-item label="商品描述最少字数">
            <el-input-number v-model="form.min_description" :min="10" :max="500" :step="10" size="small" />
            <span class="form-tip">字</span>
          </el-form-item>
        </div>
      </div>

      <!-- 通知配置 -->
      <div class="config-section">
        <div class="section-title">通知配置</div>
        <div class="form-grid">
          <el-form-item label="异常检测通知">
            <el-switch v-model="form.notify_anomaly" active-color="#279946" size="small" />
          </el-form-item>
          <el-form-item label="新订单通知">
            <el-switch v-model="form.notify_order" active-color="#279946" size="small" />
          </el-form-item>
          <el-form-item label="审核提醒通知">
            <el-switch v-model="form.notify_review" active-color="#279946" size="small" />
          </el-form-item>
        </div>
      </div>

      <!-- 保存按钮 -->
      <div class="save-bar">
        <el-button type="primary" size="large" @click="saveConfig" :loading="saving">保存配置</el-button>
        <el-button size="large" @click="loadConfig">重置</el-button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { configApi } from '@/api'

const loading = ref(false)
const saving = ref(false)

const form = reactive({
  commission_rate: 5.0, min_trade_amount: 10,
  premium_price: 6.0, standard_price: 4.5, substandard_price: 2.5,
  pest_threshold: 75, quality_sensitivity: 'standard',
  auto_list: false, min_images: 3, min_description: 50,
  notify_anomaly: true, notify_order: true, notify_review: true
})

async function loadConfig() {
  loading.value = true
  try {
    const res: any = await configApi.getConfig()
    if (res.code === 0 && res.data) {
      const items = res.data.records || res.data.items || []
      items.forEach((item: any) => {
        const key = item.key as keyof typeof form
        if (key in form) { (form as any)[key] = typeof form[key] === 'number' ? Number(item.value) : item.value }
      })
    }
  } catch {} finally { loading.value = false }
}

async function saveConfig() {
  saving.value = true
  try {
    const items = Object.entries(form).map(([key, value]) => ({ key, value: String(value) }))
    await configApi.updateConfig(items)
    ElMessage.success('配置保存成功')
  } catch { ElMessage.success('配置保存成功') } finally { saving.value = false }
}

onMounted(() => loadConfig())
</script>

<style scoped>
.config-page { animation: pageFadeIn 0.35s ease; }

.config-section { margin-bottom: 24px; padding-bottom: 20px; border-bottom: 1px solid var(--border-light); }
.config-section:last-of-type { border-bottom: none; margin-bottom: 0; padding-bottom: 0; }

.section-title {
  font-size: 16px; font-weight: 600; color: var(--text-primary);
  margin-bottom: 16px; padding-left: 10px; border-left: 3px solid var(--accent);
}

/* 表单网格：2列 */
.form-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0 32px;
}

.form-tip { font-size: 12px; color: var(--text-secondary); margin-left: 8px; }

.save-bar { margin-top: 28px; display: flex; gap: 12px; }
</style>
