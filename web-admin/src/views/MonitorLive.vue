<template>
  <div class="monitor-live">
    <div class="page-header">
      <h2>实时画面监控</h2>
      <p>全园区摄像头实时预览、抓拍与设备管理</p>
    </div>

    <!-- 顶部筛选栏 -->
    <div class="filter-bar">
      <el-select v-model="filter.region" placeholder="选择地区" clearable style="width: 140px">
        <el-option v-for="r in regionOptions" :key="r.value" :label="r.label" :value="r.value" />
      </el-select>
      <el-select v-model="filter.village" placeholder="选择村镇" clearable style="width: 140px">
        <el-option v-for="v in villageOptions" :key="v.value" :label="v.label" :value="v.value" />
      </el-select>
      <el-select v-model="filter.farmer" placeholder="选择农户" clearable style="width: 140px">
        <el-option v-for="f in farmerOptions" :key="f.value" :label="f.label" :value="f.value" />
      </el-select>
      <el-select v-model="filter.plot" placeholder="选择地块" clearable style="width: 140px">
        <el-option v-for="p in plotOptions" :key="p.value" :label="p.label" :value="p.value" />
      </el-select>
      <el-button type="primary" @click="loadCameras">查询</el-button>
      <div style="flex:1"></div>
      <!-- 分屏切换 -->
      <el-radio-group v-model="gridMode" size="small" @change="handleGridChange">
        <el-radio-button :value="1">1屏</el-radio-button>
        <el-radio-button :value="4">4屏</el-radio-button>
        <el-radio-button :value="9">9屏</el-radio-button>
        <el-radio-button :value="16">16屏</el-radio-button>
      </el-radio-group>
    </div>

    <div class="main-content">
      <!-- 摄像头画面网格 -->
      <div class="camera-grid" :class="'grid-' + gridMode">
        <div
          v-for="(cam, idx) in displayCameras"
          :key="cam.id"
          class="camera-cell"
          :class="{ 'is-offline': cam.status === 'offline', 'is-selected': selectedCamera === cam.id }"
          @click="selectedCamera = cam.id"
        >
          <div class="camera-placeholder">
            <el-icon :size="48" color="#4A6070"><VideoCamera /></el-icon>
            <div class="camera-label">{{ cam.name }}</div>
            <div class="camera-status-dot" :class="cam.status"></div>
          </div>
          <div class="camera-toolbar">
            <el-tooltip content="抓拍" placement="top">
              <el-button :icon="Camera" circle size="small" @click.stop="captureCamera(cam)" />
            </el-tooltip>
            <el-tooltip content="录像回放" placement="top">
              <el-button :icon="VideoPlay" circle size="small" @click.stop="openPlayback(cam)" />
            </el-tooltip>
            <el-tooltip content="全屏" placement="top">
              <el-button :icon="FullScreen" circle size="small" @click.stop="fullscreenCamera(cam)" />
            </el-tooltip>
          </div>
        </div>
      </div>

      <!-- 右侧设备状态面板 -->
      <div class="device-panel">
        <div class="panel-title">设备状态</div>
        <div class="device-summary">
          <div class="summary-item online">
            <span class="summary-count">{{ onlineCount }}</span>
            <span class="summary-label">在线</span>
          </div>
          <div class="summary-item offline">
            <span class="summary-count">{{ offlineCount }}</span>
            <span class="summary-label">离线</span>
          </div>
          <div class="summary-item warning">
            <span class="summary-count">{{ warningCount }}</span>
            <span class="summary-label">异常</span>
          </div>
        </div>
        <div class="device-list">
          <div
            v-for="cam in allCameras"
            :key="cam.id"
            class="device-item"
            :class="{ 'is-selected': selectedCamera === cam.id }"
            @click="selectedCamera = cam.id"
          >
            <div class="device-status-dot" :class="cam.status"></div>
            <div class="device-info">
              <div class="device-name">{{ cam.name }}</div>
              <div class="device-location">{{ cam.location }}</div>
            </div>
            <el-tag :type="statusTagType(cam.status)" size="small">{{ statusLabel(cam.status) }}</el-tag>
          </div>
        </div>
        <div class="panel-title" style="margin-top:16px">云端录像</div>
        <div class="record-list">
          <div v-for="rec in cloudRecords" :key="rec.id" class="record-item" @click="playRecord(rec)">
            <el-icon><VideoPlay /></el-icon>
            <div class="record-info">
              <div class="record-name">{{ rec.camera }}</div>
              <div class="record-time">{{ rec.time_range }}</div>
            </div>
            <span class="record-size">{{ rec.size }}</span>
          </div>
        </div>
      </div>
    </div>

    <!-- 录像回放弹窗 -->
    <el-dialog v-model="playbackVisible" title="录像回放" width="700px" destroy-on-close>
      <div class="playback-content">
        <div class="playback-placeholder">
          <el-icon :size="64" color="#4A6070"><VideoPlay /></el-icon>
          <div style="margin-top:12px;color:var(--text-secondary)">{{ playbackCamera?.name }} - 录像回放</div>
        </div>
        <div class="playback-controls">
          <el-slider v-model="playbackProgress" :show-tooltip="false" />
          <div class="playback-time">
            <span>{{ formatTime(playbackProgress * 3.6) }}</span>
            <span>03:36:00</span>
          </div>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { VideoCamera, Camera, VideoPlay, FullScreen } from '@element-plus/icons-vue'

// 筛选
const filter = reactive({ region: '', village: '', farmer: '', plot: '' })
const regionOptions = [
  { label: '信丰县', value: 'xinfeng' },
  { label: '安远县', value: 'anyuan' },
  { label: '寻乌县', value: 'xunwu' },
  { label: '瑞金市', value: 'ruijin' }
]
const villageOptions = [
  { label: '大塘埠镇', value: 'datang' },
  { label: '嘉定镇', value: 'jiading' },
  { label: '新龙乡', value: 'xinlong' }
]
const farmerOptions = [
  { label: '张三', value: 'zhangsan' },
  { label: '李四', value: 'lisi' },
  { label: '王五', value: 'wangwu' }
]
const plotOptions = [
  { label: 'A区果园', value: 'A' },
  { label: 'B区果园', value: 'B' },
  { label: 'C区果园', value: 'C' }
]

// 分屏
const gridMode = ref(16)

// 摄像头数据
interface CameraItem {
  id: number
  name: string
  location: string
  status: 'online' | 'offline' | 'warning'
}

const allCameras = ref<CameraItem[]>([])
const selectedCamera = ref<number | null>(null)

const onlineCount = computed(() => allCameras.value.filter(c => c.status === 'online').length)
const offlineCount = computed(() => allCameras.value.filter(c => c.status === 'offline').length)
const warningCount = computed(() => allCameras.value.filter(c => c.status === 'warning').length)

const displayCameras = computed(() => {
  const cams = allCameras.value
  const needed = gridMode.value
  if (cams.length >= needed) return cams.slice(0, needed)
  // 补齐空位
  const padded = [...cams]
  for (let i = cams.length; i < needed; i++) {
    padded.push({ id: -(i + 1), name: `未分配 ${i + 1}`, location: '-', status: 'offline' as const })
  }
  return padded
})

function handleGridChange() {
  selectedCamera.value = null
}

function statusTagType(status: string) {
  if (status === 'online') return 'success'
  if (status === 'warning') return 'warning'
  return 'danger'
}

function statusLabel(status: string) {
  if (status === 'online') return '在线'
  if (status === 'warning') return '异常'
  return '离线'
}

// 云端录像
const cloudRecords = ref([
  { id: 1, camera: '1号摄像头', time_range: '2026-06-06 08:00~12:00', size: '2.3GB' },
  { id: 2, camera: '2号摄像头', time_range: '2026-06-06 08:00~12:00', size: '1.8GB' },
  { id: 3, camera: '3号摄像头', time_range: '2026-06-05 14:00~18:00', size: '2.1GB' },
  { id: 4, camera: '5号摄像头', time_range: '2026-06-05 08:00~12:00', size: '1.5GB' }
])

// 录像回放
const playbackVisible = ref(false)
const playbackCamera = ref<CameraItem | null>(null)
const playbackProgress = ref(0)

function openPlayback(cam: CameraItem) {
  playbackCamera.value = cam
  playbackProgress.value = 0
  playbackVisible.value = true
}

function playRecord(rec: any) {
  playbackCamera.value = { id: rec.id, name: rec.camera, location: '', status: 'online' }
  playbackProgress.value = 0
  playbackVisible.value = true
}

function formatTime(seconds: number) {
  const h = Math.floor(seconds / 3600)
  const m = Math.floor((seconds % 3600) / 60)
  const s = Math.floor(seconds % 60)
  return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
}

function captureCamera(cam: CameraItem) {
  ElMessage.success(`已抓拍 ${cam.name} 当前画面`)
}

function fullscreenCamera(cam: CameraItem) {
  ElMessage.info(`全屏查看 ${cam.name}`)
}

function loadCameras() {
  // 模拟数据
  allCameras.value = [
    { id: 1, name: '1号摄像头', location: '信丰县·大塘埠镇·A区', status: 'online' },
    { id: 2, name: '2号摄像头', location: '信丰县·大塘埠镇·B区', status: 'online' },
    { id: 3, name: '3号摄像头', location: '信丰县·嘉定镇·A区', status: 'online' },
    { id: 4, name: '4号摄像头', location: '安远县·新龙乡·A区', status: 'warning' },
    { id: 5, name: '5号摄像头', location: '安远县·新龙乡·B区', status: 'online' },
    { id: 6, name: '6号摄像头', location: '寻乌县·文峰乡·A区', status: 'offline' },
    { id: 7, name: '7号摄像头', location: '寻乌县·文峰乡·B区', status: 'online' },
    { id: 8, name: '8号摄像头', location: '瑞金市·叶坪乡·A区', status: 'online' },
    { id: 9, name: '9号摄像头', location: '瑞金市·叶坪乡·B区', status: 'online' },
    { id: 10, name: '10号摄像头', location: '信丰县·大塘埠镇·C区', status: 'online' },
    { id: 11, name: '11号摄像头', location: '安远县·新龙乡·C区', status: 'offline' },
    { id: 12, name: '12号摄像头', location: '寻乌县·文峰乡·C区', status: 'online' },
    { id: 13, name: '13号摄像头', location: '瑞金市·叶坪乡·C区', status: 'online' },
    { id: 14, name: '14号摄像头', location: '信丰县·嘉定镇·B区', status: 'warning' },
    { id: 15, name: '15号摄像头', location: '安远县·新龙乡·D区', status: 'online' },
    { id: 16, name: '16号摄像头', location: '寻乌县·文峰乡·D区', status: 'online' }
  ]
}

onMounted(() => {
  loadCameras()
})
</script>

<style scoped>
.monitor-live {
  animation: pageFadeIn 0.35s ease;
}

.main-content {
  display: flex;
  gap: 16px;
}

/* 摄像头网格 */
.camera-grid {
  flex: 1;
  display: grid;
  gap: 8px;
  min-height: 500px;
  align-content: start;
}
.camera-grid.grid-1 { grid-template-columns: 1fr; }
.camera-grid.grid-4 { grid-template-columns: repeat(2, 1fr); }
.camera-grid.grid-9 { grid-template-columns: repeat(3, 1fr); }
.camera-grid.grid-16 { grid-template-columns: repeat(4, 1fr); }

.camera-cell {
  background: #0F1F3A;
  border: 1px solid rgba(30, 90, 170, 0.15);
  border-radius: 6px;
  position: relative;
  overflow: hidden;
  cursor: pointer;
  transition: border-color 0.2s;
  min-height: 120px;
}
.camera-cell:hover {
  border-color: var(--accent);
}
.camera-cell.is-selected {
  border-color: var(--accent);
  box-shadow: 0 0 0 1px var(--accent);
}
.camera-cell.is-offline .camera-placeholder {
  opacity: 0.4;
}

.camera-placeholder {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  position: relative;
  background: linear-gradient(135deg, #0A1628 0%, #0F1F3A 100%);
}
.camera-label {
  margin-top: 8px;
  font-size: 13px;
  color: var(--text-secondary);
}
.camera-status-dot {
  position: absolute;
  top: 8px;
  right: 8px;
  width: 8px;
  height: 8px;
  border-radius: 50%;
}
.camera-status-dot.online { background: #67C23A; box-shadow: 0 0 6px rgba(103, 194, 58, 0.6); }
.camera-status-dot.offline { background: #909399; }
.camera-status-dot.warning { background: #E6A23C; box-shadow: 0 0 6px rgba(230, 162, 60, 0.6); }

.camera-toolbar {
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  display: flex;
  justify-content: center;
  gap: 6px;
  padding: 6px;
  background: rgba(10, 22, 40, 0.85);
  opacity: 0;
  transition: opacity 0.2s;
}
.camera-cell:hover .camera-toolbar {
  opacity: 1;
}
.camera-toolbar .el-button {
  background: rgba(30, 90, 170, 0.3) !important;
  border-color: transparent !important;
  color: var(--text-primary) !important;
}
.camera-toolbar .el-button:hover {
  background: var(--accent) !important;
  color: #fff !important;
}

/* 右侧设备面板 */
.device-panel {
  width: 280px;
  flex-shrink: 0;
  background: var(--bg-white);
  border-radius: 8px;
  padding: 16px;
  border: 1px solid var(--border-light);
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.2);
  max-height: calc(100vh - 200px);
  overflow-y: auto;
}

.panel-title {
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 12px;
}

.device-summary {
  display: flex;
  gap: 12px;
  margin-bottom: 16px;
}
.summary-item {
  flex: 1;
  text-align: center;
  padding: 10px 0;
  border-radius: 6px;
  background: rgba(10, 22, 40, 0.5);
}
.summary-item .summary-count {
  display: block;
  font-size: 22px;
  font-weight: 700;
}
.summary-item .summary-label {
  font-size: 12px;
  color: var(--text-secondary);
  margin-top: 2px;
}
.summary-item.online .summary-count { color: #67C23A; }
.summary-item.offline .summary-count { color: var(--text-secondary); }
.summary-item.warning .summary-count { color: #E6A23C; }

.device-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.device-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 10px;
  border-radius: 6px;
  cursor: pointer;
  transition: background 0.2s;
}
.device-item:hover, .device-item.is-selected {
  background: rgba(30, 90, 170, 0.12);
}
.device-status-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  flex-shrink: 0;
}
.device-status-dot.online { background: #67C23A; }
.device-status-dot.offline { background: #909399; }
.device-status-dot.warning { background: #E6A23C; }
.device-info { flex: 1; min-width: 0; }
.device-name { font-size: 13px; color: var(--text-primary); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.device-location { font-size: 11px; color: var(--text-secondary); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

/* 云端录像 */
.record-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.record-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 10px;
  border-radius: 6px;
  cursor: pointer;
  transition: background 0.2s;
  color: var(--text-regular);
}
.record-item:hover {
  background: rgba(30, 90, 170, 0.12);
}
.record-info { flex: 1; min-width: 0; }
.record-name { font-size: 13px; color: var(--text-primary); }
.record-time { font-size: 11px; color: var(--text-secondary); }
.record-size { font-size: 12px; color: var(--text-secondary); }

/* 录像回放弹窗 */
.playback-content {
  background: #0A1628;
  border-radius: 6px;
  overflow: hidden;
}
.playback-placeholder {
  height: 360px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #0A1628, #0F1F3A);
}
.playback-controls {
  padding: 12px 20px 16px;
}
.playback-time {
  display: flex;
  justify-content: space-between;
  font-size: 12px;
  color: var(--text-secondary);
  margin-top: 4px;
}

@media (max-width: 1366px) {
  .device-panel { width: 240px; }
}
</style>
