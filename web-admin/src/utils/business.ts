export const PRODUCT_STATUS = {
  draft: '草稿',
  on_shelf: '已上架',
  off_shelf: '已下架',
  sold_out: '已售罄'
} as const

export const ORDER_STATUS = {
  pending_confirm: '待确认',
  pending_delivery: '待发货',
  shipping: '运输中',
  completed: '已完成',
  cancelled: '已取消',
  aftersale: '售后中'
} as const

export const INSPECTION_STATUS = {
  pending: '待处理',
  processing: '处理中',
  completed: '已完成',
  cancelled: '已取消'
} as const

export const CAMERA_STATUS = {
  online: '在线',
  offline: '离线',
  abnormal: '异常'
} as const

export function productStatusType(status?: string) {
  if (status === 'on_shelf') return 'success'
  if (status === 'draft') return 'info'
  if (status === 'sold_out') return 'danger'
  return 'warning'
}

export function orderStatusType(status?: string) {
  if (status === 'completed') return 'success'
  if (status === 'cancelled') return 'info'
  if (status === 'aftersale') return 'danger'
  if (status === 'shipping') return 'warning'
  return 'primary'
}

export function inspectionStatusType(status?: string) {
  if (status === 'completed') return 'success'
  if (status === 'cancelled') return 'info'
  if (status === 'processing') return 'warning'
  return 'primary'
}

export function cameraStatusType(status?: string) {
  if (status === 'online') return 'success'
  if (status === 'offline') return 'info'
  return 'danger'
}

export function priorityType(priority?: string) {
  if (priority === 'high') return 'danger'
  if (priority === 'medium') return 'warning'
  return 'info'
}

export function isHighRiskProduct(product: any) {
  const text = `${product?.risk_level || ''}${product?.quality_grade || ''}${product?.disease_status || ''}${product?.disease_type || ''}`
  return text.includes('高') || text.includes('劣') || text.includes('严重')
}

export function money(value: number | string | undefined) {
  const num = Number(value || 0)
  return `¥${num.toFixed(2)}`
}
