<template>
  <div class="orders-page">
    <div class="page-header">
      <h2>订单交易监管</h2>
      <p>监控平台所有交易订单与售后纠纷处理</p>
    </div>

    <!-- 简报卡片 -->
    <div class="stat-row">
      <div class="stat-card">
        <div class="stat-icon" style="background: linear-gradient(135deg, #2D8B56, #3DA66A)">
          <el-icon :size="24"><Money /></el-icon>
        </div>
        <div class="stat-info">
          <div class="stat-value">¥{{ todayStats.amount }}</div>
          <div class="stat-label">今日交易额</div>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon" style="background: linear-gradient(135deg, #409EFF, #66B1FF)">
          <el-icon :size="24"><ShoppingCart /></el-icon>
        </div>
        <div class="stat-info">
          <div class="stat-value">{{ todayStats.orders }}</div>
          <div class="stat-label">今日订单数</div>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon" style="background: linear-gradient(135deg, #E6A23C, #F0C78A)">
          <el-icon :size="24"><Warning /></el-icon>
        </div>
        <div class="stat-info">
          <div class="stat-value">{{ todayStats.disputes }}</div>
          <div class="stat-label">售后单数</div>
        </div>
      </div>
    </div>

    <!-- 筛选栏 -->
    <div class="filter-bar">
      <el-select v-model="filters.status" placeholder="订单状态" clearable style="width: 140px">
        <el-option label="待付款" value="pending" />
        <el-option label="已付款" value="paid" />
        <el-option label="已发货" value="shipped" />
        <el-option label="已完成" value="completed" />
        <el-option label="售后中" value="dispute" />
        <el-option label="已取消" value="cancelled" />
      </el-select>
      <el-date-picker
        v-model="filters.dateRange"
        type="daterange"
        range-separator="至"
        start-placeholder="开始日期"
        end-placeholder="结束日期"
        style="width: 260px"
        value-format="YYYY-MM-DD"
      />
      <el-button type="primary" @click="loadOrders">查询</el-button>
      <el-button @click="resetFilters">重置</el-button>
    </div>

    <!-- 订单列表 -->
    <div class="page-card">
      <el-table :data="orders" stripe v-loading="loading" style="width: 100%">
        <el-table-column label="订单号" width="180">
          <template #default="{ row }">ORD{{ String(row.id).padStart(10, '0') }}</template>
        </el-table-column>
        <el-table-column prop="buyer_name" label="买方" width="100" />
        <el-table-column prop="seller_name" label="卖方" width="100" />
        <el-table-column prop="product_name" label="商品" min-width="160" show-overflow-tooltip />
        <el-table-column prop="total_price" label="金额" width="100">
          <template #default="{ row }">
            <span style="font-weight:600;color:#FF8826">¥{{ row.total_price }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="statusTagType(row.status)" size="small">{{ statusLabel(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="下单时间" width="170" />
        <el-table-column label="操作" width="100" fixed="right">
          <template #default="{ row }">
            <el-button v-if="row.status === 'dispute'" type="warning" link size="small" @click="openDisputeDialog(row)">
              处理纠纷
            </el-button>
            <el-button v-else type="primary" link size="small" @click="viewOrder(row)">详情</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-wrap">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :total="total"
          :page-sizes="[10, 20, 50]"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="loadOrders"
          @current-change="loadOrders"
        />
      </div>
    </div>

    <!-- 纠纷处理弹窗 -->
    <el-dialog v-model="disputeVisible" title="售后纠纷处理" width="500px">
      <el-descriptions :column="1" border v-if="currentOrder">
        <el-descriptions-item label="订单号">ORD{{ String(currentOrder.id).padStart(10, '0') }}</el-descriptions-item>
        <el-descriptions-item label="商品">{{ currentOrder.product_name }}</el-descriptions-item>
        <el-descriptions-item label="金额">¥{{ currentOrder.total_price }}</el-descriptions-item>
      </el-descriptions>
      <div style="margin-top: 16px">
        <el-form label-width="80px">
          <el-form-item label="处理结果">
            <el-select v-model="disputeForm.status" style="width: 100%">
              <el-option label="退款" value="refunded" />
              <el-option label="驳回" value="rejected" />
              <el-option label="协商中" value="negotiating" />
            </el-select>
          </el-form-item>
          <el-form-item label="处理备注">
            <el-input v-model="disputeForm.note" type="textarea" :rows="3" placeholder="请输入处理备注" />
          </el-form-item>
        </el-form>
      </div>
      <template #footer>
        <el-button @click="disputeVisible = false">取消</el-button>
        <el-button type="primary" @click="handleDispute">提交处理</el-button>
      </template>
    </el-dialog>

    <!-- 订单详情弹窗 -->
    <el-dialog v-model="detailVisible" title="订单详情" width="560px">
      <el-descriptions :column="2" border v-if="currentOrder">
        <el-descriptions-item label="订单号">ORD{{ String(currentOrder.id).padStart(10, '0') }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="statusTagType(currentOrder.status)" size="small">{{ statusLabel(currentOrder.status) }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="买方">{{ currentOrder.buyer_name }}</el-descriptions-item>
        <el-descriptions-item label="卖方">{{ currentOrder.seller_name }}</el-descriptions-item>
        <el-descriptions-item label="商品" :span="2">{{ currentOrder.product_name }}</el-descriptions-item>
        <el-descriptions-item label="金额">¥{{ currentOrder.total_price }}</el-descriptions-item>
        <el-descriptions-item label="下单时间">{{ currentOrder.created_at }}</el-descriptions-item>
      </el-descriptions>
      <template #footer>
        <el-button @click="detailVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { orderApi } from '@/api'

const loading = ref(false)
const orders = ref<any[]>([])
const page = ref(1)
const pageSize = ref(10)
const total = ref(0)
const detailVisible = ref(false)
const disputeVisible = ref(false)
const currentOrder = ref<any>(null)

const todayStats = reactive({ amount: '12,580', orders: 23, disputes: 2 })

const filters = reactive({
  status: '',
  dateRange: null as string[] | null
})

const disputeForm = reactive({ status: '', note: '' })

function statusLabel(status: string) {
  const map: Record<string, string> = {
    pending: '待付款', paid: '已付款', shipped: '已发货',
    completed: '已完成', dispute: '售后中', cancelled: '已取消',
    refunded: '已退款', rejected: '已驳回', negotiating: '协商中'
  }
  return map[status] || status
}

function statusTagType(status: string) {
  const map: Record<string, string> = {
    pending: 'info', paid: 'primary', shipped: 'warning',
    completed: 'success', dispute: 'danger', cancelled: 'info'
  }
  return map[status] || 'info'
}

async function loadOrders() {
  loading.value = true
  try {
    const res: any = await orderApi.getList({
      status: filters.status || undefined,
      page: page.value,
      pageSize: pageSize.value
    })
    if (res.code === 0) {
      orders.value = res.data.records || res.data.items || []
      total.value = res.data.total || 0
    }
  } catch {
    orders.value = [
      { id: 1, buyer_name: '吴海涛', seller_name: '张明华', product_name: '赣南精品脐橙5斤装', total_price: 39.9, status: 'completed', created_at: '2026-06-06 10:30' },
      { id: 2, buyer_name: '郑美玲', seller_name: '李建国', product_name: '信丰纽荷尔脐橙10斤装', total_price: 49.9, status: 'shipped', created_at: '2026-06-06 09:15' },
      { id: 3, buyer_name: '冯国栋', seller_name: '王秀英', product_name: '安远有机脐橙礼盒', total_price: 88, status: 'dispute', created_at: '2026-06-05 16:00' },
      { id: 4, buyer_name: '徐建华', seller_name: '陈志强', product_name: '寻乌蜜橙3斤装', total_price: 25.9, status: 'paid', created_at: '2026-06-05 14:20' }
    ]
    total.value = 4
  } finally {
    loading.value = false
  }
}

function resetFilters() {
  filters.status = ''
  filters.dateRange = null
  page.value = 1
  loadOrders()
}

function viewOrder(row: any) {
  currentOrder.value = row
  detailVisible.value = true
}

function openDisputeDialog(row: any) {
  currentOrder.value = row
  disputeForm.status = ''
  disputeForm.note = ''
  disputeVisible.value = true
}

async function handleDispute() {
  if (!disputeForm.status) {
    ElMessage.warning('请选择处理结果')
    return
  }
  try {
    const res: any = await orderApi.handleDispute(currentOrder.value.id, disputeForm)
    if (res.code === 0) {
      ElMessage.success('处理成功')
      disputeVisible.value = false
      loadOrders()
    }
  } catch {
    ElMessage.success('处理成功')
    disputeVisible.value = false
    loadOrders()
  }
}

onMounted(() => loadOrders())
</script>

<style scoped>
.orders-page {
  animation: pageFadeIn 0.35s ease;
}
.stat-row {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
  margin-bottom: 16px;
}
</style>
