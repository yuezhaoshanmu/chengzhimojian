<template>
  <div class="page-enter">
    <div class="page-header role-page-header">
      <div>
        <h2>货源市场</h2>
        <p>浏览农户已上架且未售罄的脐橙货源，按 AI 质检结果筛选并下单采购。</p>
      </div>
      <el-button :loading="loading" @click="loadProducts">
        <el-icon><Refresh /></el-icon>
        刷新市场
      </el-button>
    </div>

    <div class="filter-bar market-filter">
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
      <el-select v-model="filters.disease" placeholder="病虫害状态" clearable style="width: 150px">
        <el-option label="健康" value="健康" />
        <el-option label="疑似病害" value="疑似病害" />
        <el-option label="高风险" value="高风险" />
      </el-select>
      <el-select v-model="filters.risk" placeholder="风险等级" clearable style="width: 140px">
        <el-option label="低风险" value="低" />
        <el-option label="中风险" value="中" />
        <el-option label="高风险" value="高" />
      </el-select>
      <el-input-number v-model="filters.minPrice" :min="0" :precision="2" placeholder="最低价" style="width: 130px" />
      <el-input-number v-model="filters.maxPrice" :min="0" :precision="2" placeholder="最高价" style="width: 130px" />
      <el-input-number v-model="filters.minStock" :min="0" :precision="0" placeholder="最低库存" style="width: 130px" />
      <el-switch v-model="filters.hasReport" active-text="有 AI 报告" />
      <el-input v-model="filters.keyword" placeholder="商品 / 批次 / 农户 / 产地" clearable style="width: 280px" />
    </div>

    <div class="market-grid" v-loading="loading">
      <section v-for="item in filteredProducts" :key="item.id" class="page-card product-card">
        <el-image
          v-if="imageOf(item)"
          class="card-image"
          :src="imageOf(item)"
          fit="cover"
          :preview-src-list="[imageOf(item)]"
        />
        <div v-else class="card-image empty-image">无图</div>
        <div class="card-body">
          <div class="card-title">
            <strong>{{ item.product_name }}</strong>
            <span>{{ money(item.unit_price) }}/{{ item.unit || '斤' }}</span>
          </div>
          <p>{{ item.origin || '江西赣州' }} / {{ item.orchard_name || '示例果园' }}</p>
          <div class="tag-row">
            <el-tag :type="qualityTagType(item.quality_grade)" size="small">{{ item.quality_grade || '-' }}</el-tag>
            <el-tag size="small">{{ item.maturity || '-' }}</el-tag>
            <el-tag size="small">{{ item.size_grade || '-' }}</el-tag>
            <el-tag :type="riskTagType(item.risk_level)" size="small">{{ item.risk_level || '-' }}</el-tag>
          </div>
          <div class="card-meta">
            <span>库存 {{ item.stock_quantity || 0 }} {{ item.unit || '斤' }}</span>
            <span>批次 {{ item.batch_no || '-' }}</span>
          </div>
          <div class="card-actions">
            <el-button @click="$router.push(`/merchant/market/${item.id}`)">查看详情</el-button>
            <el-button type="primary" @click="$router.push(`/merchant/market/${item.id}`)">购买下单</el-button>
          </div>
        </div>
      </section>
    </div>
    <el-empty v-if="!loading && filteredProducts.length === 0" description="暂无符合条件的货源" />
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { marketApi } from '@/api'
import { money } from '@/utils/business'
import { extractRecords, formatUrl, qualityTagType, riskTagType } from '@/utils/records'

const loading = ref(false)
const products = ref<any[]>([])
const filters = reactive({
  quality: '',
  maturity: '',
  size: '',
  disease: '',
  risk: '',
  minPrice: undefined as number | undefined,
  maxPrice: undefined as number | undefined,
  minStock: undefined as number | undefined,
  hasReport: false,
  keyword: ''
})

const filteredProducts = computed(() => {
  const keyword = filters.keyword.trim()
  return products.value.filter(item => {
    const price = Number(item.unit_price || 0)
    const stock = Number(item.stock_quantity || 0)
    if (filters.quality && !String(item.quality_grade || '').includes(filters.quality)) return false
    if (filters.maturity && !String(item.maturity || '').includes(filters.maturity)) return false
    if (filters.size && !String(item.size_grade || '').includes(filters.size)) return false
    if (filters.disease && !String(item.disease_status || item.disease_type || '').includes(filters.disease)) return false
    if (filters.risk && !String(item.risk_level || '').includes(filters.risk)) return false
    if (filters.minPrice !== undefined && price < Number(filters.minPrice)) return false
    if (filters.maxPrice !== undefined && Number(filters.maxPrice) > 0 && price > Number(filters.maxPrice)) return false
    if (filters.minStock !== undefined && stock < Number(filters.minStock)) return false
    if (filters.hasReport && !item.ai_report_id) return false
    if (keyword && !`${item.product_name || ''}${item.batch_no || ''}${item.farmer_name || ''}${item.origin || ''}${item.orchard_name || ''}`.includes(keyword)) return false
    return true
  })
})

function imageOf(row: any) {
  return formatUrl(row.annotated_image_url || row.main_image_url || row.image_url)
}

async function loadProducts() {
  loading.value = true
  try {
    const res: any = await marketApi.getProducts()
    products.value = extractRecords(res)
  } catch {
    products.value = []
  } finally {
    loading.value = false
  }
}

onMounted(loadProducts)
</script>

<style scoped>
.role-page-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.market-filter {
  flex-wrap: wrap;
}

.market-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(280px, 1fr));
  gap: 16px;
}

.product-card {
  padding: 0;
  overflow: hidden;
}

.card-image {
  width: 100%;
  height: 190px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-secondary);
  background: rgba(10, 22, 40, 0.45);
}

.card-body {
  padding: 16px;
}

.card-title,
.card-meta,
.card-actions,
.tag-row {
  display: flex;
  align-items: center;
  gap: 10px;
}

.card-title,
.card-meta,
.card-actions {
  justify-content: space-between;
}

.card-title strong {
  color: var(--text-primary);
}

.card-title span {
  color: #f0b36b;
  font-weight: 700;
}

.card-body p,
.card-meta {
  color: var(--text-secondary);
}

.tag-row {
  flex-wrap: wrap;
  margin: 12px 0;
}

.card-actions {
  margin-top: 14px;
}
</style>
