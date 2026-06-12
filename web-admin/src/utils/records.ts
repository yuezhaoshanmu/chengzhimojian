export interface NormalizedDetectionRecord {
  id: number | string
  createdAt: string
  objectType: string
  objectLabel: string
  diagnosisType: string
  qualityGrade: string
  maturity: string
  sizeGrade: string
  riskLevel: string
  confidence: number
  detectionCount: number
  advice: string
  imageUrl: string
  annotatedUrl: string
  raw: any
}

const invalidKeywords = ['未检测到目标', '请调整光线', '请调整距离', '请调整角度', '请调整']

function unwrapApiData(payload: any) {
  if (payload?.data?.data !== undefined && (payload.data.code !== undefined || payload.data.success !== undefined)) {
    return payload.data.data
  }
  if (payload?.data !== undefined && (payload.code !== undefined || payload.success !== undefined)) {
    return payload.data
  }
  return payload?.data ?? payload
}

export function rawResultOf(record: any) {
  const raw = record?.rawResult || record?.raw_result || record?.raw_result_json || {}
  if (typeof raw === 'string') {
    try {
      return JSON.parse(raw)
    } catch {
      return {}
    }
  }
  return raw || {}
}

export function preferredImageUrl(record: any) {
  const raw = rawResultOf(record)
  const value =
    record?.annotatedUrl ||
    record?.annotated_image_url ||
    raw?.annotated_image_url ||
    raw?.result_image_url ||
    raw?.output_image_url ||
    record?.result_image_url ||
    record?.output_image_url ||
    record?.originalUrl ||
    record?.original_image_url ||
    raw?.original_image_url ||
    record?.image_url ||
    record?.image ||
    raw?.image_url ||
    record?.file_path

  return formatUrl(value)
}

export function formatUrl(path?: string) {
  if (!path) return ''
  if (/^(https?:|blob:|data:)/.test(path)) return path
  return path.startsWith('/') ? path : `/${path}`
}

export function isValidHistoryRecord(record: any) {
  if (!record) return false
  const raw = rawResultOf(record)
  const success = record.success ?? raw.success
  const status = record.status ?? raw.status
  const hasTarget = record.has_target ?? raw.has_target
  const shouldSave = record.should_save ?? raw.should_save
  const detections = record.detections || raw.detections || record.bbox || record.bbox_json || []
  const objectType = record.object_type || raw.object_type
  const diagnosis = record.diagnosis || raw.diagnosis

  if (success === false) return false
  if (status === 'no_target') return false
  if (hasTarget === false) return false
  if (shouldSave === false) return false
  if (!Array.isArray(detections) || detections.length === 0) return false
  if (objectType === 'unknown' || objectType === 'unidentified') return false
  if (!diagnosis) return false

  const message = record.message || raw.message || ''
  const diseaseType = typeof diagnosis === 'object' ? diagnosis.disease_type || '' : ''
  if (invalidKeywords.some(keyword => message.includes(keyword) || diseaseType.includes(keyword))) {
    return false
  }

  return Boolean(preferredImageUrl(record))
}

export function extractRecords(payload: any): any[] {
  const data = unwrapApiData(payload)
  if (Array.isArray(data)) return data
  if (Array.isArray(data?.records)) return data.records
  if (Array.isArray(data?.items)) return data.items
  if (Array.isArray(data?.list)) return data.list
  return []
}

export function extractTotal(payload: any) {
  const data = unwrapApiData(payload)
  return Number(data?.total || data?.count || extractRecords(payload).length || 0)
}

export function normalizeDetectionRecord(record: any): NormalizedDetectionRecord {
  const raw = rawResultOf(record)
  const diagnosis = record?.diagnosis || raw?.diagnosis || {}
  const summary = record?.summary || raw?.summary || {}
  const prediction = record?.prediction || raw?.prediction || {}
  const detections = record?.detections || raw?.detections || record?.bbox || record?.bbox_json || []
  const confidence = Number(
    diagnosis?.confidence ??
    record?.confidence ??
    summary?.confidence ??
    prediction?.confidence ??
    0
  )
  const annotatedUrl = preferredImageUrl(record)

  return {
    id: record?.id || raw?.id || raw?.record_id || '-',
    createdAt: record?.created_at || raw?.created_at || record?.detectTime || '-',
    objectType: record?.object_type || raw?.object_type || prediction?.type || '',
    objectLabel: objectTypeLabel(record?.object_type || raw?.object_type || prediction?.type),
    diagnosisType: diagnosis?.disease_type || record?.disease_type || record?.pest_type || summary?.pest_type_zh || summary?.pest_type || '-',
    qualityGrade: diagnosis?.quality_grade || record?.quality_grade || summary?.quality_grade_zh || summary?.quality_grade || '-',
    maturity: diagnosis?.maturity || record?.ripeness || summary?.ripeness_zh || summary?.ripeness || '-',
    sizeGrade: diagnosis?.size_grade || record?.size_grade || summary?.size_grade_zh || summary?.size_grade || '-',
    riskLevel: diagnosis?.risk_level || record?.risk_level || prediction?.risk_level || summary?.risk_level || '-',
    confidence,
    detectionCount: Number(diagnosis?.disease_count ?? summary?.detection_count ?? detections.length ?? 0),
    advice: normalizeAdvice(raw?.advice || record?.advice || diagnosis?.suggestion || diagnosis?.advice),
    imageUrl: annotatedUrl,
    annotatedUrl,
    raw: record
  }
}

export function objectTypeLabel(type?: string) {
  if (type === 'orange' || type === 'fruit') return '脐橙'
  if (type === 'leaf') return '叶片'
  return type || '未识别'
}

export function normalizeAdvice(value: any) {
  if (Array.isArray(value)) return value.filter(Boolean).join('；')
  if (typeof value === 'string') return value
  return '建议复核标注图并结合果园现场情况处理。'
}

export function percent(value?: number) {
  const numberValue = Number(value || 0)
  if (numberValue <= 0) return '-'
  return `${Math.round(numberValue * 100)}%`
}

export function riskTagType(value?: string) {
  const text = value || ''
  if (['高', 'high', 'critical', '严重'].some(key => text.includes(key))) return 'danger'
  if (['中', 'medium', 'warning'].some(key => text.includes(key))) return 'warning'
  if (['低', 'low', '健康'].some(key => text.includes(key))) return 'success'
  return 'info'
}

export function qualityTagType(value?: string) {
  const text = value || ''
  if (['优', 'premium', 'A'].some(key => text.includes(key))) return 'success'
  if (['中', 'standard', 'B'].some(key => text.includes(key))) return 'warning'
  if (['次', '劣', 'substandard', 'C'].some(key => text.includes(key))) return 'danger'
  return 'info'
}

export function downloadBlob(blob: Blob, prefix = '橙智眸鉴_最近20次检测报告') {
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  const ts = new Date().toISOString().slice(0, 19).replace(/[-:T]/g, '')
  link.download = `${prefix}_${ts}.xlsx`
  link.click()
  URL.revokeObjectURL(url)
}
