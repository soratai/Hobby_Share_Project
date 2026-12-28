import { request } from '../utils/request'

export function getPlanMonth(month) {
  return request({ url: '/plans/month', data: { month } })
}

export function listGoals(params = {}) {
  return request({ url: '/plans/goals', data: params })
}

export function getGoal(id) {
  return request({ url: `/plans/goals/${id}` })
}

export function createGoal(data) {
  return request({ url: '/plans/goals', method: 'POST', data })
}

export function updateGoal(id, data) {
  return request({ url: `/plans/goals/${id}`, method: 'PUT', data })
}

export function deleteGoal(id) {
  return request({ url: `/plans/goals/${id}`, method: 'DELETE' })
}

export function breakdownGoal(id, items) {
  return request({
    url: `/plans/goals/${id}/breakdown`,
    method: 'POST',
    data: { items },
  })
}

export function listItems(params = {}) {
  return request({ url: '/plans/items', data: params })
}

export function getItem(id) {
  return request({ url: `/plans/items/${id}` })
}

export function createItem(data) {
  return request({ url: '/plans/items', method: 'POST', data })
}

export function updateItem(id, data) {
  return request({ url: `/plans/items/${id}`, method: 'PUT', data })
}

export function updateItemStatus(id, status, version) {
  return request({
    url: `/plans/items/${id}/status`,
    method: 'PATCH',
    data: { status, version },
  })
}

export function deleteItem(id) {
  return request({ url: `/plans/items/${id}`, method: 'DELETE' })
}
