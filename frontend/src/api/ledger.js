import http from './http'

export const fetchCategories = () => http.get('/ledger/categories')

export const fetchTransactions = (params) => http.get('/ledger/transactions', { params })

export const createTransaction = (data) => http.post('/ledger/transactions', data)

export const deleteTransaction = (id) => http.delete(`/ledger/transactions/${id}`)

export const fetchStats = (params) => http.get('/ledger/stats', { params })

export const importBill = (file) => {
  const formData = new FormData()
  formData.append('file', file)
  return http.post('/ledger/import', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 60000,
  })
}
