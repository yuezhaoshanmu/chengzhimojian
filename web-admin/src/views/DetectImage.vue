<template>
  <div class="detect-image">
    <div class="page-header">
      <h2>图片 AI 检测</h2>
      <p>上传图片或调用本地摄像头，完成病虫害、品质、成熟度和大小分级综合分析</p>
    </div>

    <div class="main-layout">
      <div class="left-panel">
        <el-tabs v-model="sourceTab" type="border-card">
          <el-tab-pane label="本地上传" name="upload">
            <div class="control-block">
              <div class="control-label">检测模式</div>
              <el-radio-group v-model="detectMode" size="small">
                <el-radio-button v-for="item in modeOptions" :key="item.value" :label="item.value">
                  {{ item.label }}
                </el-radio-button>
              </el-radio-group>
            </div>

            <div class="control-row">
              <el-input v-model="orchardId" clearable placeholder="果园 ID（可选）" />
            </div>

            <el-upload
              class="image-uploader"
              drag
              accept="image/*"
              :auto-upload="false"
              :limit="1"
              :file-list="uploadFileList"
              :on-change="handleFileChange"
              :on-remove="handleFileRemove"
              :on-exceed="handleExceed"
            >
              <el-icon :size="42" color="#6B8299"><Upload /></el-icon>
              <div class="upload-title">拖拽或点击选择检测图片</div>
              <template #tip>
                <div class="upload-tip">支持 JPG/PNG/WebP，后端限制 16MB</div>
              </template>
            </el-upload>

            <div v-if="localPreviewUrl" class="local-preview">
              <img :src="localPreviewUrl" alt="preview" />
            </div>

            <el-button
              type="primary"
              class="full-button"
              :loading="detecting"
              :disabled="!selectedFile"
              @click="startUploadDetect"
            >
              <el-icon><Search /></el-icon>
              开始检测
            </el-button>
          </el-tab-pane>

          <el-tab-pane label="摄像头拍照" name="camera">
            <el-alert
              title="摄像头需要在 localhost 或 HTTPS 环境下使用"
              type="info"
              show-icon
              :closable="false"
              class="camera-alert"
            />
            <div class="camera-stage">
              <video ref="videoRef" class="camera-video" autoplay muted playsinline />
              <div v-if="!cameraActive" class="camera-empty">
                <el-icon :size="44"><VideoCamera /></el-icon>
                <span>摄像头未开启</span>
              </div>
              <canvas ref="captureCanvasRef" class="hidden-canvas" />
            </div>
            <div class="camera-actions">
              <el-button type="primary" :disabled="cameraActive" @click="openCamera">
                <el-icon><VideoCamera /></el-icon>
                打开摄像头
              </el-button>
              <el-button type="success" :disabled="!cameraActive" :loading="detecting" @click="captureAndDetect">
                <el-icon><Camera /></el-icon>
                拍照检测
              </el-button>
              <el-button :disabled="!cameraActive" @click="closeCamera">
                <el-icon><Close /></el-icon>
                关闭摄像头
              </el-button>
            </div>
          </el-tab-pane>

          <el-tab-pane label="实时动态识别" name="realtime_camera">
            <el-alert
              :title="realtimeStatusText"
              :type="realtimeStatusType"
              show-icon
              :closable="false"
              class="camera-alert"
            />
            
            <div class="control-block">
              <div class="control-label">识别目标</div>
              <el-radio-group v-model="realtimeTargetType" size="small">
                <el-radio-button label="auto">自动识别</el-radio-button>
                <el-radio-button label="fruit">只识果实</el-radio-button>
                <el-radio-button label="leaf">只识叶片</el-radio-button>
              </el-radio-group>
            </div>

            <div class="control-block">
              <div class="control-label">置信度阈值 ({{ Math.round(confidenceThreshold * 100) }}%)</div>
              <el-slider v-model="confidenceThreshold" :min="0.3" :max="0.95" :step="0.05" />
            </div>

            <div class="control-row-grid">
              <div class="control-block">
                <div class="control-label">目标识别数量 (上限)</div>
                <el-input-number v-model="targetCount" :min="1" :max="100" size="small" style="width: 100%" />
              </div>
              <div class="control-block val-display-block">
                <div class="control-label">当前进度</div>
                <div class="count-display-val">
                  已识别 <span class="highlight">{{ completedCount }}</span> / 规定 {{ targetCount }} 张
                </div>
              </div>
            </div>

            <div class="camera-stage">
              <video ref="realtimeVideoRef" class="camera-video" autoplay muted playsinline />
              <div v-if="!realtimeActive" class="camera-empty">
                <el-icon :size="44"><VideoCamera /></el-icon>
                <span>摄像头已关闭</span>
              </div>
              <div v-else-if="realtimeActive && !realtimeDetecting" class="camera-overlay-status">
                <span>识别停止：摄像头与定时器已关闭</span>
              </div>
              <div v-else-if="realtimeActive && realtimeDetecting" class="camera-overlay-status">
                <span>{{ realtimeStatusText }}</span>
              </div>
              <canvas ref="realtimeCanvasRef" class="hidden-canvas" />
            </div>

            <div class="camera-actions">
              <el-button type="primary" :disabled="realtimeDetecting" @click="startRealtime">
                <el-icon><VideoPlay /></el-icon>
                开始实时识别
              </el-button>
              <el-button type="danger" :disabled="!realtimeDetecting" @click="stopRealtime">
                <el-icon><VideoPause /></el-icon>
                停止实时识别
              </el-button>
              <el-button type="success" :disabled="!realtimeActive || realtimeDetecting" @click="captureAndAnalyzeRealtimeFrame">
                <el-icon><Camera /></el-icon>
                手动捕获一次
              </el-button>
              <el-button type="warning" @click="clearCurrentResult">
                <el-icon><Delete /></el-icon>
                清空当前结果
              </el-button>
              <el-button type="info" @click="viewHistoryRecords">
                <el-icon><Document /></el-icon>
                查看检测记录
              </el-button>
            </div>


            <div v-if="realtimeActive && realtimeDetecting" class="realtime-status-info">
              <div class="status-row">
                <span>单帧处理耗时:</span>
                <span class="status-val">{{ fpsVal ? `${fpsVal}ms` : '计算中...' }}</span>
              </div>
              <div v-if="stableResult" class="status-row alert-row stable">
                <el-icon><Check /></el-icon>
                <span>稳定识别结果: {{ stableResult }}</span>
              </div>
              <div v-if="lowConfidenceAlert" class="status-row alert-row warning">
                <el-icon><Warning /></el-icon>
                <span>置信度较低，请调整光线或拍摄角度</span>
              </div>
            </div>

            <div v-if="realtimeActive && realtimeDetecting && currentRealtimeResult" class="realtime-live-result">
              <div class="result-label">当前帧诊断:</div>
              <div class="result-main">
                <span class="result-title">{{ currentRealtimeResult.label_zh }}</span>
                <el-tag :type="riskTagType(currentRealtimeResult.risk_level)" size="small">
                  {{ riskText(currentRealtimeResult.risk_level) }}
                </el-tag>
              </div>
              <div class="progress-box">
                <span class="pct">{{ Math.round(currentRealtimeResult.confidence * 100) }}% 置信度</span>
                <el-progress :percentage="Math.round(currentRealtimeResult.confidence * 100)" :status="currentRealtimeResult.confidence >= confidenceThreshold ? 'success' : 'warning'" :show-text="false" />
              </div>
            </div>

            <div v-if="realtimeActive && realtimeDetecting && currentRealtimeTopk.length > 0" class="realtime-topk-box">
              <div class="topk-title">Top 3 候选结果</div>
              <div v-for="(item, idx) in currentRealtimeTopk" :key="idx" class="topk-item">
                <span class="rank">#{{ idx + 1 }}</span>
                <span class="label">{{ item.label_zh }}</span>
                <span class="conf">{{ Math.round(item.confidence * 100) }}%</span>
              </div>
            </div>

            <div v-if="realtimeHistory.length > 0" class="realtime-local-history">
              <div class="history-title">最近 10 次识别历史</div>
              <div class="history-list-box">
                <div v-for="(h, idx) in realtimeHistory" :key="idx" class="history-list-item" :class="h.risk">
                  <span class="time">{{ h.time }}</span>
                  <span class="result">{{ h.result }}</span>
                  <span class="conf">{{ Math.round(h.conf * 100) }}%</span>
                  <span class="risk-badge" :class="h.risk">{{ h.risk === 'high' ? '高' : (h.risk === 'medium' ? '中' : '低') }}</span>
                </div>
              </div>
            </div>
          </el-tab-pane>

          <el-tab-pane label="历史记录" name="history">
            <div class="history-toolbar">
              <el-button size="small" @click="loadDetectRecords" :loading="historyLoading">
                <el-icon><Refresh /></el-icon>
                刷新记录
              </el-button>
            </div>
            <div class="archive-list" v-loading="historyLoading">
              <div
                v-for="item in detectResults"
                :key="item.id"
                class="archive-item"
                :class="{ active: currentResult?.id === item.id }"
                @click="showHistoryResult(item)"
              >
                <img v-if="item.thumbUrl" :src="item.thumbUrl" alt="" class="archive-thumb-img" />
                <div v-else class="archive-thumb">
                  <el-icon :size="22"><Picture /></el-icon>
                </div>
                <div class="archive-info">
                  <div class="archive-name">{{ item.name }}</div>
                  <div class="archive-meta">{{ modeLabel(item.mode) }} · {{ item.detectTime || '-' }}</div>
                </div>
              </div>
              <el-empty v-if="!historyLoading && detectResults.length === 0" description="暂无检测记录" :image-size="80" />
            </div>
          </el-tab-pane>
        </el-tabs>
      </div>

      <div class="right-panel">
        <div class="result-header">
          <span class="result-title">检测结果</span>
          <el-button size="small" type="primary" :disabled="detectResults.length === 0" @click="exportReport">
            <el-icon><Download /></el-icon>
            导出报告
          </el-button>
        </div>

        <div v-if="currentResult" class="result-grid">
          <div class="image-panel">
            <div class="panel-title">原图</div>
            <div class="image-frame">
              <img v-if="currentResult.originalUrl" :src="currentResult.originalUrl" alt="原图" />
              <el-empty v-else description="无原图" :image-size="80" />
            </div>
          </div>
          <div class="image-panel">
            <div class="panel-title">AI 标注图</div>
            <div class="image-frame annotated">
              <img v-if="currentResult.annotatedUrl" :src="currentResult.annotatedUrl" alt="标注图" />
              <img v-else-if="fallbackAnnotatedUrl" :src="fallbackAnnotatedUrl" alt="前端标注图" />
              <el-empty v-else description="暂无标注图" :image-size="80" />
            </div>
          </div>
        </div>

        <div v-else class="empty-result">
          <el-icon :size="52"><Picture /></el-icon>
          <span>请选择图片或打开摄像头拍照检测</span>
        </div>

        <div v-if="currentResult" class="summary-section">
          <div class="summary-main">
            <div class="summary-title">{{ currentResult.summary.main_result || '检测完成' }}</div>
            <el-tag :type="riskTagType(currentResult.summary.risk_level)" size="large">
              {{ riskText(currentResult.summary.risk_level) }}
            </el-tag>
          </div>

          <div class="reliability-alert" :class="reliabilityClass(currentResult)">
            <div class="reliability-header">
              <span class="reliability-label">可靠性评级：</span>
              <el-tag :type="reliabilityTagType(currentResult)" effect="dark" size="small">
                {{ reliabilityText(currentResult) }}
              </el-tag>
            </div>
            <div class="reliability-note">
              <strong>说明：</strong>{{ currentResult.model_note || '使用检测模型推理' }}
            </div>
            <div v-if="currentResult.train_status" class="model-status-details">
              <span class="status-title">模型状态：</span>
              <span class="status-tags">
                <span class="status-tag" :class="statusTagClass(currentResult.train_status.pest_yolo)">病害YOLO: {{ statusTagText(currentResult.train_status.pest_yolo) }}</span>
                <span class="status-tag" :class="statusTagClass(currentResult.train_status.pest_cls)">病害分类: {{ statusTagText(currentResult.train_status.pest_cls) }}</span>
                <span class="status-tag" :class="statusTagClass(currentResult.train_status.quality)">品质分类: {{ statusTagText(currentResult.train_status.quality) }}</span>
                <span class="status-tag" :class="statusTagClass(currentResult.train_status.ripeness)">成熟度: {{ statusTagText(currentResult.train_status.ripeness) }}</span>
                <span class="status-tag" :class="statusTagClass(currentResult.train_status.size)">大小: {{ statusTagText(currentResult.train_status.size) }}</span>
              </span>
            </div>
          </div>

          <div class="summary-cards">
            <div v-for="item in summaryItems" :key="item.label" class="summary-card">
              <div class="summary-card-label">{{ item.label }}</div>
              <div class="summary-card-value">{{ item.value }}</div>
            </div>
          </div>
        </div>

        <div v-if="currentResult" class="detail-grid">
          <div class="chart-box">
            <div class="chart-title">真实标注框列表 (Detections)</div>
            <el-table :data="currentResult.detections" size="small" max-height="260">
              <el-table-column prop="type" label="类型" width="90">
                <template #default="{ row }">{{ row.type === 'fruit' ? '果实' : '叶片' }}</template>
              </el-table-column>
              <el-table-column prop="label" label="类别" min-width="120">
                <template #default="{ row }">{{ labelText(row.label, row.label_zh) }}</template>
              </el-table-column>
              <el-table-column prop="confidence" label="置信度" width="90">
                <template #default="{ row }">{{ percent(row.confidence) }}</template>
              </el-table-column>
              <el-table-column prop="bbox" label="真实坐标 (bbox)" min-width="180">
                <template #default="{ row }">{{ bboxText(row.bbox) }}</template>
              </el-table-column>
            </el-table>
          </div>

          <div class="chart-box">
            <div class="chart-title">处置建议</div>
            <div class="advice-list">
              <div v-for="(item, index) in currentResult.advice" :key="index" class="advice-item">
                {{ item }}
              </div>
              <el-empty v-if="currentResult.advice.length === 0" description="暂无建议" :image-size="80" />
            </div>
          </div>
        </div>
      </div>
    </div>

    <div class="bottom-table">
      <div class="chart-box">
        <div class="table-title-row">
          <div class="chart-title">检测历史</div>
          <el-button size="small" @click="loadDetectRecords" :loading="historyLoading">
            <el-icon><Refresh /></el-icon>
            刷新
          </el-button>
        </div>
        <el-table :data="detectResults" stripe style="width:100%" max-height="320" @row-click="showHistoryResult">
          <el-table-column label="图片" width="92">
            <template #default="{ row }">
              <img v-if="row.thumbUrl" :src="row.thumbUrl" class="table-thumb" alt="" />
              <div v-else class="table-thumb empty-thumb"><el-icon><Picture /></el-icon></div>
            </template>
          </el-table-column>
          <el-table-column prop="name" label="名称" min-width="160" />
          <el-table-column prop="mode" label="模式" width="110">
            <template #default="{ row }">{{ modeLabel(row.mode) }}</template>
          </el-table-column>
          <el-table-column label="结果" min-width="220">
            <template #default="{ row }">{{ row.summary.main_result || '-' }}</template>
          </el-table-column>
          <el-table-column label="置信度" width="100">
            <template #default="{ row }">{{ percent(row.summary.confidence) }}</template>
          </el-table-column>
          <el-table-column prop="detectTime" label="时间" width="170" />
        </el-table>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import type { UploadFile, UploadFiles } from 'element-plus'
import { Camera, Close, Download, Picture, Refresh, Search, Upload, VideoCamera, VideoPlay, VideoPause, Check, Warning, Delete, Document } from '@element-plus/icons-vue'
import { detectionApi, orangeDateApi } from '@/api'

type Mode = 'all' | 'pest' | 'quality' | 'ripeness' | 'size'

interface DetectionBox {
  type?: string
  task?: string
  label: string
  label_zh?: string
  confidence?: number
  bbox?: number[]
  color?: string
  mask?: any
}

interface Summary {
  main_result?: string
  risk_level?: string
  quality_grade?: string
  quality_grade_zh?: string
  quality_score?: number
  pest_type?: string
  pest_type_zh?: string
  ripeness?: string
  ripeness_zh?: string
  size_grade?: string
  size_grade_zh?: string
  confidence?: number
  health_score?: number
}

interface DetectionView {
  id: number | string
  name: string
  mode: Mode
  originalUrl: string
  annotatedUrl: string
  thumbUrl: string
  summary: Summary
  detections: DetectionBox[]
  advice: string[]
  detectTime: string
  rawResult?: any
  model_loaded?: Record<string, boolean>
  train_status?: Record<string, string>
  annotation_reliability?: string
  model_note?: string
  object_type?: string
  diagnosis?: any
}

const sourceTab = ref<'upload' | 'camera' | 'realtime_camera' | 'history'>('upload')
const detectMode = ref<Mode>('all')
const orchardId = ref('')
const uploadFileList = ref<UploadFile[]>([])
const selectedFile = ref<File | null>(null)
const localPreviewUrl = ref('')
const fallbackAnnotatedUrl = ref('')
const detecting = ref(false)
const historyLoading = ref(false)
const detectResults = ref<DetectionView[]>([])
const currentResult = ref<DetectionView | null>(null)
const videoRef = ref<HTMLVideoElement>()
const captureCanvasRef = ref<HTMLCanvasElement>()
const cameraActive = ref(false)
let mediaStream: MediaStream | null = null

// 实时动态识别状态
const realtimeVideoRef = ref<HTMLVideoElement>()
const realtimeCanvasRef = ref<HTMLCanvasElement>()
const realtimeActive = ref(false)
const realtimeDetecting = ref(false)
const realtimePaused = ref(false)
const isAnalyzingFrame = ref(false)
const confidenceThreshold = ref(0.6)
const realtimeTargetType = ref<'auto' | 'fruit' | 'leaf'>('auto')
const realtimeHistory = ref<Array<{ time: string, result: string, conf: number, risk: string }>>([])
const stableResult = ref('')
const lowConfidenceAlert = ref(false)
const fpsVal = ref<number | null>(null)
const currentRealtimeResult = ref<any>(null)
const currentRealtimeTopk = ref<any[]>([])
const modelError = ref(false)
const duplicateSaved = ref(false)
const newSaved = ref(false)

// 策略设置
const CAPTURE_INTERVAL = 3000
const MIN_SAVE_INTERVAL = 8000
const RECENT_COMPARE_COUNT = 5
const captureStrategy = ref<'interval' | 'change_detection'>('interval')
const frameIntervalMs = ref<number>(CAPTURE_INTERVAL)
const targetCount = ref<number>(10)
const completedCount = ref<number>(0)

// 页面变化捕获控制状态
const isCooldown = ref(false)
const cooldownRemaining = ref(0)
const isWaitingStable = ref(false)

let realtimeStream: MediaStream | null = null
let realtimeDispatcherTimer: any = null
let consecutivePredictions: string[] = []
let lastCaptureTime = 0
let lastChangeTime = 0
let cooldownStartTime = 0

// 画面变化比较用帧数据缓存
let lastFrameGrays: Uint8Array | null = null

const modeOptions = [
  { value: 'all', label: '综合检测' },
  { value: 'pest', label: '病虫害' },
  { value: 'quality', label: '品质' },
  { value: 'ripeness', label: '成熟度' },
  { value: 'size', label: '大小' }
] as const

const realtimeStatusText = computed(() => {
  if (realtimeDetecting.value) {
    if (modelError.value) return '模型异常：请检查后端模型加载状态'
    if (duplicateSaved.value) return '重复画面：已自动去重，未重复保存'
    if (newSaved.value) return '检测完成：已保存新结果'
    return `实时识别中：每 ${CAPTURE_INTERVAL / 1000} 秒捕获，${MIN_SAVE_INTERVAL / 1000} 秒防抖，对比最近 ${RECENT_COMPARE_COUNT} 条记录`
  }
  return '识别停止：摄像头与定时器已关闭'
})

const realtimeStatusType = computed(() => {
  if (realtimeDetecting.value) {
    if (modelError.value) return 'error'
    if (duplicateSaved.value) return 'warning'
    if (newSaved.value) return 'success'
    return 'info'
  }
  return 'info'
})

const summaryItems = computed(() => {
  const diag = currentResult.value?.diagnosis
  const objType = currentResult.value?.object_type
  
  const items = []
  
  // 1. 识别对象
  let objText = '未识别'
  if (objType === 'orange') objText = '橙子'
  else if (objType === 'leaf') objText = '叶片'
  items.push({ label: '识别对象', value: objText })
  
  if (diag) {
    items.push({ label: '病虫害诊断类型', value: diag.disease_type || '-' })
    items.push({ label: '主要病害类别', value: diag.disease_type && diag.disease_type !== '健康' ? diag.disease_type : '未发现明显病害' })
    items.push({ label: '病害检测数量', value: diag.disease_count !== undefined ? `${diag.disease_count}` : '-' })
    items.push({ label: '置信度', value: percent(diag.confidence) })
    items.push({ label: '品质等级', value: diag.quality_grade || '-' })
    items.push({ label: '成熟度', value: diag.maturity || '-' })
    items.push({ label: '大小等级', value: diag.size_grade || '-' })
    items.push({ label: '风险等级', value: diag.risk_level || '-' })
  } else {
    // 兜底旧数据展示
    const summary = currentResult.value?.summary || {}
    items.push({ label: '病虫害诊断类型', value: summary.pest_type_zh || summary.pest_type || '-' })
    items.push({ label: '主要病害类别', value: summary.pest_type_zh || summary.pest_type || '未发现明显病害' })
    items.push({ label: '置信度', value: percent(summary.confidence) })
    items.push({ label: '品质等级', value: summary.quality_grade_zh || summary.quality_grade || '-' })
    items.push({ label: '成熟度', value: summary.ripeness_zh || summary.ripeness || '-' })
    items.push({ label: '大小等级', value: summary.size_grade_zh || summary.size_grade || '-' })
    items.push({ label: '综合置信度', value: percent(summary.confidence) })
  }
  
  return items
})


const realtimeStatusDisplay = computed(() => {
  if (!realtimeActive.value) return '摄像头已关闭'
  if (!realtimeDetecting.value) return '实时识别未启动'
  if (realtimePaused.value) return '已暂停识别'
  if (isAnalyzingFrame.value) return '正在识别中...'
  if (isCooldown.value) return `冷却中 (剩余 ${cooldownRemaining.value}s)`
  if (captureStrategy.value === 'change_detection') {
    if (isWaitingStable.value) return '检测到变动，等待稳定...'
    return '运行中(监听翻页)'
  }
  return '运行中(定时捕获)'
})

function formatUrl(path?: string) {
  if (!path) return ''
  if (/^(https?:|blob:|data:)/.test(path)) return path
  return path.startsWith('/') ? path : `/${path}`
}

function isValidHistoryRecord(record: any) {
  if (!record) return false
  const raw = record.rawResult || record.raw_result || record.raw_result_json || {}
  const success = record.success ?? raw.success
  const status = record.status ?? raw.status
  const hasTarget = record.has_target ?? raw.has_target
  const shouldSave = record.should_save ?? raw.should_save
  const detections = record.detections || raw.detections || []
  const objectType = record.object_type || raw.object_type
  const diagnosis = record.diagnosis || raw.diagnosis

  if (success === false) return false
  if (status === 'no_target') return false
  if (hasTarget === false) return false
  if (shouldSave === false) return false
  if (!Array.isArray(detections) || detections.length === 0) return false
  if (objectType === 'unknown' || objectType === 'unidentified') return false
  if (!diagnosis) return false

  const msg = record.message || raw.message || ''
  const disease = diagnosis?.disease_type || ''
  if (msg.includes('未检测到目标') || disease.includes('未检测到目标')) return false
  if (msg.includes('请调整光线') || msg.includes('请调整距离') || msg.includes('请调整角度') || msg.includes('请调整')) return false

  const imageUrl =
    record.annotatedUrl ||
    record.annotated_image_url ||
    raw.annotated_image_url ||
    raw.result_image_url ||
    raw.output_image_url ||
    record.originalUrl ||
    raw.original_image_url ||
    record.image_url ||
    raw.image_url

  return Boolean(imageUrl)
}

function revokePreview() {
  if (localPreviewUrl.value && localPreviewUrl.value.startsWith('blob:')) {
    URL.revokeObjectURL(localPreviewUrl.value)
  }
  localPreviewUrl.value = ''
}

function handleFileChange(file: UploadFile, files: UploadFiles) {
  uploadFileList.value = files.slice(-1)
  selectedFile.value = file.raw instanceof File ? file.raw : null
  revokePreview()
  if (selectedFile.value) {
    localPreviewUrl.value = URL.createObjectURL(selectedFile.value)
  }
}

function handleFileRemove() {
  selectedFile.value = null
  uploadFileList.value = []
  revokePreview()
}

function handleExceed(files: File[]) {
  const file = files[0]
  uploadFileList.value = [{ name: file.name, raw: file } as UploadFile]
  selectedFile.value = file
  revokePreview()
  localPreviewUrl.value = URL.createObjectURL(file)
}

async function startUploadDetect() {
  if (!selectedFile.value) {
    ElMessage.warning('请先选择图片')
    return
  }
  await runDetection(selectedFile.value, selectedFile.value.name, localPreviewUrl.value)
}

async function runDetection(file: File, name: string, previewUrl = '') {
  detecting.value = true
  fallbackAnnotatedUrl.value = ''
  try {
    const formData = new FormData()
    formData.append('image', file)
    formData.append('mode', detectMode.value)
    formData.append('target_type', 'auto')
    formData.append('realtime', 'false')
    if (orchardId.value.trim()) {
      formData.append('orchard_id', orchardId.value.trim())
    }

    const res: any = await orangeDateApi.analyzeImage(formData)
    if (res.code !== 0) {
      throw new Error(res.message || res.msg || '检测失败')
    }
    const view = toViewResult(res.data, name, previewUrl)
    detectResults.value = [view, ...detectResults.value.filter(item => item.id !== view.id)]
    await setCurrentResult(view)
    ElMessage.success('检测完成')
    loadDetectRecords()
  } catch (err: any) {
    ElMessage.error(err?.message || '检测失败，请确认后端服务已启动')
  } finally {
    detecting.value = false
  }
}

async function openCamera() {
  if (!navigator.mediaDevices?.getUserMedia) {
    ElMessage.error('当前浏览器不支持摄像头 API')
    return
  }
  try {
    mediaStream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } })
    if (videoRef.value) {
      videoRef.value.srcObject = mediaStream
      await videoRef.value.play()
    }
    cameraActive.value = true
  } catch (err) {
    ElMessage.error('摄像头打开失败，请检查权限或安全连接限制')
  }
}

async function captureAndDetect() {
  const video = videoRef.value
  const canvas = captureCanvasRef.value
  if (!video || !canvas || !cameraActive.value) {
    ElMessage.warning('请先打开摄像头')
    return
  }
  const width = video.videoWidth || 1280
  const height = video.videoHeight || 720
  canvas.width = width
  canvas.height = height
  const ctx = canvas.getContext('2d')
  if (!ctx) return
  ctx.drawImage(video, 0, 0, width, height)
  const blob = await new Promise<Blob | null>(resolve => canvas.toBlob(resolve, 'image/jpeg', 0.92))
  if (!blob) {
    ElMessage.error('拍照失败')
    return
  }
  const file = new File([blob], `camera_${Date.now()}.jpg`, { type: 'image/jpeg' })
  revokePreview()
  localPreviewUrl.value = URL.createObjectURL(file)
  await runDetection(file, file.name, localPreviewUrl.value)
}

function closeCamera() {
  mediaStream?.getTracks().forEach(track => track.stop())
  mediaStream = null
  cameraActive.value = false
  if (videoRef.value) {
    videoRef.value.srcObject = null
  }
}

async function loadDetectRecords() {
  historyLoading.value = true
  try {
    const res: any = await detectionApi.getDetectionRecords({ type: 'all', page: 1, pageSize: 20 })
    if (res.code === 0) {
      const records = res.data?.records || []
      detectResults.value = records
        .map(toHistoryView)
        .filter(isValidHistoryRecord)
      if (!currentResult.value && detectResults.value.length > 0) {
        await setCurrentResult(detectResults.value[0])
      }
    }
  } catch {
    detectResults.value = []
  } finally {
    historyLoading.value = false
  }
}

async function showHistoryResult(row: DetectionView) {
  if (row.rawResult) {
    await setCurrentResult(row)
    return
  }
  try {
    const res: any = await detectionApi.getDetectionRecordDetail(Number(row.id), { type: 'all' })
    if (res.code === 0) {
      await setCurrentResult(toHistoryView(res.data))
    }
  } catch {
    await setCurrentResult(row)
  }
}

async function setCurrentResult(result: DetectionView) {
  currentResult.value = result
  fallbackAnnotatedUrl.value = ''
  await nextTick()
  if (!result.annotatedUrl && result.originalUrl && result.detections.some(item => item.bbox?.length === 4)) {
    fallbackAnnotatedUrl.value = await drawFallbackAnnotations(result)
  }
}

function toViewResult(data: any, fallbackName = 'image.jpg', fallbackOriginal = ''): DetectionView {
  const summary = data?.summary || data?.raw_result?.summary || data?.prediction || {}
  const detections = data?.detections || data?.raw_result?.detections || []
  const rawId = data?.id || data?.record_id || Date.now()
  const originalUrl = formatUrl(data?.original_image_url || data?.image_url || data?.image || data?.image_path || fallbackOriginal)
  const annotatedUrl = formatUrl(data?.annotated_image_url || data?.result_image_url || data?.output_image_url || data?.raw_result?.annotated_image_url)
  
  const object_type = data?.object_type || data?.raw_result?.object_type || (detections.some((d: any) => d.type === 'leaf') ? 'leaf' : 'orange')
  const diagnosis = data?.diagnosis || data?.raw_result?.diagnosis || {
    disease_type: summary.pest_type_zh || summary.pest_type || '健康',
    disease_count: detections.length || 0,
    quality_grade: summary.quality_grade || '不适用',
    maturity: summary.ripeness_zh || summary.ripeness || '成熟',
    size_grade: summary.size_grade || '不适用',
    risk_level: summary.risk_level || '低风险',
    confidence: summary.confidence || 0.0,
    suggestion: data?.advice?.[0] || '无建议'
  }

  const modelStatus = data?.model_status || data?.raw_result?.model_status || {}
  const train_status = {
    pest_yolo: modelStatus.disease_yolo || 'not_loaded',
    pest_cls: modelStatus.disease_classifier || 'not_loaded',
    quality: modelStatus.quality_classifier || 'not_loaded',
    ripeness: modelStatus.maturity_classifier || 'not_loaded',
    size: modelStatus.size_estimator || 'not_loaded'
  }

  return {
    id: rawId,
    name: fallbackName || `record_${rawId}`,
    mode: (data?.mode || summary?.mode || detectMode.value || 'all') as Mode,
    originalUrl,
    annotatedUrl,
    thumbUrl: annotatedUrl || originalUrl,
    summary: {
      ...summary,
      health_score: data?.prediction?.health_score !== undefined ? data.prediction.health_score : summary.health_score
    },
    detections,
    advice: data?.advice || data?.raw_result?.advice || (diagnosis?.suggestion ? [diagnosis.suggestion] : []),
    detectTime: data?.created_at || new Date().toLocaleString('zh-CN'),
    rawResult: data,
    model_loaded: data?.model_loaded || data?.raw_result?.model_loaded,
    train_status,
    annotation_reliability: data?.annotation_reliability || data?.raw_result?.annotation_reliability,
    model_note: data?.model_note || data?.raw_result?.model_note,
    object_type,
    diagnosis
  }
}

function toHistoryView(item: any): DetectionView {
  const raw = item.raw_result || item.raw_result_json || {}
  const summary = raw.summary || {
    main_result: item.disease_type || item.pest_type || item.quality_grade || '检测完成',
    risk_level: item.is_anomalous ? 'medium' : 'low',
    confidence: item.confidence,
    pest_type: item.pest_type,
    quality_grade: item.quality_grade,
    quality_score: item.quality_score,
    ripeness: item.ripeness,
    size_grade: item.size_grade,
    health_score: raw.prediction?.health_score || raw.summary?.health_score
  }
  const originalUrl = formatUrl(item.original_image_url || raw.original_image_url || item.image_url || item.image || item.file_path)
  const annotatedUrl = formatUrl(item.annotated_image_url || raw.annotated_image_url || raw.result_image_url || raw.output_image_url || item.result_path)

  const detections = raw.detections || item.bbox || []
  
  const object_type = raw.object_type || item.object_type || (detections.some((d: any) => d.type === 'leaf') ? 'leaf' : 'orange')
  const diagnosis = raw.diagnosis || item.diagnosis || {
    disease_type: item.disease_type || item.pest_type || '健康',
    disease_count: detections.length || 0,
    quality_grade: item.quality_grade || '不适用',
    maturity: item.ripeness || '成熟',
    size_grade: item.size_grade || '不适用',
    risk_level: item.is_anomalous ? '高风险' : '低风险',
    confidence: item.confidence,
    suggestion: raw.advice?.[0] || '无建议。'
  }

  const modelStatus = raw.model_status || {}
  const train_status = {
    pest_yolo: modelStatus.disease_yolo || item.train_status?.pest_yolo || 'not_loaded',
    pest_cls: modelStatus.disease_classifier || item.train_status?.pest_cls || 'not_loaded',
    quality: modelStatus.quality_classifier || item.train_status?.quality || 'not_loaded',
    ripeness: modelStatus.maturity_classifier || item.train_status?.ripeness || 'not_loaded',
    size: modelStatus.size_estimator || item.train_status?.size || 'not_loaded'
  }

  return {
    id: item.id,
    name: item.file_path?.split(/[\\/]/).pop() || `record_${item.id}`,
    mode: (item.mode || raw.mode || 'all') as Mode,
    originalUrl,
    annotatedUrl,
    thumbUrl: annotatedUrl || originalUrl,
    summary,
    detections,
    advice: raw.advice || (diagnosis?.suggestion ? [diagnosis.suggestion] : []),
    detectTime: item.created_at || '',
    rawResult: raw,
    model_loaded: raw.model_loaded || item.model_loaded,
    train_status,
    annotation_reliability: raw.annotation_reliability || item.annotation_reliability,
    model_note: raw.model_note || item.model_note,
    object_type,
    diagnosis
  }
}


async function drawFallbackAnnotations(result: DetectionView) {
  return new Promise<string>(resolve => {
    const image = new Image()
    image.crossOrigin = 'anonymous'
    image.onload = () => {
      const canvas = document.createElement('canvas')
      canvas.width = image.naturalWidth
      canvas.height = image.naturalHeight
      const ctx = canvas.getContext('2d')
      if (!ctx) {
        resolve('')
        return
      }
      ctx.drawImage(image, 0, 0)
      result.detections.forEach(det => {
        if (!det.bbox || det.bbox.length !== 4) return
        const [x1, y1, x2, y2] = det.bbox
        const color = det.color || '#22c55e'
        ctx.strokeStyle = color
        ctx.lineWidth = Math.max(2, Math.round(canvas.width / 360))
        ctx.strokeRect(x1, y1, x2 - x1, y2 - y1)
        ctx.fillStyle = color
        const text = `${det.label_zh || det.label} ${percent(det.confidence)}`
        ctx.font = '14px Arial'
        const width = ctx.measureText(text).width + 10
        ctx.fillRect(x1, Math.max(0, y1 - 22), width, 22)
        ctx.fillStyle = '#fff'
        ctx.fillText(text, x1 + 5, Math.max(14, y1 - 7))
      })
      resolve(canvas.toDataURL('image/jpeg', 0.9))
    }
    image.onerror = () => resolve('')
    image.src = result.originalUrl
  })
}

function percent(value?: number) {
  if (typeof value !== 'number') return '-'
  return `${(value * 100).toFixed(1)}%`
}

function bboxText(bbox?: number[]) {
  if (!bbox || bbox.length !== 4) return '-'
  return `[${bbox.map(v => Number(v).toFixed(0)).join(', ')}]`
}

function modeLabel(mode?: string) {
  return modeOptions.find(item => item.value === mode)?.label || mode || '-'
}

function labelText(label?: string, labelZh?: string) {
  return labelZh ? `${labelZh} (${label})` : (label || '-')
}

function riskText(risk?: string) {
  const map: Record<string, string> = { low: '低风险', medium: '中风险', high: '高风险' }
  return map[risk || ''] || '未知风险'
}

function riskTagType(risk?: string) {
  if (risk === 'high') return 'danger'
  if (risk === 'medium') return 'warning'
  return 'success'
}

function reliabilityText(result: DetectionView) {
  const rel = result.annotation_reliability
  const trainStatus = result.train_status || {}
  
  if (!result.train_status && !result.annotation_reliability) {
    return '当前模型未加载，使用算法兜底估算'
  }
  
  if (rel === 'high') {
    return '正式训练检测模型'
  } else if (rel === 'medium') {
    return '快速验证模型'
  }
  return '测试模型'
}

function reliabilityTagType(result: DetectionView) {
  const text = reliabilityText(result)
  if (text.includes('正式训练')) return 'success'
  if (text.includes('快速验证')) return 'warning'
  return 'info'
}

function reliabilityClass(result: DetectionView) {
  const text = reliabilityText(result)
  if (text.includes('正式训练')) return 'rel-high'
  if (text.includes('快速验证')) return 'rel-medium'
  return 'rel-fallback'
}

function statusTagText(status?: string) {
  const map: Record<string, string> = {
    full_train: 'loaded',
    quick_train: '快速训练',
    weak_label: '弱标注',
    rule_based: '规则算法',
    trained: 'loaded',
    loaded: 'loaded',
    not_loaded: '未加载'
  }
  return map[status || ''] || status || '未加载'
}

function statusTagClass(status?: string) {
  const map: Record<string, string> = {
    full_train: 'status-success',
    quick_train: 'status-warning',
    weak_label: 'status-danger',
    rule_based: 'status-info',
    trained: 'status-success',
    loaded: 'status-success',
    not_loaded: 'status-muted'
  }
  return map[status || ''] || 'status-muted'
}

async function exportReport() {
  try {
    const blob = await detectionApi.exportRecentReport() as unknown as Blob
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    const ts = new Date().toISOString().slice(0, 19).replace(/[-:T]/g, '')
    link.download = `橙智眸鉴_最近20次检测报告_${ts}.xlsx`
    link.click()
    URL.revokeObjectURL(url)
    ElMessage.success('已导出最近 20 条有效检测报告')
  } catch (err: any) {
    ElMessage.error(err?.message || '导出报告失败')
  }
}

// ======================== 实时动态识别方法定义 ========================
async function openRealtimeCamera() {
  if (!navigator.mediaDevices?.getUserMedia) {
    ElMessage.error('当前浏览器不支持摄像头 API')
    return
  }
  try {
    realtimeStream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } })
    if (realtimeVideoRef.value) {
      realtimeVideoRef.value.srcObject = realtimeStream
      await realtimeVideoRef.value.play()
    }
    realtimeActive.value = true
    ElMessage.success('摄像头已开启')
  } catch (err) {
    ElMessage.error('摄像头打开失败，请检查权限或安全证书限制')
  }
}

async function startRealtime() {
  if (!realtimeActive.value) {
    await openRealtimeCamera()
  }
  if (!realtimeActive.value) {
    return
  }
  
  realtimeDetecting.value = true
  realtimePaused.value = false
  modelError.value = false
  duplicateSaved.value = false
  newSaved.value = false
  
  consecutivePredictions = []
  stableResult.value = ''
  lowConfidenceAlert.value = false
  currentRealtimeResult.value = null
  currentRealtimeTopk.value = []
  completedCount.value = 0
  lastCaptureTime = Date.now()
  
  if (realtimeDispatcherTimer) {
    clearInterval(realtimeDispatcherTimer)
    realtimeDispatcherTimer = null
  }
  
  realtimeDispatcherTimer = setInterval(captureAndAnalyzeRealtimeFrame, CAPTURE_INTERVAL)
  ElMessage.success(`已启动实时识别，每 ${CAPTURE_INTERVAL / 1000} 秒自动捕获一次`)
}

function stopRealtime() {
  realtimeDetecting.value = false
  realtimePaused.value = false
  if (realtimeDispatcherTimer) {
    clearInterval(realtimeDispatcherTimer)
    realtimeDispatcherTimer = null
  }
  closeRealtimeCamera()
}

function closeRealtimeCamera() {
  realtimeDetecting.value = false
  realtimePaused.value = false
  if (realtimeDispatcherTimer) {
    clearInterval(realtimeDispatcherTimer)
    realtimeDispatcherTimer = null
  }
  if (realtimeStream) {
    realtimeStream.getTracks().forEach(track => track.stop())
    realtimeStream = null
  }
  realtimeActive.value = false
  if (realtimeVideoRef.value) {
    realtimeVideoRef.value.srcObject = null
  }
  consecutivePredictions = []
  stableResult.value = ''
  lowConfidenceAlert.value = false
  currentRealtimeResult.value = null
  currentRealtimeTopk.value = []
  completedCount.value = 0
  ElMessage.info('摄像头与定时器已关闭')
}

function clearCurrentResult() {
  currentResult.value = null
  fallbackAnnotatedUrl.value = ''
  currentRealtimeResult.value = null
  currentRealtimeTopk.value = []
  stableResult.value = ''
  lowConfidenceAlert.value = false
  duplicateSaved.value = false
  newSaved.value = false
  ElMessage.success('已清空当前结果')
}

function viewHistoryRecords() {
  sourceTab.value = 'history'
  loadDetectRecords()
}

async function captureAndAnalyzeRealtimeFrame() {
  if (isAnalyzingFrame.value || !realtimeActive.value || realtimePaused.value) {
    return
  }

  if (completedCount.value >= targetCount.value) {
    stopRealtime()
    ElMessage.success(`已完成设定的 ${targetCount.value} 张图检测任务`)
    return
  }

  const video = realtimeVideoRef.value
  const canvas = realtimeCanvasRef.value
  if (!video || !canvas) return

  isAnalyzingFrame.value = true
  const startTime = Date.now()

  const timeoutId = setTimeout(() => {
    if (isAnalyzingFrame.value) {
      isAnalyzingFrame.value = false
      console.warn("Real-time analysis timed out, releasing lock.")
    }
  }, 10000)

  try {
    const videoWidth = video.videoWidth || 640
    const videoHeight = video.videoHeight || 480
    const targetWidth = Math.min(640, videoWidth)
    const targetHeight = Math.round((targetWidth / videoWidth) * videoHeight)

    canvas.width = targetWidth
    canvas.height = targetHeight

    const ctx = canvas.getContext('2d')
    if (!ctx) {
      isAnalyzingFrame.value = false
      clearTimeout(timeoutId)
      return
    }

    ctx.drawImage(video, 0, 0, targetWidth, targetHeight)
    const blob = await new Promise<Blob | null>(resolve => canvas.toBlob(resolve, 'image/jpeg', 0.75))
    if (!blob) {
      isAnalyzingFrame.value = false
      clearTimeout(timeoutId)
      return
    }

    const file = new File([blob], `realtime_${Date.now()}.jpg`, { type: 'image/jpeg' })
    const localFrameUrl = URL.createObjectURL(file)

    const formData = new FormData()
    formData.append('image', file)
    formData.append('target_type', realtimeTargetType.value)
    formData.append('topk', '3')
    formData.append('realtime', 'true')
    if (orchardId.value.trim()) {
      formData.append('orchard_id', orchardId.value.trim())
    }

    const res: any = await orangeDateApi.analyzeImage(formData)
    
    clearTimeout(timeoutId)
    fpsVal.value = Date.now() - startTime

    if (res.code === 0 && res.data) {
      const data = res.data
      
      // Early exit if success is false OR should_save is false AND not a duplicate
      if (data.success === false || (data.should_save !== true && data.duplicate !== true)) {
        duplicateSaved.value = false
        newSaved.value = false
        modelError.value = false
        
        // Show warning/info notification
        ElMessage.warning(data.message || '未检测到目标，请调整光线、距离或角度')
        
        currentRealtimeResult.value = data.prediction
        currentRealtimeTopk.value = data.topk || []
        
        const viewResult = toViewResult(data, `实时监控帧_${new Date().toLocaleTimeString()}`, localFrameUrl)
        currentResult.value = viewResult
        
        isAnalyzingFrame.value = false
        return
      }
      
      duplicateSaved.value = data.duplicate === true
      newSaved.value = data.saved === true
      modelError.value = false
      
      if (data.duplicate) {
        ElMessage.warning('检测到与最近已保存记录高度相似，已自动去重，未重复保存')
      } else {
        ElMessage.success('检测完成：已保存新结果')
        loadDetectRecords()
      }

      currentRealtimeResult.value = data.prediction
      currentRealtimeTopk.value = data.topk || []

      const viewResult = toViewResult(data, `实时监控帧_${new Date().toLocaleTimeString()}`, localFrameUrl)
      currentResult.value = viewResult

      lowConfidenceAlert.value = data.prediction.confidence < confidenceThreshold.value

      consecutivePredictions.push(data.prediction.label_zh)
      if (consecutivePredictions.length > 3) {
        consecutivePredictions.shift()
      }
      if (
        consecutivePredictions.length === 3 &&
        consecutivePredictions.every(val => val === consecutivePredictions[0]) &&
        data.prediction.confidence >= confidenceThreshold.value
      ) {
        stableResult.value = consecutivePredictions[0]
      } else {
        stableResult.value = ''
      }

      realtimeHistory.value.unshift({
        time: new Date().toLocaleTimeString(),
        result: data.prediction.label_zh,
        conf: data.prediction.confidence,
        risk: data.prediction.risk_level
      })
      if (realtimeHistory.value.length > 10) {
        realtimeHistory.value.pop()
      }

      if (data.saved === true) {
        completedCount.value++
        lastCaptureTime = Date.now()
      }

      if (completedCount.value >= targetCount.value) {
        stopRealtime()
        ElMessage.success(`已成功采集达到规定识别张数: ${targetCount.value}张，已停止识别`)
      }
    }
  } catch (err: any) {
    clearTimeout(timeoutId)
    modelError.value = true
    console.error('实时识别请求出错:', err)
    ElMessage.error('模型异常，请检查后端模型加载状态')
  } finally {
    isAnalyzingFrame.value = false
  }
}

// 监听 tab 切换，自动释放摄像头及计时器资源
watch(sourceTab, (newTab) => {
  if (newTab !== 'camera') {
    closeCamera()
  }
  if (newTab !== 'realtime_camera') {
    closeRealtimeCamera()
  }
})

onMounted(() => {
  loadDetectRecords()
})

onBeforeUnmount(() => {
  closeCamera()
  closeRealtimeCamera()
  revokePreview()
})
</script>

<style scoped>
.detect-image {
  animation: pageFadeIn 0.35s ease;
}

.main-layout {
  display: flex;
  gap: 16px;
  margin-bottom: 16px;
}

.left-panel {
  width: 410px;
  flex-shrink: 0;
}

.left-panel :deep(.el-tabs__content) {
  padding: 16px;
}

.control-block,
.control-row {
  margin-bottom: 14px;
}

.control-row-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

.count-display-val {
  height: 32px;
  display: flex;
  align-items: center;
  font-size: 13px;
  color: var(--text-regular);
  background: rgba(10, 22, 40, 0.45);
  border: 1px solid rgba(30, 90, 170, 0.15);
  border-radius: 4px;
  padding: 0 10px;
}

.count-display-val .highlight {
  color: #2ece71;
  font-weight: bold;
  margin: 0 4px;
}

.control-label {
  color: var(--text-secondary);
  font-size: 13px;
  margin-bottom: 8px;
}

.image-uploader :deep(.el-upload-dragger) {
  background: rgba(10, 22, 40, 0.5);
  border-color: rgba(30, 90, 170, 0.25);
  border-radius: 8px;
  padding: 30px 0;
}

.upload-title {
  color: var(--text-regular);
  margin-top: 8px;
}

.upload-tip {
  color: var(--text-placeholder);
  font-size: 12px;
  margin-top: 4px;
}

.full-button {
  width: 100%;
  margin-top: 14px;
}

.local-preview {
  margin-top: 12px;
  height: 160px;
  border: 1px solid rgba(30, 90, 170, 0.18);
  border-radius: 8px;
  overflow: hidden;
  background: #0a1628;
}

.local-preview img,
.image-frame img {
  width: 100%;
  height: 100%;
  object-fit: contain;
  display: block;
}

.camera-alert {
  margin-bottom: 12px;
}

.camera-stage {
  position: relative;
  height: 260px;
  border: 1px solid rgba(30, 90, 170, 0.18);
  border-radius: 8px;
  background: #0a1628;
  overflow: hidden;
}

.camera-video {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.camera-empty {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  color: var(--text-secondary);
  background: rgba(10, 22, 40, 0.86);
}

.hidden-canvas {
  display: none;
}

.camera-actions {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
  margin-top: 12px;
}

.camera-actions .el-button:last-child {
  grid-column: span 2;
}

.history-toolbar {
  display: flex;
  justify-content: flex-end;
  margin-bottom: 10px;
}

.archive-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  min-height: 160px;
  max-height: 420px;
  overflow-y: auto;
}

.archive-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 10px;
  border: 1px solid transparent;
  border-radius: 8px;
  cursor: pointer;
  transition: background 0.2s, border-color 0.2s;
}

.archive-item:hover,
.archive-item.active {
  background: rgba(30, 90, 170, 0.12);
  border-color: rgba(30, 90, 170, 0.25);
}

.archive-thumb,
.archive-thumb-img {
  width: 44px;
  height: 44px;
  border-radius: 6px;
  background: rgba(10, 22, 40, 0.7);
  flex-shrink: 0;
  object-fit: cover;
  display: flex;
  align-items: center;
  justify-content: center;
}

.archive-info {
  min-width: 0;
}

.archive-name {
  color: var(--text-primary);
  font-size: 13px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.archive-meta {
  color: var(--text-secondary);
  font-size: 12px;
  margin-top: 4px;
}

.right-panel {
  flex: 1;
  min-width: 0;
}

.result-header,
.table-title-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}

.result-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
}

.result-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  margin-bottom: 16px;
}

.image-panel {
  background: var(--bg-white);
  border: 1px solid var(--border-light);
  border-radius: 8px;
  padding: 14px;
}

.panel-title {
  color: var(--text-secondary);
  font-size: 13px;
  margin-bottom: 10px;
}

.image-frame {
  height: 310px;
  border-radius: 8px;
  background: #0a1628;
  border: 1px solid rgba(30, 90, 170, 0.15);
  overflow: hidden;
}

.image-frame.annotated {
  border-color: rgba(230, 126, 34, 0.35);
}

.empty-result {
  height: 260px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 10px;
  color: var(--text-secondary);
  background: rgba(10, 22, 40, 0.42);
  border: 1px dashed rgba(30, 90, 170, 0.22);
  border-radius: 8px;
  margin-bottom: 16px;
}

.summary-section {
  background: var(--bg-white);
  border: 1px solid var(--border-light);
  border-radius: 8px;
  padding: 16px;
  margin-bottom: 16px;
}

.reliability-alert {
  margin-bottom: 14px;
  padding: 12px;
  border-radius: 6px;
  font-size: 13px;
  line-height: 1.6;
}

.reliability-alert.rel-high {
  background: rgba(46, 204, 113, 0.1);
  border: 1px solid rgba(46, 204, 113, 0.25);
}

.reliability-alert.rel-medium {
  background: rgba(241, 196, 15, 0.1);
  border: 1px solid rgba(241, 196, 15, 0.25);
}

.reliability-alert.rel-low {
  background: rgba(231, 76, 60, 0.1);
  border: 1px solid rgba(231, 76, 60, 0.25);
}

.reliability-alert.rel-fallback {
  background: rgba(108, 117, 125, 0.1);
  border: 1px solid rgba(108, 117, 125, 0.25);
}

.reliability-header {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 6px;
}

.reliability-label {
  font-weight: 600;
  color: var(--text-primary);
}

.reliability-note {
  color: var(--text-regular);
  margin-bottom: 6px;
}

.model-status-details {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  margin-top: 4px;
  border-top: 1px dashed rgba(255, 255, 255, 0.1);
  padding-top: 6px;
}

.status-title {
  color: var(--text-secondary);
}

.status-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.status-tag {
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 11px;
}

.status-tag.status-success {
  background: rgba(46, 204, 113, 0.15);
  color: #2ece71;
}

.status-tag.status-warning {
  background: rgba(241, 196, 15, 0.15);
  color: #f1c40f;
}

.status-tag.status-danger {
  background: rgba(231, 76, 60, 0.15);
  color: #e74c3c;
}

.status-tag.status-info {
  background: rgba(52, 152, 219, 0.15);
  color: #3498db;
}

.status-tag.status-muted {
  background: rgba(108, 117, 125, 0.15);
  color: #888;
}

.summary-main {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 14px;
}

.summary-title {
  color: var(--text-primary);
  font-size: 18px;
  font-weight: 600;
  line-height: 1.5;
}

.summary-cards {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
}

.summary-card {
  background: rgba(10, 22, 40, 0.45);
  border: 1px solid rgba(30, 90, 170, 0.12);
  border-radius: 8px;
  padding: 12px;
}

.summary-card-label {
  color: var(--text-secondary);
  font-size: 12px;
  margin-bottom: 6px;
}

.summary-card-value {
  color: var(--text-primary);
  font-size: 15px;
  font-weight: 600;
  min-height: 22px;
}

.detail-grid {
  display: grid;
  grid-template-columns: 1.2fr 0.8fr;
  gap: 16px;
}

.advice-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.advice-item {
  color: var(--text-regular);
  line-height: 1.6;
  padding: 10px 12px;
  background: rgba(10, 22, 40, 0.4);
  border-left: 3px solid var(--accent);
  border-radius: 6px;
}

.bottom-table {
  margin-top: 0;
}

.table-thumb,
.empty-thumb {
  width: 60px;
  height: 42px;
  border-radius: 6px;
  object-fit: cover;
  background: #0a1628;
  display: flex;
  align-items: center;
  justify-content: center;
}

@media (max-width: 1366px) {
  .left-panel {
    width: 340px;
  }

  .result-grid,
  .detail-grid {
    grid-template-columns: 1fr;
  }

  .image-frame {
    height: 250px;
  }

  .summary-cards {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

/* 实时动态识别样式 */
.camera-overlay-status {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-secondary);
  background: rgba(10, 22, 40, 0.7);
  font-size: 14px;
  pointer-events: none;
  z-index: 5;
}

.camera-overlay-status.paused {
  background: rgba(243, 156, 18, 0.2);
  color: #f39c12;
  font-weight: bold;
}

.camera-overlay-status.cooldown {
  background: rgba(46, 204, 113, 0.12);
  color: #2ece71;
}

.realtime-status-info {
  margin-top: 14px;
  background: rgba(10, 22, 40, 0.45);
  border: 1px solid rgba(30, 90, 170, 0.15);
  border-radius: 8px;
  padding: 10px 14px;
}

.status-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 13px;
  color: var(--text-regular);
  margin-bottom: 6px;
}

.status-row:last-child {
  margin-bottom: 0;
}

.status-val {
  font-family: monospace;
  color: var(--accent);
  font-weight: bold;
}

.alert-row {
  padding: 6px 10px;
  border-radius: 4px;
  margin-top: 6px;
  justify-content: flex-start;
  gap: 8px;
}

.alert-row.stable {
  background: rgba(46, 204, 113, 0.15);
  color: #2ece71;
  border: 1px solid rgba(46, 204, 113, 0.3);
}

.alert-row.warning {
  background: rgba(231, 76, 60, 0.15);
  color: #e74c3c;
  border: 1px solid rgba(231, 76, 60, 0.3);
}

.realtime-live-result {
  margin-top: 14px;
  background: rgba(10, 22, 40, 0.45);
  border: 1px solid rgba(30, 90, 170, 0.15);
  border-radius: 8px;
  padding: 12px;
}

.result-label {
  font-size: 12px;
  color: var(--text-secondary);
  margin-bottom: 6px;
}

.result-main {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}

.result-title {
  font-size: 15px;
  font-weight: bold;
  color: var(--text-primary);
}

.progress-box {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.progress-box .pct {
  font-size: 11px;
  color: var(--text-placeholder);
  text-align: right;
}

.realtime-topk-box {
  margin-top: 14px;
  background: rgba(10, 22, 40, 0.45);
  border: 1px solid rgba(30, 90, 170, 0.15);
  border-radius: 8px;
  padding: 12px;
}

.topk-title {
  font-size: 12px;
  color: var(--text-secondary);
  margin-bottom: 8px;
  font-weight: bold;
}

.topk-item {
  display: flex;
  align-items: center;
  font-size: 13px;
  padding: 4px 0;
  border-bottom: 1px dashed rgba(30, 90, 170, 0.1);
}

.topk-item:last-child {
  border-bottom: none;
}

.topk-item .rank {
  color: var(--text-placeholder);
  font-weight: bold;
  width: 24px;
}

.topk-item .label {
  flex: 1;
  color: var(--text-regular);
}

.topk-item .conf {
  font-family: monospace;
  font-weight: bold;
  color: var(--text-primary);
}

.realtime-local-history {
  margin-top: 16px;
}

.history-title {
  font-size: 13px;
  font-weight: bold;
  color: var(--text-secondary);
  margin-bottom: 8px;
}

.history-list-box {
  max-height: 180px;
  overflow-y: auto;
  border: 1px solid rgba(30, 90, 170, 0.15);
  border-radius: 6px;
  background: rgba(10, 22, 40, 0.3);
}

.history-list-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 12px;
  font-size: 12px;
  border-bottom: 1px solid rgba(30, 90, 170, 0.1);
  color: var(--text-regular);
}

.history-list-item:last-child {
  border-bottom: none;
}

.history-list-item .time {
  color: var(--text-placeholder);
  width: 70px;
}

.history-list-item .result {
  flex: 1;
  padding: 0 8px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.history-list-item .conf {
  width: 45px;
  text-align: right;
  font-weight: bold;
}

.risk-badge {
  padding: 1px 5px;
  border-radius: 3px;
  font-size: 10px;
  margin-left: 10px;
  font-weight: bold;
}

.risk-badge.high {
  background: rgba(231, 76, 60, 0.2);
  color: #e74c3c;
}

.risk-badge.medium {
  background: rgba(243, 156, 18, 0.2);
  color: #f39c12;
}

.risk-badge.low {
  background: rgba(46, 204, 113, 0.2);
  color: #2ece71;
}

.val-display-block {
  display: flex;
  flex-direction: column;
  justify-content: flex-end;
}
</style>
