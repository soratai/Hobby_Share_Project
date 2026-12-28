import http from './http'

export const getCaptcha = () => http.get('/auth/captcha')

export const login = (data) => http.post('/auth/login', data)

export const sendLoginSms = (data) => http.post('/auth/sms/send', { ...data, scene: 'login' })

export const sendRegisterSms = (data) => http.post('/auth/sms/send', { ...data, scene: 'register' })

export const sendResetSms = (data) => http.post('/auth/sms/send', { ...data, scene: 'reset' })

export const resetPassword = (data) => http.post('/auth/password/reset', data)

export const smsLogin = (data) => http.post('/auth/sms/login', data)

export const register = (data) => http.post('/auth/register', data)
