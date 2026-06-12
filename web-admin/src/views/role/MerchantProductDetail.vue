<template>
  <div class="page-enter">
    <div class="page-header role-page-header">
      <div>
        <h2>货源详情</h2>
        <p>查看商品、农户与 AI 质检信息，确认库存后提交采购订单。</p>
      </div>
      <el-button @click="$router.push('/merchant/market')">返回货源市场</el-button>
    </div>

    <div v-loading="loading" class="detail-layout">
      <section class="page-card media-panel">
        <el-image
          v-if="imageOf(product)"
          class="main-image"
          :src="imageOf(product)"
          fit="cover"
          :preview-src-list="[imageOf(product)]"
        />
        <div v-else class="main-image empty-image">暂无图片</div>
        <div class="ai-card">
          <div class="section-title">AI 检测报告摘要</div>
          <el-descriptions :column="1" border>
            <el-descriptions-item label="报告 ID">{{ product.ai_report_id || '-' }}</el-descriptions-item>
            <el-descriptions-item label="病虫害诊断">{{ product.disease_type || product.disease_status || '-' }}</el-descriptions-item>
            <el-descriptions-item label="品质等级">{{ product.quality_grade || '-' }}</el-descriptions-item>
            <el-descriptions-item label="成熟度">{{ product.maturity || '-' }}</el-descriptions-item>
            <el-descriptions-item label="大小等级">{{ product.size_grade || '-' }}</el-descriptions-item>
            <el-descriptions-item label="风险等级">
              <el-tag :type="riskTagType(product.risk_level)" size="small">{{ product.risk_level || '-' }}</el-tag>
            </el-descriptions-item>
          </el-descriptions>
        </div>
      </section>

      <section class="page-card info-panel">
        <div class="title-line">
          <h3>{{ product.product_name || '货源详情' }}</h3>
          <el-tag :type="product.available ? 'success' : 'info'">{{ product.available ? '可购买' : '不可购买' }}</el-tag>
        </div>
        <p class="desc">{{ product.description || product.advice || '该货源已关联 AI 质检结果，建议结合标注图与风险等级进行采购决策。' }}</p>

        <div class="price-line">
          <strong>{{ money(product.unit_price) }}</strong>
          <span>/ {{ product.unit || '斤' }}</span>
        </div>

        <el-descriptions :column="2" border>
          <el-descriptions-item label="农户">{{ product.farmer_name || '示例农户' }}</el-descriptions-item>
          <el-descriptions-item label="产地 / 果园">{{ product.origin || '江西赣州' }} / {{ product.orchard_name || '-' }}</el-descriptions-item>
          <el-descriptions-item label="批次编号">{{ product.batch_no || '-' }}</el-descriptions-item>
          <el-descriptions-item label="库存">{{ product.stock_quantity || 0 }} {{ product.unit || '斤' }}</el-descriptions-item>
          <el-descriptions-item label="预计发货">{{ product.expected_ship_time || '-' }}</el-descriptions-item>
          <el-descriptions-item label="上架时间">{{ product.created_at || '-' }}</el-descriptions-item>
        </el-descriptions>

        <div class="tag-row">
          <el-tag :type="qualityTagType(product.quality_grade)">{{ product.quality_grade || '-' }}</el-tag>
          <el-tag>{{ product.maturity || '-' }}</el-tag>
          <el-tag>{{ product.size_grade || '-' }}</el-tag>
          <el-tag :type="riskTagType(product.risk_level)">{{ product.risk_level || '-' }}</el-tag>
        </div>

        <el-alert
          v-if="isHighRiskProduct(product)"
          type="warning"
          show-icon
          :closable="false"
          title="该货源存在 AI 风险提示"
          description="建议商户查看标注图与报告摘要，必要时要求农户复检或补充质检资料。"
        />

        <div class="order-box">
          <div class="section-title">购买下单</div>
          <el-input-number v-model="quantity" :min="1" :max="Number(product.stock_quantity || 1)" :precision="0" />
          <span>合计 {{ totalAmount }}</span>
          <el-button type="primary" :loading="submitting" :disabled="!product.available" @click="createOrder">提交订单</el-button>
        </div>
      </section>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { marketApi } from '@/api'
import { unwrapApiData } from '@/utils/apiData'
import { isHighRiskProduct, money } from '@/utils/business'
import { formatUrl, qualityTagType, riskTagType } from '@/utils/records'

const route = useRoute()
const router = useRouter()
const loading = ref(false)
const submitting = ref(false)
const quantity = ref(1)
const product = reactive<any>({})

const totalAmount = computed(() => money(Number(product.unit_price || 0) * quantity.value))

function imageOf(row: any) {
  return formatUrl(row?.annotated_image_url || row?.main_image_url || row?.image_url)
}

async function loadProduct() {
  loading.value = true
  try {
    const res: any = await marketApi.getProduct(String(route.params.id))
    Object.assign(product, unwrapApiData(res) || {})
    quantity.value = Math.min(1, Number(product.stock_quantity || 1))
  } finally {
    loading.value = false
  }
}

async function createOrder() {
  const stock = Number(product.stock_quantity || 0)
  if (quantity.value <= 0 || quantity.value > stock) {
    ElMessage.warning('购买数量不能超过当前库存')
    return
  }
  submitting.value = true
  try {
    await marketApi.createMerchantOrder({
      product_id: product.id,
      quantity: quantity.value,
      merchant_id: 'merchant_demo',
      merchant_name: '示例商户'
    })
    ElMessage.success('订单已提交，等待农户确认')
    router.push('/merchant/orders')
  } finally {
    submitting.value = false
  }
}

onMounted(loadProduct)
</script>

<style scoped>
.role-page-header,
.title-line,
.tag-row,
.order-box {
  display: flex;
  align-items: center;
  gap: 14px;
}

.role-page-header,
.title-line {
  justify-content: space-between;
}

.detail-layout {
  display: grid;
  grid-template-columns: 440px minmax(0, 1fr);
  gap: 16px;
}

.media-panel,
.info-panel {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.main-image {
  width: 100%;
  height: 320px;
  border-radius: 8px;
  border: 1px solid var(--border-light);
}

.empty-image {
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(10, 22, 40, 0.45);
  color: var(--text-secondary);
}

.title-line h3 {
  margin: 0;
  color: var(--text-primary);
  font-size: 24px;
}

.desc {
  color: var(--text-regular);
  line-height: 1.8;
}

.price-line strong {
  color: #f0b36b;
  font-size: 28px;
}

.price-line span {
  color: var(--text-secondary);
}

.tag-row {
  flex-wrap: wrap;
}

.section-title {
  color: var(--text-primary);
  font-weight: 700;
}

.order-box {
  margin-top: auto;
  padding: 16px;
  border: 1px solid var(--border-light);
  border-radius: 8px;
  background: rgba(10, 22, 40, 0.38);
  justify-content: space-between;
}
</style>
