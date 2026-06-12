export function unwrapApiData(payload: any) {
  if (payload?.data?.data !== undefined && (payload.data.code !== undefined || payload.data.success !== undefined)) {
    return payload.data.data
  }
  if (payload?.data !== undefined && (payload.code !== undefined || payload.success !== undefined)) {
    return payload.data
  }
  return payload?.data ?? payload
}
