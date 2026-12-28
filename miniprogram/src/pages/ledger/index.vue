<template>
  <view class="page">
    <view class="month-bar">
      <text class="month-arrow" @click="changeMonth(-1)">‹</text>
      <text class="month-label">{{ monthLabel }}</text>
      <text class="month-arrow" @click="changeMonth(1)">›</text>
    </view>

    <view v-if="!loggedIn" class="card login-card">
      <text class="section-title">登录后使用记账本</text>
      <view class="empty">登录后可以记录收支、查看月度统计和情侣账本</view>
      <view class="primary-button" @click="goLogin">去登录</view>
    </view>

    <template v-else>
      <view class="summary">
        <text class="summary-label">本月支出</text>
        <text class="summary-amount">￥{{ formatAmount(stats.expense) }}</text>
        <view class="summary-row">
          <text>收入 ￥{{ formatAmount(stats.income) }}</text>
          <text>结余 ￥{{ formatAmount(stats.balance) }}</text>
        </view>
      </view>

      <view class="actions">
        <view class="action-btn action-btn-primary" @click="goAdd">记一笔</view>
        <view class="action-btn" @click="goStats">统计</view>
        <view class="action-btn" @click="goCouple">情侣账本</view>
      </view>

      <view class="card">
        <view class="section-head">
          <text class="section-title">本月流水</text>
          <text class="muted">{{ stats.count }} 笔</text>
        </view>

        <view v-if="!transactions.length" class="empty">本月还没有记录</view>

        <view
          v-for="item in transactions"
          :key="item.id"
          class="tx"
          @longpress="removeTransaction(item)"
        >
          <view class="tx-icon" :style="{ background: item.category.color }">
            {{ item.category.name.slice(0, 1) }}
          </view>
          <view class="tx-main">
            <text class="tx-title">
              {{ item.merchant || item.description || item.category.name }}
            </text>
            <text class="tx-meta">
              {{ item.category.name }} · {{ formatDateTimeShort(item.occurred_at) }}
            </text>
          </view>
          <text class="tx-amount" :class="item.type">
            {{ item.type === 'income' ? '+' : '-' }}{{ formatAmount(item.amount) }}
          </text>
        </view>

        <text v-if="transactions.length" class="hint">长按一笔记录可以删除</text>
      </view>
    </template>
  </view>
</template>

<script setup>
import { computed, ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import {
  deleteTransaction,
  getStats,
  getTransactions,
} from '../../api/ledger'
import { isLoggedIn } from '../../utils/auth'
import {
  currentMonth,
  formatDateTimeShort,
  formatMonthLabel,
  shiftMonth,
} from '../../utils/date'

const month = ref(currentMonth())
const loggedIn = ref(false)
const stats = ref({ expense: 0, income: 0, balance: 0, count: 0 })
const transactions = ref([])

const monthLabel = computed(() => formatMonthLabel(month.value))

function formatAmount(value) {
  return Number(value || 0).toFixed(2)
}

function showError(error) {
  uni.showToast({
    title: (error && error.message) || '加载失败，请稍后重试',
    icon: 'none',
    duration: 2500,
  })
}

async function load() {
  loggedIn.value = isLoggedIn()
  if (!loggedIn.value) {
    stats.value = { expense: 0, income: 0, balance: 0, count: 0 }
    transactions.value = []
    return
  }
  try {
    const [statsData, listData] = await Promise.all([
      getStats(month.value),
      getTransactions({ month: month.value, page: 1, page_size: 100 }),
    ])
    stats.value = statsData
    transactions.value = listData.items || []
  } catch (error) {
    showError(error)
  }
}

onShow(load)

function changeMonth(delta) {
  month.value = shiftMonth(month.value, delta)
  load()
}

function goLogin() {
  uni.navigateTo({ url: '/pages/login/index' })
}

function goAdd() {
  uni.navigateTo({ url: `/pages/ledger/add?month=${month.value}` })
}

function goStats() {
  uni.navigateTo({ url: `/pages/ledger/stats?month=${month.value}` })
}

function goCouple() {
  uni.navigateTo({ url: `/pages/ledger/couple?month=${month.value}` })
}

function removeTransaction(item) {
  uni.showModal({
    title: '删除记录',
    content: `${item.category.name} ￥${formatAmount(item.amount)}，确定删除吗？`,
    success: async (res) => {
      if (!res.confirm) return
      try {
        await deleteTransaction(item.id)
        uni.showToast({ title: '已删除', icon: 'success' })
        await load()
      } catch (error) {
        showError(error)
      }
    },
  })
}
</script>

<style scoped>
.month-bar {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 36rpx;
  padding: 12rpx 0 26rpx;
}

.month-arrow {
  width: 64rpx;
  height: 64rpx;
  border-radius: 50%;
  background: #ffffff;
  color: #d92f66;
  font-size: 40rpx;
  line-height: 58rpx;
  text-align: center;
  box-shadow: 0 6rpx 20rpx rgba(220, 63, 115, 0.08);
}

.month-label {
  font-size: 34rpx;
  font-weight: 600;
}

.login-card {
  margin-top: 12rpx;
}

.summary {
  background: linear-gradient(135deg, #f4568a 0%, #d92f66 100%);
  border-radius: 28rpx;
  padding: 32rpx;
  color: #ffffff;
}

.summary-label {
  font-size: 24rpx;
  opacity: 0.85;
}

.summary-amount {
  display: block;
  margin-top: 12rpx;
  font-size: 54rpx;
  font-weight: 700;
}

.summary-row {
  display: flex;
  justify-content: space-between;
  margin-top: 20rpx;
  font-size: 24rpx;
  opacity: 0.9;
}

.actions {
  display: flex;
  gap: 16rpx;
  margin: 22rpx 0;
}

.action-btn {
  flex: 1;
  text-align: center;
  padding: 20rpx 0;
  border-radius: 999rpx;
  background: #ffffff;
  color: #d92f66;
  font-size: 25rpx;
  box-shadow: 0 8rpx 24rpx rgba(220, 63, 115, 0.08);
}

.action-btn-primary {
  background: #f4568a;
  color: #ffffff;
}

.section-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8rpx;
}

.tx {
  display: flex;
  align-items: center;
  gap: 18rpx;
  padding: 22rpx 0;
  border-bottom: 1rpx solid #ffe8ef;
}

.tx:last-of-type {
  border-bottom: none;
}

.tx-icon {
  width: 64rpx;
  height: 64rpx;
  border-radius: 20rpx;
  color: #ffffff;
  font-size: 26rpx;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.tx-main {
  flex: 1;
  min-width: 0;
}

.tx-title {
  display: block;
  font-size: 28rpx;
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.tx-meta {
  display: block;
  margin-top: 6rpx;
  font-size: 21rpx;
  color: #9aa0ac;
}

.tx-amount {
  font-size: 29rpx;
  font-weight: 600;
  flex-shrink: 0;
}

.tx-amount.expense {
  color: #1f2329;
}

.tx-amount.income {
  color: #52c41a;
}

.hint {
  display: block;
  text-align: center;
  margin-top: 18rpx;
  font-size: 21rpx;
  color: #b0b6c1;
}
</style>
