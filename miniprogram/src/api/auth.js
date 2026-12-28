import { request } from '../utils/request'

export function wechatLogin(code) {
  return request({
    url: '/auth/wechat/login',
    method: 'POST',
    data: { code },
    auth: false,
  })
}

export function sendSmsCode(payload) {
  return request({
    url: '/auth/sms/send',
    method: 'POST',
    data: payload,
    auth: false,
  })
}

export function bindPhone(payload) {
  return request({
    url: '/auth/wechat/bind-phone',
    method: 'POST',
    data: payload,
    auth: false,
  })
}

export function getMe() {
  return request({
    url: '/auth/me',
  })
}
