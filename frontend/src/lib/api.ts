import axios from 'axios'

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000',
  timeout: 60_000,
})

api.interceptors.response.use(
  (resp) => {
    const payload = resp?.data
    if (payload && typeof payload === 'object' && 'code' in payload && (payload as any).code !== 200) {
      return Promise.reject(new Error((payload as any).message || '请求失败'))
    }
    return resp
  },
  (err) => {
    const msg =
      err?.response?.data?.message ||
      err?.response?.data?.detail?.message ||
      err?.message ||
      '网络异常，请重试'
    return Promise.reject(new Error(msg))
  }
)

export type ApiResponse<T> = { code: number; message: string; data: T }

