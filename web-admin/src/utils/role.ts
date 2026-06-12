export type RoleKey = 'farmer' | 'merchant' | 'technician' | 'admin'

export interface RoleOption {
  key: RoleKey
  label: string
  subtitle: string
  defaultPath: string
}

export interface RoleMenuItem {
  path: string
  title: string
  icon: string
  children?: RoleMenuItem[]
}

export const ROLE_STORAGE_KEY = 'czmj_active_role'

export const roleOptions: RoleOption[] = [
  {
    key: 'farmer',
    label: '农户端',
    subtitle: '果园检测、诊断建议、农事任务',
    defaultPath: '/farmer/dashboard'
  },
  {
    key: 'merchant',
    label: '商户端',
    subtitle: '批次质检、采购筛选、报告导出',
    defaultPath: '/merchant/dashboard'
  },
  {
    key: 'technician',
    label: '技术运维端',
    subtitle: '模型状态、接口健康、异常排查',
    defaultPath: '/technician/dashboard'
  },
  {
    key: 'admin',
    label: '平台管理端',
    subtitle: '用户、监管、审核与系统配置',
    defaultPath: '/dashboard'
  }
]

export const roleLabels = roleOptions.reduce((map, item) => {
  map[item.key] = item.label
  return map
}, {} as Record<RoleKey, string>)

export function isRoleKey(value: unknown): value is RoleKey {
  return ['farmer', 'merchant', 'technician', 'admin'].includes(String(value))
}

export function getStoredRole(): RoleKey {
  const stored = localStorage.getItem(ROLE_STORAGE_KEY)
  return isRoleKey(stored) ? stored : 'admin'
}

export function getDefaultRolePath(role: RoleKey) {
  return roleOptions.find(item => item.key === role)?.defaultPath || '/dashboard'
}

export const roleMenus: Record<RoleKey, RoleMenuItem[]> = {
  farmer: [
    { path: '/farmer/dashboard', title: '农户工作台', icon: 'DataBoard' },
    { path: '/farmer/detect', title: '脐橙 AI 检测', icon: 'Camera' },
    { path: '/farmer/history', title: '检测历史', icon: 'Clock' },
    { path: '/farmer/products/create', title: '货源上架', icon: 'UploadFilled' },
    { path: '/farmer/products', title: '我的货源', icon: 'Goods' },
    { path: '/farmer/orders', title: '订单管理', icon: 'Tickets' },
    { path: '/farmer/orchards', title: '果园信息', icon: 'Place' },
    { path: '/farmer/help', title: '技术求助', icon: 'Service' }
  ],
  merchant: [
    { path: '/merchant/dashboard', title: '商户工作台', icon: 'DataAnalysis' },
    { path: '/merchant/market', title: '货源市场', icon: 'ShoppingCart' },
    { path: '/merchant/orders', title: '采购订单', icon: 'Tickets' },
    { path: '/merchant/reports', title: '质检报告', icon: 'Document' },
    { path: '/merchant/trace', title: '溯源查看', icon: 'LocationInformation' }
  ],
  technician: [
    { path: '/technician/dashboard', title: '运维工作台', icon: 'Monitor' },
    { path: '/technician/model-status', title: '模型状态', icon: 'Cpu' },
    { path: '/technician/api-status', title: '接口状态', icon: 'Connection' },
    { path: '/technician/cameras', title: '摄像头状态', icon: 'VideoCamera' },
    { path: '/technician/inspection/tasks', title: '巡检任务', icon: 'List' },
    { path: '/technician/inspection/logs', title: '巡检日志', icon: 'Tickets' },
    { path: '/technician/feedback', title: '异常记录', icon: 'ChatDotRound' },
    { path: '/technician/logs', title: '系统日志', icon: 'Document' }
  ],
  admin: [
    { path: '/dashboard', title: '数据总览', icon: 'DataAnalysis' },
    { path: '/users', title: '用户管理', icon: 'User' },
    { path: '/pest', title: '病虫害监管', icon: 'Warning' },
    {
      path: 'smart-monitor',
      title: '实时智能监管',
      icon: 'Monitor',
      children: [
        { path: '/monitor-live', title: '实时画面监控', icon: 'VideoCamera' },
        { path: '/detect-image', title: '图片AI检测', icon: 'Picture' },
        { path: '/detect-video', title: '视频AI检测', icon: 'Film' },
        { path: '/monitor-realtime', title: '在线实时监测', icon: 'Odometer' }
      ]
    },
    { path: '/quality', title: '品质监管', icon: 'Medal' },
    { path: '/review', title: '内容审核', icon: 'DocumentChecked' },
    { path: '/orders', title: '订单监管', icon: 'ShoppingCart' },
    { path: '/prediction', title: '智能预测', icon: 'TrendCharts' },
    { path: '/config', title: '系统配置', icon: 'Setting' }
  ]
}
