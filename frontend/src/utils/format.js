import dayjs from 'dayjs'

export const money = (value) => Number(value || 0).toFixed(2)

export const currentMonth = () => dayjs().format('YYYY-MM')

export const shiftMonth = (month, delta) =>
  dayjs(`${month}-01`).add(delta, 'month').format('YYYY-MM')

export const monthTitle = (month) => dayjs(`${month}-01`).format('YYYY年M月')

export const dayLabel = (date) => {
  const target = dayjs(date)
  const today = dayjs()
  if (target.isSame(today, 'day')) return '今天'
  if (target.isSame(today.subtract(1, 'day'), 'day')) return '昨天'
  return target.format('M月D日')
}

export const weekdayLabel = (date) => {
  const labels = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']
  return labels[dayjs(date).day()]
}
