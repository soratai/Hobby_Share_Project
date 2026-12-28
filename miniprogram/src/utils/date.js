export function pad2(value) {
  return String(value).padStart(2, '0')
}

export function todayString() {
  const now = new Date()
  return `${now.getFullYear()}-${pad2(now.getMonth() + 1)}-${pad2(now.getDate())}`
}

export function currentMonth() {
  return todayString().slice(0, 7)
}

export function shiftMonth(month, delta) {
  const [year, monthNumber] = month.split('-').map(Number)
  const date = new Date(year, monthNumber - 1 + delta, 1)
  return `${date.getFullYear()}-${pad2(date.getMonth() + 1)}`
}

export function formatMonthLabel(month) {
  const [year, monthNumber] = month.split('-').map(Number)
  return `${year}年${monthNumber}月`
}

export function formatDateLabel(dateString) {
  const [, monthNumber, day] = dateString.split('-').map(Number)
  return `${monthNumber}月${day}日`
}

export function weekdayLabel(dateString) {
  const [year, monthNumber, day] = dateString.split('-').map(Number)
  const names = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']
  return names[new Date(year, monthNumber - 1, day).getDay()]
}

export function monthEndDate(month) {
  const [year, monthNumber] = month.split('-').map(Number)
  const date = new Date(year, monthNumber, 0)
  return `${date.getFullYear()}-${pad2(date.getMonth() + 1)}-${pad2(date.getDate())}`
}

export function addDays(dateString, days) {
  const [year, monthNumber, day] = dateString.split('-').map(Number)
  const date = new Date(year, monthNumber - 1, day + days)
  return `${date.getFullYear()}-${pad2(date.getMonth() + 1)}-${pad2(date.getDate())}`
}

export function nowTimeString() {
  const now = new Date()
  return `${pad2(now.getHours())}:${pad2(now.getMinutes())}`
}

export function formatDateTimeShort(value) {
  const text = String(value || '').replace('T', ' ')
  return text.slice(5, 16)
}
