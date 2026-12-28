import { API_BASE_URL } from '../config'
import {
  clearAuth,
  getRefreshToken,
  getToken,
  setAuth,
} from './auth'

let refreshingPromise = null

function extractMessage(body, fallback) {
  if (!body) return fallback
  if (typeof body.detail === 'string') return body.detail
  if (Array.isArray(body.detail) && body.detail[0] && body.detail[0].msg) {
    return body.detail[0].msg
  }
  if (typeof body.message === 'string' && body.message) return body.message
  return fallback
}

function redirectToLogin() {
  const pages = getCurrentPages()
  const current = pages[pages.length - 1]
  if (current && current.route === 'pages/login/index') return
  uni.reLaunch({ url: '/pages/login/index' })
}

export function refreshAccessToken() {
  const refreshToken = getRefreshToken()
  if (!refreshToken) {
    return Promise.reject(new Error('登录已过期'))
  }
  if (refreshingPromise) return refreshingPromise

  refreshingPromise = new Promise((resolve, reject) => {
    uni.request({
      url: `${API_BASE_URL}/auth/refresh`,
      method: 'POST',
      data: { refresh_token: refreshToken },
      header: { 'Content-Type': 'application/json' },
      success: (res) => {
        const body = res.data
        if (res.statusCode < 400 && body && body.data && body.data.access_token) {
          setAuth(body.data)
          resolve(body.data)
          return
        }
        reject(new Error('登录已过期，请重新登录'))
      },
      fail: () => reject(new Error('网络异常，请稍后重试')),
      complete: () => {
        refreshingPromise = null
      },
    })
  })
  return refreshingPromise
}

export function request(options) {
  const {
    url,
    method = 'GET',
    data,
    auth = true,
    retry = true,
  } = options

  return new Promise((resolve, reject) => {
    const token = getToken()
    const header = { 'Content-Type': 'application/json' }
    if (auth && token) {
      header.Authorization = `Bearer ${token}`
    }

    uni.request({
      url: `${API_BASE_URL}${url}`,
      method,
      data,
      header,
      success: async (res) => {
        const body = res.data

        if (res.statusCode === 401) {
          if (retry && getRefreshToken()) {
            try {
              await refreshAccessToken()
              const result = await request({ ...options, retry: false })
              resolve(result)
              return
            } catch (error) {
              clearAuth()
              redirectToLogin()
              reject(error)
              return
            }
          }
          clearAuth()
          redirectToLogin()
          reject(new Error('登录已过期，请重新登录'))
          return
        }

        if (res.statusCode >= 400) {
          reject(new Error(extractMessage(body, '请求失败')))
          return
        }

        if (body && typeof body === 'object' && 'code' in body) {
          if (body.code >= 400) {
            reject(new Error(body.message || '请求失败'))
            return
          }
          resolve(body.data)
          return
        }

        resolve(body)
      },
      fail: (error) => {
        reject(new Error((error && error.errMsg) || '网络异常，请稍后重试'))
      },
    })
  })
}
