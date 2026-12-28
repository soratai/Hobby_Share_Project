import axios from 'axios'
import { showToast } from 'vant'

const http = axios.create({
  baseURL: '/api/v1',
  timeout: 20000,
})

http.interceptors.request.use((config) => {
  const token = localStorage.getItem('ledger_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

http.interceptors.response.use(
  (response) => {
    const body = response.data
    if (body && typeof body === 'object' && 'code' in body) {
      if (body.code >= 400) {
        return Promise.reject(new Error(body.message || '请求失败'))
      }
      return body.data
    }
    return body
  },
  (error) => {
    const status = error.response?.status
    const detail = error.response?.data?.detail

    if (status === 401) {
      if (window.location.pathname !== '/login') {
        localStorage.removeItem('ledger_token')
        localStorage.removeItem('ledger_username')
        window.location.replace('/login')
      } else {
        showToast('手机号或密码错误')
      }
    } else if (detail) {
      showToast(typeof detail === 'string' ? detail : '请求参数有误')
    } else if (error.code === 'ECONNABORTED') {
      showToast('请求超时，请稍后重试')
    } else {
      showToast('网络异常，请稍后重试')
    }
    return Promise.reject(error)
  },
)

export default http
