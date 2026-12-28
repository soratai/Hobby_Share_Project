import http from './http'

export const fetchCoupleStatus = () => http.get('/couple/status')

export const createCoupleInvite = () => http.post('/couple/invite')

export const joinCouple = (data) => http.post('/couple/join', data)

export const fetchCoupleTransactions = (params) =>
  http.get('/couple/transactions', { params })

export const fetchCoupleStats = (params) => http.get('/couple/stats', { params })
