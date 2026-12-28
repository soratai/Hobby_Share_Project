import { request } from '../utils/request'

export function getCategories() {
  return request({ url: '/ledger/categories' })
}

export function getTransactions(params = {}) {
  return request({ url: '/ledger/transactions', data: params })
}

export function createTransaction(data) {
  return request({ url: '/ledger/transactions', method: 'POST', data })
}

export function deleteTransaction(id) {
  return request({ url: `/ledger/transactions/${id}`, method: 'DELETE' })
}

export function getStats(month) {
  return request({ url: '/ledger/stats', data: { month } })
}

export function getCoupleStatus() {
  return request({ url: '/couple/status' })
}

export function updateCoupleSettings(data) {
  return request({ url: '/couple/settings', method: 'PUT', data })
}

export function createCoupleInvite() {
  return request({ url: '/couple/invite', method: 'POST' })
}

export function joinCouple(code) {
  return request({ url: '/couple/join', method: 'POST', data: { code } })
}

export function getCoupleTransactions(params = {}) {
  return request({ url: '/couple/transactions', data: params })
}

export function getCoupleStats(month) {
  return request({ url: '/couple/stats', data: { month } })
}
