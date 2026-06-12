<template>
  <div class="page-enter">
    <div class="page-header role-page-header">
      <div>
        <h2>订单管理</h2>
        <p>查看商户采购订单，完成确认、拒绝、发货和成交记录闭环。</p>
      </div>
      <el-button :loading="loading" @click="loadOrders">
        <el-icon><Refresh /></el-icon>
        刷新订单
      </el-button>
    </div>

    <div class="filter-bar">
      <el-select v-model="filters.status" placeholder="订单状态" clearable style="width: 160px">
        <el-option v-for="(label, key) in ORDER_STATUS" :key="key" :label="label" :value="key" />
      </el-select>
      <el-input v-model="filters.keyword" placeholder="搜索订单号 / 商品 / 商户" clearable style="width: 300px" />
    </div>

    <div class="page-card">
      <el-table :data="filteredOrders" v-loading="loading" height="590">
        <el-table-column prop="id" label="订单编号" min-width="180" />
        <el-table-column prop="product_name" label="商品名称" min-width="160" />
        <el-table-column prop="merchant_name" label="商户名称" width="120" />
        <el-table-column label="购买数量" width="110">
          <template #default="{ row }">{{ row.quantity }} {{ row.unit }}</template>
        </el-table-column>
        <el-table-column label="订单金额" width="110">
          <template #default="{ row }">{{ money(row.total_amount) }}</template>
        </el-table-column>
        <el-table-column label="AI 质检摘要" min-width="240">
          <template #default="{ row }">
            <div class="tag-row">
              <el-tag :type="qualityTagType(row.quality_grade)" size="small">{{ row.quality_grade || '-' }}</el-tag>
              <el-tag size="small">{{ row.maturity || '-' }}</el-tag>
              <el-tag size="small">{{ row.size_grade || '-' }}</el-tag>
              <el-tag :type="riskTagType(row.risk_level)" size="small">{{ row.risk_level || '-' }}</el-tag>
            </div>
            <span class="muted">{{ row.disease_type || row.disease_status || '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="订单状态" width="110">
          <template #default="{ row }">
            <el-tag :type="orderStatusType(row.status)" size="small">{{ row.status_label || statusLabel(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="下单时间" min-width="150" />
        <el-table-column label="操作" width="240" fixed="right">
          <template #default="{ row }">
            <el-button v-if="row.status === 'pending_confirm'" link type="success" @click="confirmOrder(row)">确认</el-button>
            <el-button v-if="row.status === 'pending_confirm'" link type="danger" @click="rejectOrder(row)">拒绝</el-button>
            <el-button v-if="row.status === 'pending_delivery'" link type="primary" @click="shipOrder(row)">发货</el-button>
            <el-button link @click="openDetail(row)">详情</el-button>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!loading && filteredOrders.length === 0" description="暂无订单" />
    </div>

    <el-drawer v-model="detailVisible" title="订单详情" size="520px">
      <div v-if="currentOrder" class="detail-panel">
        <el-image
          v-if="imageOf(currentOrder)"
          class="detail-image"
          :src="imageOf(currentOrder)"
          fit="cover"
          :preview-src-list="[imageOf(currentOrder)]"
        />
        <el-descriptions :column="1" border>
          <el-descriptions-item label="订单编号">{{ currentOrder.id }}</el-descriptions-item>
          <el-descriptions-item label="商品">{{ currentOrder.product_name }} / {{ currentOrder.batch_no }}</el-descriptions-item>
          <el-descriptions-item label="商户">{{ currentOrder.merchant_name }}</el-descriptions-item>
          <el-descriptions-item label="数量">{{ currentOrder.quantity }} {{ currentOrder.unit }}</el-descriptions-item>
          <el-descriptions-item label="金额">{{ money(currentOrder.total_amount) }}</el-descriptions-item>
          <el-descriptions-item label="AI 报告">{{ currentOrder.ai_report_id || '-' }}</el-descriptions-item>
          <el-descriptions-item label="品质">{{ currentOrder.quality_grade }} / {{ currentOrder.maturity }} / {{ currentOrder.size_grade }}</el-descriptions-item>
          <el-descriptions-item label="诊断">{{ currentOrder.disease_type || currentOrder.disease_status }} / {{ currentOrder.risk_level }}</el-descriptions-item>
        </el-descriptions>
        <div class="section-title">状态时间线</div>
        <el-timeline>
          <el-timeline-item v-for="log in currentOrder.logs || []" :key="`${log.time}-${log.action}`" :timestamp="log.time">
            {{ log.action }}（{{ log.operator }}）
          </el-timeline-item>
        </el-timeline>
      </div>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { marketApi } from '@/api'
import { ORDER_STATUS, money, orderStatusType } from '@/utils/business'
import { extractRecords, formatUrl, qualityTagType, riskTagType } from '@/utils/records'

const route = useRoute()
const loading = ref(false)
const orders = ref<any[]>([])
const detailVisible = ref(false)
const currentOrder = ref<any>(null)
const filters = reactive({ status: '', keyword: '' })

const filteredOrders = computed(() => {
  const productId = String(route.query.product_id || '')
  const keyword = filters.keyword.trim()
  return orders.value.filter(item => {
    if (productId && item.product_id !== productId) return false
    if (filters.status && item.status !== filters.status) return false
    if (keyword && !`${item.id || ''}${item.product_name || ''}${item.merchant_name || ''}`.includes(keyword)) return false
    return true
  })
})

function statusLabel(status: string) {
  return ORDER_STATUS[status as keyof typeof ORDER_STATUS] || status
}

function imageOf(row: any) {
  return formatUrl(row.annotated_image_url || row.main_image_url || row.image_url)
}

function openDetail(row: any) {
  currentOrder.value = row
  detailVisible.value = true
}

async function loadOrders() {
  loading.value = true
  try {
    const res: any = await marketApi.getFarmerOrders()
    orders.value = extractRecords(res)
  } catch {
    orders.value = []
  } finally {
    loading.value = false
  }
}

async function confirmOrder(row: any) {
  await ElMessageBox.confirm('确认后订单进入待发货状态，是否继续？', '确认订单', { type: 'warning' })
  await marketApi.confirmFarmerOrder(row.id, { operator: '示例农户' })
  ElMessage.success('订单已确认')
  loadOrders()
}

async function rejectOrder(row: any) {
  await ElMessageBox.confirm('拒绝后订单取消，系统会恢复商品库存，是否继续？', '拒绝订单', { type: 'warning' })
  await marketApi.rejectFarmerOrder(row.id, { operator: '示例农户' })
  ElMessage.success('订单已拒绝，库存已恢复')
  loadOrders()
}

async function shipOrder(row: any) {
  await ElMessageBox.confirm('确认发货后订单进入运输中，商户可确认收货。', '发货确认', { type: 'warning' })
  await marketApi.shipFarmerOrder(row.id, { operator: '示例农户' })
  ElMessage.success('订单已发货')
  loadOrders()
}

onMounted(loadOrders)
</script>

<style scoped>
.role-page-header,
.tag-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.tag-row {
  justify-content: flex-start;
  flex-wrap: wrap;
  margin-bottom: 6px;
}

.muted {
  color: var(--text-secondary);
  font-size: 13px;
}

.detail-panel {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.detail-image {
  width: 100%;
  height: 260px;
  border-radius: 8px;
  border: 1px solid var(--border-light);
}

.section-title {
  color: var(--text-primary);
  font-weight: 700;
}
</style>
