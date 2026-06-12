import axios from 'axios'
import type { AxiosInstance, InternalAxiosRequestConfig, AxiosResponse } from 'axios'
import { ElMessage } from 'element-plus'
import router from '@/router'

// 创建Axios实例
const http: AxiosInstance = axios.create({
    baseURL: '/api',
    timeout: 15000,
    headers: { 'Content-Type': 'application/json' }
})

// 请求拦截器：自动附加Token
http.interceptors.request.use(
    (config: InternalAxiosRequestConfig) => {
        const token = localStorage.getItem('admin_token')
        if (token) {
            config.headers.Authorization = `Bearer ${token}`
        }
        return config
    },
    (error) => Promise.reject(error)
)

// 响应拦截器：401自动跳转登录
http.interceptors.response.use(
    (response: AxiosResponse) => response.data,
    (error) => {
        if (error.response?.status === 401) {
            localStorage.removeItem('admin_token')
            router.push('/login')
            ElMessage.error('登录已过期，请重新登录')
        } else {
            const msg = error.response?.data?.message || error.message || '请求失败'
            ElMessage.error(msg)
        }
        return Promise.reject(error)
    }
)

/* ===== 认证接口 ===== */
export const authApi = {
    // 管理员登录
    login(data: { username: string; password: string }) {
        return http.post('/auth/login', { ...data, role: 'admin' })
    },
    // 获取当前用户信息
    getProfile() {
        return http.get('/auth/profile')
    }
}

/* ===== 仪表盘接口 ===== */
export const dashboardApi = {
    // 获取仪表盘数据
    getData() {
        return http.get('/admin/dashboard')
    }
}

/* ===== 用户管理接口 ===== */
export const userApi = {
    // 获取用户列表
    getList(params: { role?: string; status?: string; keyword?: string; page: number; pageSize: number }) {
        return http.get('/admin/users', { params })
    },
    // 更新用户信息
    update(id: number, data: any) {
        return http.put(`/admin/users/${id}`, data)
    },
    // 更新用户状态
    updateStatus(id: number, status: string) {
        return http.put(`/admin/users/${id}/status`, { status })
    },
    // 获取用户操作日志
    getLogs(id: number) {
        return http.get(`/admin/users/${id}/logs`)
    }
}

/* ===== 病虫害接口 ===== */
export const pestApi = {
    // 获取知识库列表
    getKnowledge(params: { keyword?: string; page: number; pageSize: number }) {
        return http.get('/pest/knowledge', { params })
    },
    // 新增知识
    addKnowledge(data: any) {
        return http.post('/pest/knowledge', data)
    },
    // 更新知识
    updateKnowledge(id: number, data: any) {
        return http.put(`/pest/knowledge/${id}`, data)
    },
    // 删除知识
    deleteKnowledge(id: number) {
        return http.delete(`/pest/knowledge/${id}`)
    },
    // 获取统计
    getStatistics() {
        return http.get('/pest/statistics')
    },
    // 获取区域分布
    getDistribution() {
        return http.get('/pest/distribution')
    },
    // 获取区域热力图数据
    getAreaHeatmap() {
        return http.get('/pest/region-stats')
    },
    // 获取趋势
    getTrend() {
        return http.get('/pest/trend')
    },
    // 获取按病害类型分类的趋势
    getTrendByType() {
        return http.get('/pest/trend')
    },
    // 获取季节病虫害风险分析
    getSeasonAnalysis() {
        return http.get('/pest/season-analysis')
    }
}

/* ===== 检测记录接口 ===== */
export const detectionApi = {
    // 统一多模型图片分析
    analyzeImage(formData: FormData) {
        return http.post('/detection/analyze', formData, {
            headers: { 'Content-Type': 'multipart/form-data' },
            timeout: 60000
        })
    },
    // 新版检测记录列表
    getDetectionRecords(params: { type?: string; user_id?: number; page?: number; pageSize?: number }) {
        return http.get('/detection/records', { params })
    },
    // 新版检测记录详情
    getDetectionRecordDetail(id: number, params?: { type?: string }) {
        return http.get(`/detection/records/${id}`, { params })
    },
    // 获取检测记录
    getRecords(params: { type?: string; user_id?: number; page: number; pageSize: number }) {
        return http.get('/detection/records', { params })
    },
    // 获取图片检测记录
    getImageRecords(params?: any) {
        return http.get('/detect/image/records', { params })
    },
    // 获取记录详情
    getDetail(id: number) {
        return http.get(`/detection/records/${id}`)
    },
    // 标记异常
    flagRecord(id: number, isAnomalous: boolean) {
        return http.put(`/detection/records/${id}/flag`, { is_anomalous: isAnomalous })
    },
    // 获取果型大小分布
    getFruitSize() {
        return http.get('/detect/quality-stats')
    },
    // 获取甜度预测
    getSweetness() {
        return http.get('/detect/sweetness-stats')
    },
    // 生成检测报告
    generateReport(data?: any) {
        return http.post('/detect/generate-report', data || {})
    },
    // 导出最近20条有效检测记录 Excel
    exportRecentReport() {
        return http.get('/detection/export-recent', { responseType: 'blob', timeout: 60000 })
    },
    // 有效检测记录，供商品上架关联 AI 质检依据
    getValidRecords(params?: { limit?: number; user_id?: number }) {
        return http.get('/detection/valid-records', { params })
    }
}

/* ===== 果园接口 ===== */
export const orchardApi = {
    getList() {
        return http.get('/orchards')
    },
    create(data: any) {
        return http.post('/orchards', data)
    },
    update(id: number | string, data: any) {
        return http.put(`/orchards/${id}`, data)
    },
    getDetail(id: number | string) {
        return http.get(`/orchards/${id}`)
    }
}

/* ===== orange_date 接口 ===== */
export const orangeDateApi = {
    // orange_date 专用图像分析接口
    analyzeImage(formData: FormData) {
        return http.post('/orange-date/analyze', formData, {
            headers: { 'Content-Type': 'multipart/form-data' },
            timeout: 60000
        })
    }
}

/* ===== 商品审核接口 ===== */
export const productApi = {
    // 获取商品列表
    getList(params: { type?: string; status?: string; page: number; pageSize: number }) {
        return http.get('/products', { params })
    },
    // 审核商品
    review(id: number, data: { status: string; review_note?: string }) {
        return http.put(`/admin/products/${id}/review`, data)
    }
}

/* ===== 订单接口 ===== */
export const orderApi = {
    // 获取订单列表
    getList(params: { status?: string; page: number; pageSize: number }) {
        return http.get('/admin/orders', { params })
    },
    // 处理纠纷
    handleDispute(id: number, data: { status: string; note?: string }) {
        return http.put(`/admin/orders/${id}/dispute`, data)
    }
}

/* ===== 告警与监测接口 ===== */
export const alertApi = {
    getRealtime() {
        return http.get('/alert/realtime')
    },
    getStats() {
        return http.get('/alert/stats')
    },
    getList(params?: any) {
        return http.get('/alert/list', { params })
    }
}

/* ===== 运维接口 ===== */
export const maintenanceApi = {
    getStats() {
        return http.get('/maintenance/stats')
    },
    getDevices(params?: any) {
        return http.get('/maintenance/devices', { params })
    },
    getWorkorders(params?: any) {
        return http.get('/maintenance/workorders', { params })
    },
    getInspections(params?: any) {
        return http.get('/maintenance/inspections', { params })
    },
    getLedger(params?: any) {
        return http.get('/maintenance/ledger', { params })
    }
}

/* ===== 技术运维状态接口 ===== */
export const opsApi = {
    getStatus() {
        return http.get('/ops/status')
    },
    getModelStatus() {
        return http.get('/ops/model-status')
    },
    getDatasetStatus() {
        return http.get('/ops/dataset-status')
    },
    getLogs() {
        return http.get('/ops/logs')
    },
    getInvalidRecords() {
        return http.get('/ops/invalid-records')
    }
}

/* ===== 多角色货源市场与订单接口 ===== */
export const marketApi = {
    getProducts(params?: any) {
        return http.get('/market/products', { params })
    },
    getProduct(id: string) {
        return http.get(`/market/products/${id}`)
    },
    getFarmerProducts(params?: any) {
        return http.get('/farmer/products', { params })
    },
    createFarmerProduct(data: any) {
        return http.post('/farmer/products', data)
    },
    updateFarmerProduct(id: string, data: any) {
        return http.put(`/farmer/products/${id}`, data)
    },
    onShelfProduct(id: string) {
        return http.post(`/farmer/products/${id}/on-shelf`)
    },
    offShelfProduct(id: string) {
        return http.post(`/farmer/products/${id}/off-shelf`)
    },
    createMerchantOrder(data: any) {
        return http.post('/merchant/orders', data)
    },
    getMerchantOrders(params?: any) {
        return http.get('/merchant/orders', { params })
    },
    getMerchantOrder(id: string) {
        return http.get(`/merchant/orders/${id}`)
    },
    cancelMerchantOrder(id: string, data?: any) {
        return http.post(`/merchant/orders/${id}/cancel`, data || {})
    },
    confirmReceipt(id: string, data?: any) {
        return http.post(`/merchant/orders/${id}/confirm-receipt`, data || {})
    },
    getFarmerOrders(params?: any) {
        return http.get('/farmer/orders', { params })
    },
    getFarmerOrder(id: string) {
        return http.get(`/farmer/orders/${id}`)
    },
    confirmFarmerOrder(id: string, data?: any) {
        return http.post(`/farmer/orders/${id}/confirm`, data || {})
    },
    rejectFarmerOrder(id: string, data?: any) {
        return http.post(`/farmer/orders/${id}/reject`, data || {})
    },
    shipFarmerOrder(id: string, data?: any) {
        return http.post(`/farmer/orders/${id}/ship`, data || {})
    }
}

/* ===== 摄像头与巡检接口 ===== */
export const cameraInspectionApi = {
    getCameras(params?: any) {
        return http.get('/ops/cameras', { params })
    },
    getCamera(id: string) {
        return http.get(`/ops/cameras/${id}`)
    },
    markCameraRepaired(id: string) {
        return http.post(`/ops/cameras/${id}/mark-repaired`)
    },
    getInspectionTasks(params?: any) {
        return http.get('/ops/inspection-tasks', { params })
    },
    createInspectionTask(data: any) {
        return http.post('/ops/inspection-tasks', data)
    },
    startInspectionTask(id: string) {
        return http.post(`/ops/inspection-tasks/${id}/start`)
    },
    completeInspectionTask(id: string, data?: any) {
        return http.post(`/ops/inspection-tasks/${id}/complete`, data || {})
    },
    cancelInspectionTask(id: string) {
        return http.post(`/ops/inspection-tasks/${id}/cancel`)
    },
    getInspectionLogs(params?: any) {
        return http.get('/ops/inspection-logs', { params })
    }
}

/* ===== Web 运维面板兜底配置 ===== */
export const opsLocalStatus = {
    dedupConfig: {
        captureInterval: 3000,
        minSaveInterval: 8000,
        recentCompareCount: 5,
        imageSimilarity: 0.9,
        hashDistance: 8,
        ssim: 0.88,
        mainIou: 0.8,
        avgIou: 0.75,
        confidenceDiff: 0.15
    },
    modelPaths: {
        orangeDateDetection: 'backend/models/orange_date/orange_date_det_best.pt',
        orangeDateSegmentation: 'backend/models/orange_date/orange_date_seg_best.pt',
        orangeDateFruitClassifier: 'backend/models/orange_date/orange_date_fruit_cls_best.pt',
        orangeDateLeafClassifier: 'backend/models/orange_date/orange_date_leaf_cls_best.pt'
    },
    datasetRoot: 'backend/dataset/orange_date'
}

/* ===== 预测接口 ===== */
export const predictionApi = {
    // 产量预测
    getProduction() {
        return http.get('/prediction/production')
    },
    // 价格预测
    getPrice() {
        return http.get('/prediction/price')
    },
    // 病虫害预测
    getPest() {
        return http.get('/prediction/pest')
    },
    // 风险预测
    getRisk() {
        return http.get('/prediction/risk')
    }
}

/* ===== 配置接口 ===== */
export const configApi = {
    // 获取配置
    getConfig() {
        return http.get('/config')
    },
    // 更新配置
    updateConfig(items: Array<{ key: string; value: string }>) {
        return http.put('/config', { items })
    }
}

export default http
