<template>
  <div class="review-page">
    <div class="page-header">
      <h2>内容审核中心</h2>
      <p>审核商家上架的商品信息</p>
    </div>

    <!-- 状态Tab切换 -->
    <el-tabs v-model="activeStatus" @tab-change="loadProducts">
      <el-tab-pane label="待审核" name="pending" />
      <el-tab-pane label="已通过" name="approved" />
      <el-tab-pane label="已驳回" name="rejected" />
    </el-tabs>

    <!-- 商品类型筛选 -->
    <div class="filter-bar">
      <el-select v-model="productType" placeholder="商品类型" clearable style="width: 140px" @change="loadProducts">
        <el-option label="货源" value="source" />
        <el-option label="商品" value="goods" />
      </el-select>
    </div>

    <!-- 卡片式展示 -->
    <div class="product-grid" v-loading="loading">
      <div class="product-card" v-for="item in products" :key="item.id">
        <div class="product-img">
          <el-image v-if="item.image" :src="item.image" fit="cover" style="width:100%;height:180px;border-radius:8px 8px 0 0"
            :preview-src-list="[item.image]" preview-teleported>
            <template #error>
              <div class="img-placeholder">
                <el-icon :size="36"><Picture /></el-icon>
                <span>图片加载失败</span>
              </div>
            </template>
          </el-image>
          <div v-else class="img-placeholder"><el-icon :size="36"><Picture /></el-icon><span>暂无图片</span></div>
        </div>
        <div class="product-info">
          <div class="product-name">{{ item.name }}</div>
          <div class="product-meta">
            <span class="product-grade">
              <el-tag :type="gradeTagType(item.grade)" size="small">{{ item.grade }}</el-tag>
            </span>
            <span class="product-price">¥{{ item.price }}/{{ item.unit }}</span>
          </div>
          <div class="product-user">所属用户：{{ item.user_name }}</div>
          <div class="product-time">提交时间：{{ item.created_at }}</div>
          <!-- 审核操作按钮 -->
          <div class="product-actions" v-if="activeStatus === 'pending'">
            <el-button type="success" size="small" @click="approveProduct(item)">通过</el-button>
            <el-button type="danger" size="small" @click="openRejectDialog(item)">驳回</el-button>
          </div>
          <!-- 已审核状态 -->
          <div class="product-status" v-else>
            <el-tag :type="activeStatus === 'approved' ? 'success' : 'danger'" size="small">
              {{ activeStatus === 'approved' ? '已通过' : '已驳回' }}
            </el-tag>
            <span v-if="item.review_note" class="review-note">原因：{{ item.review_note }}</span>
          </div>
        </div>
      </div>

      <el-empty v-if="!loading && products.length === 0" description="暂无数据" />
    </div>

    <!-- 分页 -->
    <div class="pagination-wrap">
      <el-pagination
        v-model:current-page="page"
        :page-size="12"
        :total="total"
        layout="total, prev, pager, next"
        @current-change="loadProducts"
      />
    </div>

    <!-- 驳回理由弹窗 -->
    <el-dialog v-model="rejectVisible" title="驳回理由" width="460px">
      <el-input v-model="rejectNote" type="textarea" :rows="4" placeholder="请输入驳回理由" />
      <template #footer>
        <el-button @click="rejectVisible = false">取消</el-button>
        <el-button type="danger" @click="rejectProduct">确认驳回</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { productApi } from '@/api'

const activeStatus = ref('pending')
const productType = ref('')
const loading = ref(false)
const products = ref<any[]>([])
const page = ref(1)
const total = ref(0)

const rejectVisible = ref(false)
const rejectNote = ref('')
const currentProduct = ref<any>(null)

function gradeTagType(grade: string) {
  const map: Record<string, string> = { '优等': 'success', '中等': 'primary', '次果': 'danger' }
  return map[grade] || 'info'
}

// 占位图URL
function getPlaceholderImage(name: string) {
  return `https://trae-api-cn.mchort.guru/api/ide/v1/text_to_image?prompt=orange%20fruit%20on%20tree&image_size=square`
}

// 加载商品列表
async function loadProducts() {
  loading.value = true
  try {
    const res: any = await productApi.getList({
      type: productType.value || undefined,
      status: activeStatus.value,
      page: page.value,
      pageSize: 12
    })
    if (res.code === 0) {
      const items = res.data.records || res.data.items || []
      // 对没有图片的商品使用占位图
      products.value = items.map((item: any) => ({
        ...item,
        image: item.image || getPlaceholderImage(item.name)
      }))
      total.value = res.data.total || 0
    }
  } catch {
    // API不可用时显示空状态，不使用硬编码假数据
    products.value = []
    total.value = 0
  } finally {
    loading.value = false
  }
}

// 通过审核
async function approveProduct(item: any) {
  try {
    const res: any = await productApi.review(item.id, { status: 'approved' })
    if (res.code === 0) {
      ElMessage.success('审核通过')
      loadProducts()
    }
  } catch {
    ElMessage.error('操作失败，请重试')
  }
}

// 打开驳回弹窗
function openRejectDialog(item: any) {
  currentProduct.value = item
  rejectNote.value = ''
  rejectVisible.value = true
}

// 确认驳回
async function rejectProduct() {
  if (!rejectNote.value.trim()) {
    ElMessage.warning('请输入驳回理由')
    return
  }
  try {
    const res: any = await productApi.review(currentProduct.value.id, {
      status: 'rejected',
      review_note: rejectNote.value
    })
    if (res.code === 0) {
      ElMessage.success('已驳回')
      rejectVisible.value = false
      loadProducts()
    }
  } catch {
    ElMessage.error('操作失败，请重试')
  }
}

onMounted(() => loadProducts())
</script>

<style scoped>
.review-page {
  animation: pageFadeIn 0.35s ease;
}
.product-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 16px;
  min-height: 200px;
}
.product-card {
  background: var(--bg-white);
  border-radius: 8px;
  box-shadow: 0 1px 4px rgba(0,0,0,0.2);
  border: 1px solid var(--border-light);
  overflow: hidden;
  transition: box-shadow 0.2s;
}
.product-card:hover {
  box-shadow: 0 4px 12px rgba(0,0,0,0.3);
  border-color: rgba(30, 90, 170, 0.25);
}
.img-placeholder {
  width: 100%;
  height: 180px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: var(--text-placeholder);
  gap: 8px;
  font-size: 13px;
}
.product-img {
  background: var(--bg-gray);
  height: 180px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-placeholder);
  font-size: 14px;
}
.product-info {
  padding: 16px;
}
.product-name {
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 8px;
}
.product-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}
.product-price {
  font-size: 16px;
  font-weight: 700;
  color: #FF8826;
}
.product-user,
.product-time {
  font-size: 12px;
  color: var(--text-secondary);
  margin-top: 4px;
}
.product-actions {
  margin-top: 12px;
  display: flex;
  gap: 8px;
}
.product-status {
  margin-top: 12px;
  display: flex;
  align-items: center;
  gap: 8px;
}
.review-note {
  font-size: 12px;
  color: var(--text-secondary);
}
</style>
