<template>
  <div class="page-enter">
    <div class="page-header role-page-header">
      <div>
        <h2>我的货源</h2>
        <p>管理已关联 AI 质检结果的脐橙商品，商品上架后会同步进入商户端货源市场。</p>
      </div>
      <el-button type="primary" @click="$router.push('/farmer/products/create')">
        <el-icon><Plus /></el-icon>
        新增货源
      </el-button>
    </div>

    <div class="filter-bar product-filter">
      <el-select v-model="filters.status" placeholder="上架状态" clearable style="width: 140px">
        <el-option v-for="(label, key) in PRODUCT_STATUS" :key="key" :label="label" :value="key" />
      </el-select>
      <el-select v-model="filters.quality" placeholder="品质等级" clearable style="width: 140px">
        <el-option label="优果" value="优" />
        <el-option label="良果" value="良" />
        <el-option label="次果" value="次" />
        <el-option label="劣果" value="劣" />
      </el-select>
      <el-select v-model="filters.maturity" placeholder="成熟度" clearable style="width: 140px">
        <el-option label="未成熟" value="未成熟" />
        <el-option label="转色期" value="转色期" />
        <el-option label="成熟" value="成熟" />
        <el-option label="过熟" value="过熟" />
      </el-select>
      <el-select v-model="filters.size" placeholder="大小等级" clearable style="width: 140px">
        <el-option label="小果" value="小" />
        <el-option label="中果" value="中" />
        <el-option label="大果" value="大" />
        <el-option label="特大果" value="特大" />
      </el-select>
      <el-select v-model="filters.risk" placeholder="风险等级" clearable style="width: 140px">
        <el-option label="低风险" value="低" />
        <el-option label="中风险" value="中" />
        <el-option label="高风险" value="高" />
      </el-select>
      <el-select v-model="filters.sort" placeholder="排序" style="width: 150px">
        <el-option label="创建时间" value="created_at" />
        <el-option label="库存数量" value="stock_quantity" />
      </el-select>
      <el-input v-model="filters.keyword" placeholder="搜索商品名称 / 批次编号" clearable style="width: 260px" />
      <el-button :loading="loading" @click="loadProducts">
        <el-icon><Refresh /></el-icon>
        刷新
      </el-button>
    </div>

    <div class="page-card">
      <el-table :data="filteredProducts" v-loading="loading" height="590">
        <el-table-column label="商品图" width="116">
          <template #default="{ row }">
            <el-image
              v-if="imageOf(row)"
              class="product-image"
              :src="imageOf(row)"
              fit="cover"
              :preview-src-list="[imageOf(row)]"
            />
            <div v-else class="empty-image">无图</div>
          </template>
        </el-table-column>
        <el-table-column prop="product_name" label="商品名称" min-width="170" />
        <el-table-column prop="batch_no" label="批次编号" min-width="150" />
        <el-table-column label="AI 质检" min-width="220">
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
        <el-table-column label="库存 / 单价" width="130">
          <template #default="{ row }">
            <strong>{{ row.stock_quantity || 0 }} {{ row.unit || '斤' }}</strong>
            <p class="muted">{{ money(row.unit_price) }}</p>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="productStatusType(row.status)" size="small">
              {{ row.status_label || PRODUCT_STATUS[row.status as keyof typeof PRODUCT_STATUS] || row.status }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="浏览 / 订单" width="110">
          <template #default="{ row }">{{ row.view_count || 0 }} / {{ row.order_count || 0 }}</template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" min-width="150" />
        <el-table-column label="操作" width="210" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="$router.push(`/farmer/products/edit/${row.id}`)">编辑</el-button>
            <el-button v-if="row.status !== 'on_shelf'" link type="success" @click="onShelf(row)">上架</el-button>
            <el-button v-if="row.status === 'on_shelf'" link type="warning" @click="offShelf(row)">下架</el-button>
            <el-button link @click="$router.push({ path: '/farmer/orders', query: { product_id: row.id } })">订单</el-button>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!loading && filteredProducts.length === 0" description="暂无货源">
        <el-button type="primary" @click="$router.push('/farmer/products/create')">去上架商品</el-button>
      </el-empty>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { marketApi } from '@/api'
import { PRODUCT_STATUS, isHighRiskProduct, money, productStatusType } from '@/utils/business'
import { extractRecords, formatUrl, qualityTagType, riskTagType } from '@/utils/records'

const loading = ref(false)
const products = ref<any[]>([])
const filters = reactive({
  status: '',
  quality: '',
  maturity: '',
  size: '',
  risk: '',
  sort: 'created_at',
  keyword: ''
})

const filteredProducts = computed(() => {
  const keyword = filters.keyword.trim()
  return products.value
    .filter(item => {
      if (filters.status && item.status !== filters.status) return false
      if (filters.quality && !String(item.quality_grade || '').includes(filters.quality)) return false
      if (filters.maturity && !String(item.maturity || '').includes(filters.maturity)) return false
      if (filters.size && !String(item.size_grade || '').includes(filters.size)) return false
      if (filters.risk && !String(item.risk_level || '').includes(filters.risk)) return false
      if (keyword && !`${item.product_name || ''}${item.batch_no || ''}`.includes(keyword)) return false
      return true
    })
    .sort((a, b) => {
      if (filters.sort === 'stock_quantity') return Number(b.stock_quantity || 0) - Number(a.stock_quantity || 0)
      return String(b.created_at || '').localeCompare(String(a.created_at || ''))
    })
})

function imageOf(row: any) {
  return formatUrl(row.annotated_image_url || row.main_image_url || row.image_url)
}

async function loadProducts() {
  loading.value = true
  try {
    const res: any = await marketApi.getFarmerProducts()
    products.value = extractRecords(res)
  } catch {
    products.value = []
  } finally {
    loading.value = false
  }
}

async function onShelf(row: any) {
  if (isHighRiskProduct(row)) {
    await ElMessageBox.confirm('该货源存在高风险或劣果提示，确认人工复核后仍要上架吗？', '上架风险提示', {
      confirmButtonText: '确认上架',
      cancelButtonText: '取消',
      type: 'warning'
    })
  }
  await marketApi.onShelfProduct(row.id)
  ElMessage.success('商品已上架到货源市场')
  loadProducts()
}

async function offShelf(row: any) {
  await ElMessageBox.confirm('下架后商户端将不再展示该货源，确认下架？', '下架确认', {
    confirmButtonText: '确认下架',
    cancelButtonText: '取消',
    type: 'warning'
  })
  await marketApi.offShelfProduct(row.id)
  ElMessage.success('商品已下架')
  loadProducts()
}

onMounted(loadProducts)
</script>

<style scoped>
.role-page-header,
.tag-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.product-filter {
  flex-wrap: wrap;
}

.tag-row {
  justify-content: flex-start;
  flex-wrap: wrap;
  margin-bottom: 6px;
}

.product-image,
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
  color: var(--text-secondary);
  font-size: 13px;
  line-height: 1.6;
}
</style>
