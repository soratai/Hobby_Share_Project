const ACCESS_TOKEN_KEY = 'hobby_access_token'
const REFRESH_TOKEN_KEY = 'hobby_refresh_token'
const USER_KEY = 'hobby_user'

export function getToken() {
  return uni.getStorageSync(ACCESS_TOKEN_KEY) || ''
}

export function getRefreshToken() {
  return uni.getStorageSync(REFRESH_TOKEN_KEY) || ''
}

export function setAuth(data) {
  if (data.access_token) {
    uni.setStorageSync(ACCESS_TOKEN_KEY, data.access_token)
  }
  if (data.refresh_token) {
    uni.setStorageSync(REFRESH_TOKEN_KEY, data.refresh_token)
  }
}

export function setUser(user) {
  uni.setStorageSync(USER_KEY, user || null)
}

export function getUser() {
  return uni.getStorageSync(USER_KEY) || null
}

export function clearAuth() {
  uni.removeStorageSync(ACCESS_TOKEN_KEY)
  uni.removeStorageSync(REFRESH_TOKEN_KEY)
  uni.removeStorageSync(USER_KEY)
}

export function isLoggedIn() {
  return Boolean(getToken())
}

export function displayName(user) {
  if (!user) return ''
  return user.nickname || user.username || user.phone || '用户'
}
