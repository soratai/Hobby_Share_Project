<template>
  <view class="page">
    <view class="month-bar">
      <text class="month-arrow" @click="changeMonth(-1)">‹</text>
      <text class="month-label">{{ monthLabel }}</text>
      <text class="month-arrow" @click="changeMonth(1)">›</text>
    </view>

    <view v-if="!loggedIn" class="card">
      <text class="section-title">登录后查看统计</text>
      <view class="empty">登录后可以查看月度收支、分类占比和每日趋势</view>
      <view class="primary-button" @click="goLogin">去登录</view>
    </view>

    <template v-else>
      <view class="summary">
        <view class="summary-main">
          <text class="summary-label">本月支出</text>
          <text class="summary-amount">￥{{ formatAmount(stats.expense) }}</text>
        </view>
        <view class="summary-side">
          <view class="summary-item">
            <text class="summary-item-label">收入</text>
            <text class="summary-item-value">￥{{ formatAmount(stats.income) }}</text>
          </view>
          <view class="summary-item">
            <text class="summary-item-label">结余</text>
            <text class="summary-item-value">￥{{ formatAmount(stats.balance) }}</text>
          </view>
        </view>
      </view>

      <view class="card">
        <view class="section-head">
          <text class="section-title">分类占比</text>
          <text class="muted">{{ stats.count }} 笔</text>
        </view>
        <view v-if="!stats.by_category.length" class="empty">本月还没有数据</view>
        <view
          v-for="item in stats.by_category"
          :key="item.category_id"
          class="category-row"
        >
          <view class="category-head">
            <view class="category-name-wrap">
              <view class="category-dot" :style="{ background: item.color }" />
              <text class="category-name">{{ item.name }}</text>
              <text class="category-type">{{ item.type === 'income' ? '收入' : '支出' }}</text>
            </view>
            <text class="category-amount">￥{{ formatAmount(item.amount) }}</text>
          </view>
          <view class="progress-track">
            <view
              class="progress-fill"
              :style="{ width: `${item.percentage}%`, background: item.color }"
            />
          </view>
          <text class="category-percent">{{ item.percentage }}%</text>
        </view>
      </view>

      <view class="card">
        <view class="section-head">
          <text class="section-title">每日支出</text>
          <text class="muted">单位：元</text>
        </view>
        <view v-if="!stats.daily.length" class="empty">本月还没有数据</view>
        <scroll-view v-else scroll-x class="chart-scroll">
          <view class="chart">
            <view v-for="day in stats.daily" :key="day.date" class="bar-col">
              <text class="bar-value">
                {{ day.expense ? day.expense.toFixed(0) : '' }}
              </text>
              <view class="bar-track">
                <view class="bar" :style="{ height: `${barHeight(day.expense)}rpx` }" />
              </view>
              <text class="bar-label">{{ day.date.slice(8) }}</text>
            </view>
          </view>
        </scroll-view>
      </view>
    </template>
  </view>
</template>

<script setup>
import { computed, ref } from 'vue'
import { onLoad, onShow } from '@dcloudio/uni-app'
import { getStats } from '../../api/ledger'
import { isLoggedIn } from '../../utils/auth'
import {
  currentMonth,
  formatMonthLabel,
  shiftMonth,
} from '../../utils/date'

const month = ref(currentMonth())
const loggedIn = ref(false)
const stats = ref({
  expense: 0,
  income: 0,
  balance: 0,
  count: 0,
  by_category: [],
  daily: [],
})

const monthLabel = computed(() => formatMonthLabel(month.value))

const maxExpense = computed(() =>
  stats.value.daily.reduce((max, day) => Math.max(max, day.expense || 0), 0)
)

function formatAmount(value) {
  return Number(value || 0).toFixed(2)
}

function barHeight(value) {
  if (!value) return 4
  if (!maxExpense.value) return 4
  return Math.max(6, Math.round((value / maxExpense.value) * 150))
}

function showError(error) {
  uni.showToast({
    title: (error && error.message) || '加载失败，请稍后重试',
    icon: 'none',
    duration: 2500,
  })
}

onLoad((options) => {
  month.value = options.month || currentMonth()
})

async function load() {
  loggedIn.value = isLoggedIn()
  if (!loggedIn.value) return
  try {
    stats.value = await getStats(month.value)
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

.summary {
  display: flex;
  gap: 24rpx;
  background: linear-gradient(135deg, #f4568a 0%, #d92f66 100%);
  border-radius: 28rpx;
  padding: 30rpx;
  color: #ffffff;
}

.summary-main {
  flex: 1;
}

.summary-label {
  font-size: 24rpx;
  opacity: 0.85;
}

.summary-amount {
  display: block;
  margin-top: 10rpx;
  font-size: 48rpx;
  font-weight: 700;
}

.summary-side {
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 12rpx;
  min-width: 200rpx;
}

.summary-item {
  display: flex;
  justify-content: space-between;
  gap: 16rpx;
  font-size: 23rpx;
}

.summary-item-label {
  opacity: 0.8;
}

.summary-item-value {
  font-weight: 600;
}

.card {
  margin-top: 22rpx;
}

.section-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8rpx;
}

.category-row {
  padding: 18rpx 0;
  border-bottom: 1rpx solid #ffe8ef;
}

.category-row:last-child {
  border-bottom: none;
}

.category-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16rpx;
}

.category-name-wrap {
  display: flex;
  align-items: center;
  gap: 10rpx;
}

.category-dot {
  width: 18rpx;
  height: 18rpx;
  border-radius: 50%;
}

.category-name {
  font-size: 26rpx;
}

.category-type {
  font-size: 20rpx;
  color: #9aa0ac;
  background: #f5f6fa;
  border-radius: 999rpx;
  padding: 2rpx 10rpx;
}

.category-amount {
  font-size: 26rpx;
  font-weight: 600;
}

.progress-track {
  height: 12rpx;
  border-radius: 999rpx;
  background: #f5f6fa;
  margin-top: 12rpx;
  overflow: hidden;
}

.progress-fill {
  height: 100%;
  border-radius: 999rpx;
}

.category-percent {
  display: block;
  margin-top: 6rpx;
  text-align: right;
  font-size: 20rpx;
  color: #9aa0ac;
}

.chart-scroll {
  width: 100%;
  margin-top: 10rpx;
}

.chart {
  display: flex;
  align-items: flex-end;
  gap: 12rpx;
  padding: 12rpx 4rpx 0;
  min-width: 100%;
}

.bar-col {
  width: 34rpx;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6rpx;
  flex-shrink: 0;
}

.bar-value {
  font-size: 17rpx;
  color: #9aa0ac;
  height: 24rpx;
}

.bar-track {
  height: 150rpx;
  display: flex;
  align-items: flex-end;
}

.bar {
  width: 22rpx;
  border-radius: 8rpx 8rpx 4rpx 4rpx;
  background: linear-gradient(180deg, #ff8fb1 0%, #f4568a 100%);
}

.bar-label {
  font-size: 17rpx;
  color: #b0b6c1;
}
</style>
