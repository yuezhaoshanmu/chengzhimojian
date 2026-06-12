<template>
  <div class="detect-video">
    <div class="page-header">
      <h2>视频AI检测</h2>
      <p>视频素材上传与AI帧解析，生成病害/落果统计报告</p>
    </div>

    <div class="main-layout">
      <!-- 左侧：视频上传/选择区 -->
      <div class="left-panel">
        <div class="panel-card">
          <div class="panel-title">素材来源</div>
          <el-radio-group v-model="videoSource" style="margin-bottom: 16px; display:flex; flex-direction:column; gap:8px">
            <el-radio value="local">本地视频上传</el-radio>
            <el-radio value="farmer">农户自测短视频</el-radio>
            <el-radio value="monitor">果园监控录像截取</el-radio>
          </el-radio-group>

          <!-- 本地上传 -->
          <div v-if="videoSource === 'local'">
            <el-upload
              drag
              accept="video/*"
              :auto-upload="false"
              :on-change="handleVideoChange"
              :file-list="videoFileList"
              :limit="1"
            >
              <el-icon :size="36" color="#4A6070"><Upload /></el-icon>
              <div style="color:var(--text-secondary);margin-top:6px;font-size:13px">拖拽或点击上传视频</div>
              <template #tip>
                <div style="color:var(--text-placeholder);font-size:12px;margin-top:4px">支持 MP4/AVI/MOV，不超过 500MB</div>
              </template>
            </el-upload>
          </div>

          <!-- 农户自测 -->
          <div v-if="videoSource === 'farmer'" class="source-list">
            <div v-for="v in farmerVideos" :key="v.id" class="source-item" :class="{ 'is-selected': selectedVideoId === v.id }" @click="selectVideo(v)">
              <el-icon><VideoCamera /></el-icon>
              <div class="source-info">
                <div class="source-name">{{ v.name }}</div>
                <div class="source-meta">{{ v.farmer }} · {{ v.duration }}</div>
              </div>
            </div>
          </div>

          <!-- 监控录像 -->
          <div v-if="videoSource === 'monitor'" class="source-list">
            <div v-for="v in monitorVideos" :key="v.id" class="source-item" :class="{ 'is-selected': selectedVideoId === v.id }" @click="selectVideo(v)">
              <el-icon><VideoCamera /></el-icon>
              <div class="source-info">
                <div class="source-name">{{ v.name }}</div>
                <div class="source-meta">{{ v.camera }} · {{ v.timeRange }}</div>
              </div>
            </div>
          </div>

          <el-button type="primary" style="width:100%;margin-top:16px" :disabled="!canStartDetect" @click="startVideoDetect">
            开始AI帧解析
          </el-button>
        </div>

        <!-- 关键帧标注预览 -->
        <div class="panel-card" style="margin-top:16px" v-if="keyFrames.length > 0">
          <div class="panel-title">关键帧标注</div>
          <div class="keyframe-grid">
            <div v-for="frame in keyFrames" :key="frame.time" class="keyframe-item" @click="seekTo(frame.time)">
              <div class="keyframe-thumb">
                <el-icon :size="20" color="#E6A23C"><PictureFilled /></el-icon>
              </div>
              <div class="keyframe-label">{{ frame.time }}s</div>
              <el-tag size="small" :type="frame.level === 'high' ? 'danger' : frame.level === 'medium' ? 'warning' : 'success'">
                {{ frame.disease }}
              </el-tag>
            </div>
          </div>
        </div>
      </div>

      <!-- 中间：视频播放窗口 -->
      <div class="center-panel">
        <div class="video-player">
          <div class="video-placeholder">
            <el-icon :size="64" color="#4A6070"><VideoPlay /></el-icon>
            <div style="margin-top:12px;color:var(--text-secondary)">{{ currentVideoName || '请选择或上传视频' }}</div>
          </div>
          <div class="video-controls">
            <el-slider v-model="playProgress" :show-tooltip="false" @change="onProgressChange" />
            <div class="video-time">
              <span>{{ formatVideoTime(playProgress * videoDuration / 100) }}</span>
              <span>{{ formatVideoTime(videoDuration) }}</span>
            </div>
          </div>
        </div>
        <!-- 检测进度 -->
        <div v-if="detecting" class="detect-progress">
          <el-progress :percentage="detectProgress" :stroke-width="12" :color="'#E67E22'" striped striped-flow />
          <div style="margin-top:8px;color:var(--text-secondary);font-size:13px;text-align:center">
            正在解析第 {{ currentFrame }} / {{ totalFrames }} 帧...
          </div>
        </div>
      </div>

      <!-- 右侧：视频分析报告 -->
      <div class="right-panel">
        <div class="panel-card">
          <div class="panel-title">视频分析报告</div>
          <div v-if="reportData" class="report-content">
            <div class="report-section">
              <div class="report-subtitle">病害出现时段</div>
              <div class="time-segments">
                <div v-for="seg in reportData.diseaseSegments" :key="seg.range" class="time-segment">
                  <span class="seg-range">{{ seg.range }}</span>
                  <el-tag size="small" :type="seg.level === 'high' ? 'danger' : 'warning'">{{ seg.disease }}</el-tag>
                  <span class="seg-conf">置信度 {{ (seg.confidence * 100).toFixed(0) }}%</span>
                </div>
              </div>
            </div>
            <div class="report-section">
              <div class="report-subtitle">病害种类统计</div>
              <div ref="diseaseBarRef" class="chart-container" style="height:200px"></div>
            </div>
            <div class="report-section">
              <div class="report-subtitle">落果数量</div>
              <div class="stat-row-inline">
                <div class="stat-inline-item">
                  <span class="stat-num" style="color:#F56C6C">{{ reportData.fallCount }}</span>
                  <span class="stat-desc">落果总数</span>
                </div>
                <div class="stat-inline-item">
                  <span class="stat-num" style="color:#E6A23C">{{ reportData.fallRate }}</span>
                  <span class="stat-desc">落果率</span>
                </div>
              </div>
            </div>
            <div class="report-section">
              <div class="report-subtitle">果品分级统计</div>
              <div ref="gradePieRef" class="chart-container" style="height:200px"></div>
            </div>
          </div>
          <div v-else class="empty-report">
            <el-icon :size="36" color="#4A6070"><Document /></el-icon>
            <div style="margin-top:8px;color:var(--text-secondary);font-size:13px">完成视频检测后生成报告</div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onBeforeUnmount, nextTick } from 'vue'
import * as echarts from 'echarts'
import { ElMessage } from 'element-plus'
import { Upload, VideoCamera, VideoPlay, PictureFilled, Document } from '@element-plus/icons-vue'
import type { UploadFile } from 'element-plus'

const videoSource = ref('local')
const videoFileList = ref<UploadFile[]>([])
const selectedVideoId = ref<number | null>(null)
const currentVideoName = ref('')
const playProgress = ref(0)
const videoDuration = ref(180) // 秒
const detecting = ref(false)
const detectProgress = ref(0)
const currentFrame = ref(0)
const totalFrames = ref(540)

const canStartDetect = computed(() => {
  if (videoSource.value === 'local') return videoFileList.value.length > 0
  return selectedVideoId.value !== null
})

// 农户自测视频列表
const farmerVideos = ref([
  { id: 1, name: '果园巡检_20260605.mp4', farmer: '张三', duration: '02:30' },
  { id: 2, name: '病虫害记录_20260604.mp4', farmer: '李四', duration: '01:45' },
  { id: 3, name: '脐橙生长_20260603.mp4', farmer: '王五', duration: '03:10' }
])

// 监控录像列表
const monitorVideos = ref([
  { id: 10, name: '1号摄像头_上午.mp4', camera: '1号摄像头', timeRange: '08:00~12:00' },
  { id: 11, name: '3号摄像头_下午.mp4', camera: '3号摄像头', timeRange: '13:00~17:00' },
  { id: 12, name: '5号摄像头_全天.mp4', camera: '5号摄像头', timeRange: '06:00~18:00' }
])

function handleVideoChange(file: UploadFile) {
  videoFileList.value = [file]
  currentVideoName.value = file.name || '本地视频'
}

function selectVideo(v: any) {
  selectedVideoId.value = v.id
  currentVideoName.value = v.name
}

// 关键帧
interface KeyFrame {
  time: number
  disease: string
  level: string
}
const keyFrames = ref<KeyFrame[]>([])

function seekTo(time: number) {
  playProgress.value = (time / videoDuration.value) * 100
}

function onProgressChange() {
  // 模拟进度跳转
}

function formatVideoTime(seconds: number) {
  const m = Math.floor(seconds / 60)
  const s = Math.floor(seconds % 60)
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
}

// 报告数据
interface ReportData {
  diseaseSegments: { range: string; disease: string; confidence: number; level: string }[]
  diseaseStats: { name: string; count: number }[]
  fallCount: number
  fallRate: string
  gradeStats: { name: string; value: number }[]
}
const reportData = ref<ReportData | null>(null)

// 图表
const diseaseBarRef = ref<HTMLElement>()
const gradePieRef = ref<HTMLElement>()
let diseaseBarChart: echarts.ECharts | null = null
let gradePieChart: echarts.ECharts | null = null

function startVideoDetect() {
  detecting.value = true
  detectProgress.value = 0
  currentFrame.value = 0
  keyFrames.value = []
  reportData.value = null

  const timer = setInterval(() => {
    detectProgress.value += 2
    currentFrame.value = Math.floor((detectProgress.value / 100) * totalFrames.value)

    // 模拟关键帧发现
    if (detectProgress.value % 20 === 0 && keyFrames.value.length < 5) {
      const diseases = ['黄龙病', '溃疡病', '红蜘蛛', '潜叶蛾', '落果']
      const levels = ['high', 'medium', 'low']
      keyFrames.value.push({
        time: Math.floor((detectProgress.value / 100) * videoDuration.value),
        disease: diseases[keyFrames.value.length % diseases.length],
        level: levels[keyFrames.value.length % levels.length]
      })
    }

    if (detectProgress.value >= 100) {
      clearInterval(timer)
      detecting.value = false
      generateReport()
      ElMessage.success('视频AI解析完成')
    }
  }, 100)
}

function generateReport() {
  reportData.value = {
    diseaseSegments: [
      { range: '00:15~00:42', disease: '黄龙病', confidence: 0.91, level: 'high' },
      { range: '01:05~01:30', disease: '溃疡病', confidence: 0.78, level: 'medium' },
      { range: '01:58~02:15', disease: '红蜘蛛', confidence: 0.85, level: 'high' },
      { range: '02:30~02:48', disease: '潜叶蛾', confidence: 0.62, level: 'medium' }
    ],
    diseaseStats: [
      { name: '黄龙病', count: 12 },
      { name: '溃疡病', count: 8 },
      { name: '红蜘蛛', count: 15 },
      { name: '潜叶蛾', count: 5 },
      { name: '落果', count: 9 }
    ],
    fallCount: 23,
    fallRate: '4.6%',
    gradeStats: [
      { name: '优等', value: 58 },
      { name: '中等', value: 28 },
      { name: '次果', value: 14 }
    ]
  }
  nextTick(() => {
    renderDiseaseBar()
    renderGradePie()
  })
}

function renderDiseaseBar() {
  if (!diseaseBarRef.value || !reportData.value) return
  diseaseBarChart = echarts.init(diseaseBarRef.value)
  const stats = reportData.value.diseaseStats
  diseaseBarChart.setOption({
    tooltip: { trigger: 'axis' },
    grid: { left: 60, right: 20, bottom: 24, top: 10 },
    xAxis: { type: 'value' },
    yAxis: {
      type: 'category',
      data: stats.map(s => s.name).reverse(),
      axisLabel: { color: '#A0B4C8', fontSize: 12 }
    },
    series: [{
      type: 'bar',
      data: stats.map(s => s.count).reverse(),
      barWidth: 14,
      itemStyle: {
        color: new echarts.graphic.LinearGradient(0, 0, 1, 0, [
          { offset: 0, color: '#E67E22' },
          { offset: 1, color: '#F39C12' }
        ]),
        borderRadius: [0, 4, 4, 0]
      }
    }]
  })
}

function renderGradePie() {
  if (!gradePieRef.value || !reportData.value) return
  gradePieChart = echarts.init(gradePieRef.value)
  gradePieChart.setOption({
    tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
    legend: { orient: 'vertical', right: 10, top: 'center', textStyle: { color: '#A0B4C8' } },
    color: ['#67C23A', '#409EFF', '#F56C6C'],
    series: [{
      type: 'pie',
      radius: ['40%', '70%'],
      center: ['40%', '50%'],
      label: { show: false },
      emphasis: { label: { show: true, fontSize: 14, fontWeight: 'bold', color: '#D0DCE8' } },
      data: reportData.value.gradeStats
    }]
  })
}

function handleResize() {
  diseaseBarChart?.resize()
  gradePieChart?.resize()
}

onMounted(() => {
  window.addEventListener('resize', handleResize)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  diseaseBarChart?.dispose()
  gradePieChart?.dispose()
})
</script>

<style scoped>
.detect-video {
  animation: pageFadeIn 0.35s ease;
}

.main-layout {
  display: flex;
  gap: 16px;
}

/* 面板卡片 */
.panel-card {
  background: var(--bg-white);
  border-radius: 8px;
  padding: 16px;
  border: 1px solid var(--border-light);
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.2);
}
.panel-title {
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 12px;
}

/* 左侧面板 */
.left-panel {
  width: 300px;
  flex-shrink: 0;
}
.left-panel :deep(.el-upload-dragger) {
  background: rgba(10, 22, 40, 0.5);
  border-color: rgba(30, 90, 170, 0.25);
  border-radius: 8px;
  padding: 24px 0;
}
.left-panel :deep(.el-upload-dragger:hover) {
  border-color: var(--accent);
}

.source-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  max-height: 200px;
  overflow-y: auto;
}
.source-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px;
  border-radius: 6px;
  cursor: pointer;
  transition: background 0.2s;
  border: 1px solid transparent;
  color: var(--text-regular);
}
.source-item:hover {
  background: rgba(30, 90, 170, 0.1);
}
.source-item.is-selected {
  background: rgba(30, 90, 170, 0.12);
  border-color: rgba(30, 90, 170, 0.3);
}
.source-info { flex: 1; min-width: 0; }
.source-name { font-size: 13px; color: var(--text-primary); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.source-meta { font-size: 11px; color: var(--text-secondary); }

/* 关键帧 */
.keyframe-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 8px;
}
.keyframe-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 8px;
  border-radius: 6px;
  background: rgba(10, 22, 40, 0.5);
  cursor: pointer;
  transition: background 0.2s;
}
.keyframe-item:hover {
  background: rgba(30, 90, 170, 0.15);
}
.keyframe-thumb {
  width: 100%;
  height: 50px;
  border-radius: 4px;
  background: rgba(10, 22, 40, 0.6);
  display: flex;
  align-items: center;
  justify-content: center;
}
.keyframe-label {
  font-size: 11px;
  color: var(--text-secondary);
}

/* 中间视频播放 */
.center-panel {
  flex: 1;
  min-width: 0;
}
.video-player {
  background: var(--bg-white);
  border-radius: 8px;
  overflow: hidden;
  border: 1px solid var(--border-light);
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.2);
}
.video-placeholder {
  height: 340px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #0A1628, #0F1F3A);
}
.video-controls {
  padding: 12px 20px 16px;
  background: #0F1F3A;
}
.video-time {
  display: flex;
  justify-content: space-between;
  font-size: 12px;
  color: var(--text-secondary);
  margin-top: 4px;
}

.detect-progress {
  margin-top: 12px;
  background: var(--bg-white);
  border-radius: 8px;
  padding: 16px;
  border: 1px solid var(--border-light);
}

/* 右侧报告面板 */
.right-panel {
  width: 320px;
  flex-shrink: 0;
}
.report-content {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.report-section {
  border-top: 1px solid var(--border-light);
  padding-top: 12px;
}
.report-section:first-child {
  border-top: none;
  padding-top: 0;
}
.report-subtitle {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 8px;
}

.time-segments {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.time-segment {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
}
.seg-range {
  color: var(--text-regular);
  min-width: 90px;
}
.seg-conf {
  color: var(--text-secondary);
  margin-left: auto;
}

.stat-row-inline {
  display: flex;
  gap: 16px;
}
.stat-inline-item {
  flex: 1;
  text-align: center;
  padding: 10px 0;
  background: rgba(10, 22, 40, 0.5);
  border-radius: 6px;
}
.stat-num {
  display: block;
  font-size: 24px;
  font-weight: 700;
}
.stat-desc {
  font-size: 12px;
  color: var(--text-secondary);
  margin-top: 2px;
}

.empty-report {
  height: 200px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}

@media (max-width: 1366px) {
  .left-panel { width: 260px; }
  .right-panel { width: 280px; }
  .video-placeholder { height: 280px; }
}
</style>
