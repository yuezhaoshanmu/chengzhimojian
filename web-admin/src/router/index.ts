import { createRouter, createWebHistory } from 'vue-router'
import type { RouteRecordRaw } from 'vue-router'
import { getDefaultRolePath, getStoredRole, isRoleKey, type RoleKey } from '@/utils/role'

const adminRoles: RoleKey[] = ['admin']
const farmerRoles: RoleKey[] = ['farmer']
const merchantRoles: RoleKey[] = ['merchant']
const technicianRoles: RoleKey[] = ['technician']

const routes: RouteRecordRaw[] = [
    {
        path: '/login',
        name: 'Login',
        component: () => import('@/views/Login.vue'),
        meta: { title: '管理员登录' }
    },
    {
        path: '/role-select',
        name: 'RoleSelect',
        component: () => import('@/views/role/RoleSelect.vue'),
        meta: { title: '选择工作台' }
    },
    {
        path: '/',
        component: () => import('@/views/Layout.vue'),
        redirect: () => getDefaultRolePath(getStoredRole()),
        children: [
            {
                path: 'dashboard',
                name: 'Dashboard',
                component: () => import('@/views/Dashboard.vue'),
                meta: { title: '数据总览', roles: adminRoles }
            },
            {
                path: 'users',
                name: 'Users',
                component: () => import('@/views/Users.vue'),
                meta: { title: '用户管理', roles: adminRoles }
            },
            {
                path: 'pest',
                name: 'PestMonitor',
                component: () => import('@/views/PestMonitor.vue'),
                meta: { title: '病虫害监管', roles: adminRoles }
            },
            {
                path: 'monitor-live',
                name: 'MonitorLive',
                component: () => import('@/views/MonitorLive.vue'),
                meta: { title: '实时画面监控', roles: adminRoles }
            },
            {
                path: 'detect-image',
                name: 'DetectImage',
                component: () => import('@/views/DetectImage.vue'),
                meta: { title: '图片AI检测', roles: adminRoles }
            },
            {
                path: 'detect-video',
                name: 'DetectVideo',
                component: () => import('@/views/DetectVideo.vue'),
                meta: { title: '视频AI检测', roles: adminRoles }
            },
            {
                path: 'monitor-realtime',
                name: 'MonitorRealtime',
                component: () => import('@/views/MonitorRealtime.vue'),
                meta: { title: '在线实时监测', roles: adminRoles }
            },
            {
                path: 'quality',
                name: 'Quality',
                component: () => import('@/views/Quality.vue'),
                meta: { title: '品质监管', roles: adminRoles }
            },
            {
                path: 'review',
                name: 'Review',
                component: () => import('@/views/Review.vue'),
                meta: { title: '内容审核', roles: adminRoles }
            },
            {
                path: 'orders',
                name: 'Orders',
                component: () => import('@/views/Orders.vue'),
                meta: { title: '订单监管', roles: adminRoles }
            },
            {
                path: 'prediction',
                name: 'Prediction',
                component: () => import('@/views/Prediction.vue'),
                meta: { title: '智能预测', roles: adminRoles }
            },
            {
                path: 'config',
                name: 'Config',
                component: () => import('@/views/Config.vue'),
                meta: { title: '系统配置', roles: adminRoles }
            },
            {
                path: 'farmer/dashboard',
                name: 'FarmerDashboard',
                component: () => import('@/views/role/FarmerDashboard.vue'),
                meta: { title: '农户工作台', roles: farmerRoles }
            },
            {
                path: 'farmer/orchards',
                name: 'FarmerOrchards',
                component: () => import('@/views/role/FarmerOrchards.vue'),
                meta: { title: '果园信息', roles: farmerRoles }
            },
            {
                path: 'farmer/detect',
                name: 'FarmerDetect',
                component: () => import('@/views/DetectImage.vue'),
                meta: { title: '脐橙 AI 检测', roles: farmerRoles }
            },
            {
                path: 'farmer/history',
                name: 'FarmerHistory',
                component: () => import('@/views/role/FarmerHistory.vue'),
                meta: { title: '检测历史', roles: farmerRoles }
            },
            {
                path: 'farmer/products',
                name: 'FarmerProducts',
                component: () => import('@/views/role/FarmerProducts.vue'),
                meta: { title: '我的货源', roles: farmerRoles }
            },
            {
                path: 'farmer/products/create',
                name: 'FarmerProductCreate',
                component: () => import('@/views/role/FarmerProductForm.vue'),
                meta: { title: '货源上架', roles: farmerRoles }
            },
            {
                path: 'farmer/products/edit/:id',
                name: 'FarmerProductEdit',
                component: () => import('@/views/role/FarmerProductForm.vue'),
                meta: { title: '编辑货源', roles: farmerRoles }
            },
            {
                path: 'farmer/orders',
                name: 'FarmerOrders',
                component: () => import('@/views/role/FarmerOrders.vue'),
                meta: { title: '订单管理', roles: farmerRoles }
            },
            {
                path: 'farmer/tasks',
                name: 'FarmerTasks',
                component: () => import('@/views/role/FarmerTasks.vue'),
                meta: { title: '农事任务', roles: farmerRoles }
            },
            {
                path: 'farmer/help',
                name: 'FarmerHelp',
                component: () => import('@/views/role/FarmerHelp.vue'),
                meta: { title: '技术求助', roles: farmerRoles }
            },
            {
                path: 'merchant/dashboard',
                name: 'MerchantDashboard',
                component: () => import('@/views/role/MerchantDashboard.vue'),
                meta: { title: '商户工作台', roles: merchantRoles }
            },
            {
                path: 'merchant/market',
                name: 'MerchantMarket',
                component: () => import('@/views/role/MerchantMarket.vue'),
                meta: { title: '货源市场', roles: merchantRoles }
            },
            {
                path: 'merchant/market/:id',
                name: 'MerchantProductDetail',
                component: () => import('@/views/role/MerchantProductDetail.vue'),
                meta: { title: '货源详情', roles: merchantRoles }
            },
            {
                path: 'merchant/orders',
                name: 'MerchantOrders',
                component: () => import('@/views/role/MerchantOrders.vue'),
                meta: { title: '采购订单', roles: merchantRoles }
            },
            {
                path: 'merchant/orders/:id',
                name: 'MerchantOrderDetail',
                component: () => import('@/views/role/MerchantOrders.vue'),
                meta: { title: '采购订单详情', roles: merchantRoles }
            },
            {
                path: 'merchant/batches',
                name: 'MerchantBatches',
                component: () => import('@/views/role/MerchantBatches.vue'),
                meta: { title: '批次采购', roles: merchantRoles }
            },
            {
                path: 'merchant/quality',
                name: 'MerchantQuality',
                component: () => import('@/views/role/MerchantQuality.vue'),
                meta: { title: '果品质检', roles: merchantRoles }
            },
            {
                path: 'merchant/reports',
                name: 'MerchantReports',
                component: () => import('@/views/role/MerchantReports.vue'),
                meta: { title: '质检报告', roles: merchantRoles }
            },
            {
                path: 'merchant/trace',
                name: 'MerchantTrace',
                component: () => import('@/views/role/MerchantTrace.vue'),
                meta: { title: '溯源信息', roles: merchantRoles }
            },
            {
                path: 'technician/dashboard',
                name: 'TechnicianDashboard',
                component: () => import('@/views/role/TechnicianDashboard.vue'),
                meta: { title: '技术运维工作台', roles: technicianRoles }
            },
            {
                path: 'technician/model-status',
                name: 'TechnicianModelStatus',
                component: () => import('@/views/role/TechnicianModelStatus.vue'),
                meta: { title: '模型运行状态', roles: technicianRoles }
            },
            {
                path: 'technician/api-status',
                name: 'TechnicianApiStatus',
                component: () => import('@/views/role/TechnicianApiStatus.vue'),
                meta: { title: '接口与实时检测', roles: technicianRoles }
            },
            {
                path: 'technician/cameras',
                name: 'TechnicianCameras',
                component: () => import('@/views/role/TechnicianCameras.vue'),
                meta: { title: '摄像头状态', roles: technicianRoles }
            },
            {
                path: 'technician/cameras/:id',
                name: 'TechnicianCameraDetail',
                component: () => import('@/views/role/TechnicianCameraDetail.vue'),
                meta: { title: '摄像头详情', roles: technicianRoles }
            },
            {
                path: 'technician/inspection/tasks',
                name: 'TechnicianInspectionTasks',
                component: () => import('@/views/role/TechnicianInspectionTasks.vue'),
                meta: { title: '巡检任务', roles: technicianRoles }
            },
            {
                path: 'technician/inspection/logs',
                name: 'TechnicianInspectionLogs',
                component: () => import('@/views/role/TechnicianInspectionLogs.vue'),
                meta: { title: '巡检日志', roles: technicianRoles }
            },
            {
                path: 'technician/logs',
                name: 'TechnicianLogs',
                component: () => import('@/views/role/TechnicianLogs.vue'),
                meta: { title: '系统日志', roles: technicianRoles }
            },
            {
                path: 'technician/feedback',
                name: 'TechnicianFeedback',
                component: () => import('@/views/role/TechnicianFeedback.vue'),
                meta: { title: '误识别反馈', roles: technicianRoles }
            },
            {
                path: 'technician/dataset',
                name: 'TechnicianDataset',
                component: () => import('@/views/role/TechnicianDataset.vue'),
                meta: { title: '数据集状态', roles: technicianRoles }
            },
            {
                path: 'technician/version',
                name: 'TechnicianVersion',
                component: () => import('@/views/role/TechnicianVersion.vue'),
                meta: { title: '模型版本', roles: technicianRoles }
            }
        ]
    },
    {
        path: '/:pathMatch(.*)*',
        redirect: '/login'
    }
]

const router = createRouter({
    history: createWebHistory(),
    routes
})

router.beforeEach((to, _from, next) => {
    const token = localStorage.getItem('admin_token')
    if (to.path !== '/login' && !token) {
        next('/login')
        return
    }
    if (to.path === '/login' && token) {
        next(getDefaultRolePath(getStoredRole()))
        return
    }

    const role = getStoredRole()
    const allowedRoles = to.meta.roles as RoleKey[] | undefined
    if (allowedRoles?.length && (!isRoleKey(role) || !allowedRoles.includes(role))) {
        next(getDefaultRolePath(role))
        return
    }

    next()
})

export default router
