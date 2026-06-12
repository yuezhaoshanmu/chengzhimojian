<template>
  <div class="page-enter">
    <div class="page-header role-page-header">
      <div>
        <h2>{{ isEdit ? '编辑货源' : '货源上架' }}</h2>
        <p>从有效 AI 检测历史中选择一条质检依据，生成可进入商户货源市场的脐橙商品。</p>
      </div>
      <div class="header-actions">
        <el-button @click="$router.push('/farmer/products')">返回我的货源</el-button>
        <el-button type="primary" :loading="saving" @click="submitForm">保存货源</el-button>
      </div>
    </div>

    <el-alert
      v-if="riskLocked"
      class="risk-alert"
      type="warning"
      show-icon
      :closable="false"
      title="当前 AI 质检结果存在上架风险"
      description="检测结果包含高风险、劣果或严重病害，系统不建议直接上架。可先保存草稿，完成复检或处理后再上架。"
    />

    <div class="form-layout">
      <section class="page-card ai-card">
        <div class="section-title">
          <span>选择 AI 检测报告</span>
          <el-button link type="primary" :loading="recordLoading" @click="loadRecords">刷新记录</el-button>
        </div>
        <el-select
          v-model="selectedRecordId"
          filterable
          clearable
          placeholder="选择有效检测记录作为商品质检依据"
          style="width: 100%"
          @change="fillFromRecord"
        >
          <el-option
            v-for="item in records"
            :key="item.id"
            :label="`#${item.id} ${item.createdAt} ${item.diagnosisType} / ${item.qualityGrade}`"
            :value="String(item.id)"
          />
        </el-select>

        <div v-if="selectedRecord" class="record-preview">
          <el-image class="record-image" :src="selectedRecord.imageUrl" fit="cover" :preview-src-list="[selectedRecord.imageUrl]" />
          <div class="record-meta">
            <strong>{{ selectedRecord.diagnosisType }}</strong>
            <p>{{ selectedRecord.advice }}</p>
            <div class="tag-row">
              <el-tag :type="qualityTagType(selectedRecord.qualityGrade)" size="small">{{ selectedRecord.qualityGrade }}</el-tag>
              <el-tag size="small">{{ selectedRecord.maturity }}</el-tag>
              <el-tag size="small">{{ selectedRecord.sizeGrade }}</el-tag>
              <el-tag :type="riskTagType(selectedRecord.riskLevel)" size="small">{{ selectedRecord.riskLevel }}</el-tag>
            </div>
          </div>
        </div>

        <el-empty v-if="!recordLoading && records.length === 0" description="暂无可用于上架的有效检测记录">
          <el-button type="primary" @click="$router.push('/farmer/detect')">先去 AI 检测</el-button>
        </el-empty>
      </section>

      <section class="page-card">
        <el-form ref="formRef" :model="form" :rules="rules" label-position="top">
          <div class="field-grid">
            <el-form-item label="商品名称" prop="product_name">
              <el-input v-model="form.product_name" placeholder="例：赣南脐橙优果批次" />
            </el-form-item>
            <el-form-item label="果品品类">
              <el-input v-model="form.category" disabled />
            </el-form-item>
            <el-form-item label="产地">
              <el-input v-model="form.origin" placeholder="例：江西赣州信丰" />
            </el-form-item>
            <el-form-item label="果园名称">
              <el-input v-model="form.orchard_name" placeholder="例：信丰示范果园" />
            </el-form-item>
            <el-form-item label="批次编号" prop="batch_no">
              <el-input v-model="form.batch_no" placeholder="例：BATCH202606120001" />
            </el-form-item>
            <el-form-item label="库存数量" prop="stock_quantity">
              <el-input-number v-model="form.stock_quantity" :min="0" :precision="0" style="width: 100%" />
            </el-form-item>
            <el-form-item label="单位">
              <el-select v-model="form.unit" style="width: 100%">
                <el-option label="斤" value="斤" />
                <el-option label="箱" value="箱" />
                <el-option label="公斤" value="公斤" />
              </el-select>
            </el-form-item>
            <el-form-item label="单价" prop="unit_price">
              <el-input-number v-model="form.unit_price" :min="0" :precision="2" style="width: 100%" />
            </el-form-item>
            <el-form-item label="预计发货时间">
              <el-date-picker
                v-model="form.expected_ship_time"
                type="datetime"
                value-format="YYYY-MM-DD HH:mm:ss"
                placeholder="选择发货时间"
                style="width: 100%"
              />
            </el-form-item>
            <el-form-item label="上架状态">
              <el-select v-model="form.status" style="width: 100%">
                <el-option label="草稿" value="draft" />
                <el-option label="已上架" value="on_shelf" :disabled="riskLocked" />
                <el-option label="已下架" value="off_shelf" />
              </el-select>
            </el-form-item>
            <el-form-item label="品质等级">
              <el-select v-model="form.quality_grade" style="width: 100%">
                <el-option label="优果" value="优果" />
                <el-option label="良果" value="良果" />
                <el-option label="次果" value="次果" />
                <el-option label="劣果" value="劣果" />
              </el-select>
            </el-form-item>
            <el-form-item label="成熟度">
              <el-select v-model="form.maturity" style="width: 100%">
                <el-option label="未成熟" value="未成熟" />
                <el-option label="转色期" value="转色期" />
                <el-option label="成熟" value="成熟" />
                <el-option label="过熟" value="过熟" />
              </el-select>
            </el-form-item>
            <el-form-item label="大小等级">
              <el-select v-model="form.size_grade" style="width: 100%">
                <el-option label="小果" value="小果" />
                <el-option label="中果" value="中果" />
                <el-option label="大果" value="大果" />
                <el-option label="特大果" value="特大果" />
              </el-select>
            </el-form-item>
            <el-form-item label="病虫害状态">
              <el-select v-model="form.disease_status" style="width: 100%">
                <el-option label="健康" value="健康" />
                <el-option label="疑似病害" value="疑似病害" />
                <el-option label="高风险" value="高风险" />
              </el-select>
            </el-form-item>
          </div>

          <el-form-item label="商品主图 URL">
            <el-input v-model="form.main_image_url" placeholder="优先使用 AI 标注图，也可填写已有图片地址" />
          </el-form-item>
          <el-form-item label="商品描述">
            <el-input v-model="form.description" type="textarea" :rows="4" placeholder="描述果品特点、采摘时间、包装规格等" />
          </el-form-item>

          <div class="ai-summary">
            <div>
              <span>AI 报告 ID</span>
              <strong>{{ form.ai_report_id || '未关联' }}</strong>
            </div>
            <div>
              <span>病虫害诊断</span>
              <strong>{{ form.disease_type || '-' }}</strong>
            </div>
            <div>
              <span>风险等级</span>
              <el-tag :type="riskTagType(form.risk_level)" size="small">{{ form.risk_level || '-' }}</el-tag>
            </div>
            <div>
              <span>是否推荐上架</span>
              <el-tag :type="form.recommend_on_shelf ? 'success' : 'warning'" size="small">
                {{ form.recommend_on_shelf ? '推荐' : '谨慎' }}
              </el-tag>
            </div>
          </div>
        </el-form>
      </section>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { detectionApi, marketApi } from '@/api'
import { unwrapApiData } from '@/utils/apiData'
import { isHighRiskProduct } from '@/utils/business'
import {
  extractRecords,
  isValidHistoryRecord,
  normalizeDetectionRecord,
  qualityTagType,
  riskTagType,
  type NormalizedDetectionRecord
} from '@/utils/records'

const route = useRoute()
const router = useRouter()
const productId = computed(() => String(route.params.id || ''))
const isEdit = computed(() => Boolean(productId.value))

const formRef = ref<any>()
const saving = ref(false)
const recordLoading = ref(false)
const selectedRecordId = ref('')
const records = ref<NormalizedDetectionRecord[]>([])

const form = reactive<any>({
  product_name: '',
  category: '赣南脐橙',
  origin: '江西赣州',
  orchard_name: '',
  batch_no: `BATCH${new Date().toISOString().slice(0, 10).replace(/-/g, '')}`,
  stock_quantity: 0,
  unit: '斤',
  unit_price: 0,
  expected_ship_time: '',
  main_image_url: '',
  description: '',
  quality_grade: '良果',
  maturity: '成熟',
  size_grade: '中果',
  disease_status: '健康',
  disease_type: '',
  risk_level: '低风险',
  confidence: 0,
  ai_report_id: '',
  annotated_image_url: '',
  recommend_on_shelf: true,
  status: 'draft',
  farmer_id: 'farmer_demo',
  farmer_name: '示例农户'
})

const rules = {
  product_name: [{ required: true, message: '请输入商品名称', trigger: 'blur' }],
  batch_no: [{ required: true, message: '请输入批次编号', trigger: 'blur' }],
  stock_quantity: [{ required: true, message: '请输入库存数量', trigger: 'change' }],
  unit_price: [{ required: true, message: '请输入单价', trigger: 'change' }]
}

const selectedRecord = computed(() => records.value.find(item => String(item.id) === selectedRecordId.value))
const riskLocked = computed(() => isHighRiskProduct(form))

async function loadRecords() {
  recordLoading.value = true
  try {
    const res: any = await detectionApi.getValidRecords({ limit: 60 })
    records.value = extractRecords(res)
      .filter(isValidHistoryRecord)
      .map(normalizeDetectionRecord)
  } catch {
    records.value = []
  } finally {
    recordLoading.value = false
  }
}

function normalizeQuality(value: string) {
  if (value.includes('优')) return '优果'
  if (value.includes('次')) return '次果'
  if (value.includes('劣')) return '劣果'
  return value && value !== '-' ? value : '良果'
}

function normalizeMaturity(value: string) {
  if (value.includes('未')) return '未成熟'
  if (value.includes('转')) return '转色期'
  if (value.includes('过')) return '过熟'
  return value && value !== '-' ? value : '成熟'
}

function normalizeSize(value: string) {
  if (value.includes('特')) return '特大果'
  if (value.includes('大')) return '大果'
  if (value.includes('小')) return '小果'
  return value && value !== '-' ? value : '中果'
}

function diseaseStatus(record: NormalizedDetectionRecord) {
  if (record.riskLevel.includes('高')) return '高风险'
  if (record.diagnosisType.includes('健康') || record.riskLevel.includes('低')) return '健康'
  return '疑似病害'
}

function fillFromRecord() {
  const record = selectedRecord.value
  if (!record) return
  form.ai_report_id = String(record.id)
  form.annotated_image_url = record.imageUrl
  form.main_image_url = form.main_image_url || record.imageUrl
  form.quality_grade = normalizeQuality(record.qualityGrade)
  form.maturity = normalizeMaturity(record.maturity)
  form.size_grade = normalizeSize(record.sizeGrade)
  form.disease_status = diseaseStatus(record)
  form.disease_type = record.diagnosisType
  form.risk_level = record.riskLevel && record.riskLevel !== '-' ? record.riskLevel : '低风险'
  form.confidence = record.confidence
  form.description = form.description || record.advice
  form.recommend_on_shelf = !isHighRiskProduct(form)
  if (isHighRiskProduct(form) && form.status === 'on_shelf') {
    form.status = 'draft'
  }
}

async function loadProduct() {
  if (!isEdit.value) return
  const res: any = await marketApi.getFarmerProducts()
  const product = extractRecords(res).find((item: any) => String(item.id) === productId.value)
  if (!product) {
    ElMessage.error('未找到该货源')
    router.push('/farmer/products')
    return
  }
  Object.assign(form, product)
  selectedRecordId.value = String(product.ai_report_id || '')
}

async function submitForm() {
  await formRef.value?.validate()
  if (!form.ai_report_id) {
    ElMessage.warning('上架商品必须关联一条有效 AI 检测报告')
    return
  }
  form.recommend_on_shelf = !isHighRiskProduct(form)
  if (isHighRiskProduct(form) && form.status === 'on_shelf') {
    form.status = 'draft'
    ElMessage.warning('高风险货源已自动保存为草稿，请复检处理后再上架')
  }
  saving.value = true
  try {
    const payload = { ...form }
    const res: any = isEdit.value
      ? await marketApi.updateFarmerProduct(productId.value, payload)
      : await marketApi.createFarmerProduct(payload)
    Object.assign(form, unwrapApiData(res) || {})
    ElMessage.success(isEdit.value ? '货源已更新' : '货源已保存')
    router.push('/farmer/products')
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  await loadRecords()
  await loadProduct()
})
</script>

<style scoped>
.role-page-header,
.header-actions,
.section-title,
.tag-row {
  display: flex;
  align-items: center;
  gap: 12px;
}

.role-page-header,
.section-title {
  justify-content: space-between;
}

.risk-alert {
  margin-bottom: 16px;
}

.form-layout {
  display: grid;
  grid-template-columns: 360px minmax(0, 1fr);
  gap: 16px;
}

.ai-card {
  align-self: start;
}

.section-title {
  margin-bottom: 14px;
  color: var(--text-primary);
  font-weight: 700;
}

.record-preview {
  margin-top: 16px;
  border: 1px solid var(--border-light);
  border-radius: 8px;
  overflow: hidden;
  background: rgba(10, 22, 40, 0.45);
}

.record-image {
  width: 100%;
  height: 210px;
  display: block;
}

.record-meta {
  padding: 14px;
}

.record-meta strong {
  color: var(--text-primary);
}

.record-meta p {
  color: var(--text-regular);
  line-height: 1.6;
}

.field-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  column-gap: 14px;
}

.ai-summary {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
  padding: 14px;
  border: 1px solid var(--border-light);
  border-radius: 8px;
  background: rgba(10, 22, 40, 0.35);
}

.ai-summary span {
  display: block;
  margin-bottom: 8px;
  color: var(--text-secondary);
  font-size: 13px;
}

.ai-summary strong {
  color: var(--text-primary);
}
</style>
