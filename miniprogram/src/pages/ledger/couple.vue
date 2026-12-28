<template>
  <view class="page">
    <view class="month-bar">
      <text class="month-arrow" @click="changeMonth(-1)">‹</text>
      <text class="month-label">{{ monthLabel }}</text>
      <text class="month-arrow" @click="changeMonth(1)">›</text>
    </view>

    <view v-if="!loggedIn" class="card">
      <text class="section-title">登录后使用情侣账本</text>
      <view class="empty">绑定后可以互相查看账单，并一起合计月度收支</view>
      <view class="primary-button" @click="goLogin">去登录</view>
    </view>

    <template v-else>
      <view v-if="status.linked" class="linked-card">
        <text class="linked-label">已绑定</text>
        <text class="linked-name">{{ status.partner.username }}</text>
        <text class="linked-desc">你们可以互相查看账单，下面为两人合计</text>
      </view>

      <view v-if="status.linked && !status.share_ledger" class="card">
        <text class="section-title">账本共享已关闭</text>
        <view class="empty">开启后双方才能互相查看账单并合计收支</view>
        <view class="primary-button" @click="goSharing">去共享设置</view>
      </view>

      <view v-if="status.linked && status.share_ledger" class="summary">
        <view class="summary-main">
          <text class="summary-label">两人合计支出</text>
          <text class="summary-amount">￥{{ formatAmount(stats.expense) }}</text>
        </view>
        <view class="summary-side">
          <text>收入 ￥{{ formatAmount(stats.income) }}</text>
          <text>结余 ￥{{ formatAmount(stats.balance) }}</text>
          <text>{{ stats.count }} 笔</text>
        </view>
      </view>

      <view v-if="status.linked && status.share_ledger" class="card">
        <text class="section-title">各自统计</text>
        <view class="member-row">
          <view v-for="member in stats.members" :key="member.user_id" class="member">
            <text class="member-name">
              {{ member.is_me ? '我' : member.username }}
            </text>
            <text class="member-expense">支出 ￥{{ formatAmount(member.expense) }}</text>
            <text class="member-income">收入 ￥{{ formatAmount(member.income) }}</text>
          </view>
        </view>
      </view>

      <view v-if="status.linked && status.share_ledger" class="card">
        <view class="section-head">
          <text class="section-title">合并账单</text>
          <text class="muted">{{ stats.count }} 笔</text>
        </view>
        <view v-if="!transactions.length" class="empty">本月还没有记录</view>
        <view v-for="item in transactions" :key="item.id" class="tx">
          <view class="tx-icon" :style="{ background: item.category.color }">
            {{ item.category.name.slice(0, 1) }}
          </view>
          <view class="tx-main">
            <text class="tx-title">
              {{ item.merchant || item.description || item.category.name }}
            </text>
            <text class="tx-meta">
              {{ item.is_me ? '我' : item.owner_name }} · {{ item.category.name }} ·
              {{ formatDateTimeShort(item.occurred_at) }}
            </text>
          </view>
          <text class="tx-amount" :class="item.type">
            {{ item.type === 'income' ? '+' : '-' }}{{ formatAmount(item.amount) }}
          </text>
        </view>
      </view>

      <template v-if="!status.linked">
        <view class="card">
          <text class="section-title">邀请对方</text>
          <view class="empty">
            生成 6 位邀请码，30 分钟内有效。对方输入后即可完成绑定。
          </view>
          <view v-if="status.invite_code" class="invite-code" @click="copyCode">
            {{ status.invite_code }}
          </view>
          <text v-if="status.invite_code" class="invite-expire">
            有效期至 {{ formatExpiry(status.invite_expires_at) }}，点击可复制
          </text>
          <view class="primary-button" @click="generateInvite">
            {{ status.invite_code ? '重新生成邀请码' : '生成邀请码' }}
          </view>
        </view>

        <view class="card join-card">
          <text class="section-title">输入对方邀请码</text>
          <input
            v-model="joinCode"
            class="join-input"
            maxlength="6"
            placeholder="请输入 6 位邀请码"
          />
          <view class="primary-button" @click="join">绑定情侣</view>
        </view>
      </template>
    </template>
  </view>
</template>

<script setup>
import { computed, ref } from 'vue'
import { onLoad, onShow } from '@dcloudio/uni-app'
import {
  createCoupleInvite,
  getCoupleStats,
  getCoupleStatus,
  getCoupleTransactions,
  joinCouple,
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
const status = ref({
  linked: false,
  partner: null,
  invite_code: null,
  invite_expires_at: null,
  share_ledger: true,
  share_plans: true,
  share_trips: true,
})
const stats = ref({ expense: 0, income: 0, balance: 0, count: 0, members: [] })
const transactions = ref([])
const joinCode = ref('')

const monthLabel = computed(() => formatMonthLabel(month.value))

function formatAmount(value) {
  return Number(value || 0).toFixed(2)
}

function formatExpiry(value) {
  return String(value || '').replace('T', ' ').slice(5, 16)
}

function showError(error) {
  uni.showToast({
    title: (error && error.message) || '操作失败，请稍后重试',
    icon: 'none',
    duration: 2500,
  })
}

async function load() {
  loggedIn.value = isLoggedIn()
  if (!loggedIn.value) return

  try {
    status.value = await getCoupleStatus()
    if (!status.value.linked || !status.value.share_ledger) {
      stats.value = { expense: 0, income: 0, balance: 0, count: 0, members: [] }
      transactions.value = []
      return
    }
    const [statsData, listData] = await Promise.all([
      getCoupleStats(month.value),
      getCoupleTransactions({
        month: month.value,
        owner: 'all',
        page: 1,
        page_size: 100,
      }),
    ])
    stats.value = statsData
    transactions.value = listData.items || []
  } catch (error) {
    showError(error)
  }
}

onLoad((options) => {
  month.value = options.month || currentMonth()
})

onShow(load)

function changeMonth(delta) {
  month.value = shiftMonth(month.value, delta)
  load()
}

function goLogin() {
  uni.navigateTo({ url: '/pages/login/index' })
}

function goSharing() {
  uni.navigateTo({ url: '/pages/mine/sharing' })
}

async function generateInvite() {
  try {
    const data = await createCoupleInvite()
    status.value = {
      ...status.value,
      invite_code: data.code,
      invite_expires_at: data.expires_at,
    }
    uni.showToast({ title: '邀请码已生成', icon: 'none' })
  } catch (error) {
    showError(error)
  }
}

function copyCode() {
  if (!status.value.invite_code) return
  uni.setClipboardData({
    data: status.value.invite_code,
    success: () => uni.showToast({ title: '已复制', icon: 'none' }),
  })
}

async function join() {
  const code = joinCode.value.trim().toUpperCase()
  if (code.length !== 6) {
    uni.showToast({ title: '请输入 6 位邀请码', icon: 'none' })
    return
  }
  try {
    status.value = await joinCouple(code)
    joinCode.value = ''
    uni.showToast({ title: '绑定成功', icon: 'success' })
    await load()
  } catch (error) {
    showError(error)
  }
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

.linked-card {
  background: #ffffff;
  border-radius: 24rpx;
  padding: 28rpx;
  box-shadow: 0 8rpx 30rpx rgba(220, 63, 115, 0.08);
}

.linked-label {
  font-size: 21rpx;
  color: #d92f66;
  background: #fff0f5;
  border-radius: 999rpx;
  padding: 3rpx 12rpx;
}

.linked-name {
  display: block;
  margin-top: 12rpx;
  font-size: 34rpx;
  font-weight: 700;
}

.linked-desc {
  display: block;
  margin-top: 8rpx;
  font-size: 22rpx;
  color: #9aa0ac;
}

.summary {
  display: flex;
  gap: 24rpx;
  background: linear-gradient(135deg, #f4568a 0%, #d92f66 100%);
  border-radius: 28rpx;
  padding: 30rpx;
  color: #ffffff;
  margin-top: 22rpx;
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
  gap: 10rpx;
  font-size: 23rpx;
  min-width: 200rpx;
}

.card {
  margin-top: 22rpx;
}

.member-row {
  display: flex;
  gap: 18rpx;
  margin-top: 16rpx;
}

.member {
  flex: 1;
  background: #fff8fb;
  border-radius: 18rpx;
  padding: 20rpx;
  display: flex;
  flex-direction: column;
  gap: 8rpx;
}

.member-name {
  font-size: 26rpx;
  font-weight: 600;
}

.member-expense,
.member-income {
  font-size: 22rpx;
  color: #8b909c;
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
  padding: 20rpx 0;
  border-bottom: 1rpx solid #ffe8ef;
}

.tx:last-of-type {
  border-bottom: none;
}

.tx-icon {
  width: 60rpx;
  height: 60rpx;
  border-radius: 18rpx;
  color: #ffffff;
  font-size: 24rpx;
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
  font-size: 27rpx;
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.tx-meta {
  display: block;
  margin-top: 6rpx;
  font-size: 20rpx;
  color: #9aa0ac;
}

.tx-amount {
  font-size: 28rpx;
  font-weight: 600;
  flex-shrink: 0;
}

.tx-amount.expense {
  color: #1f2329;
}

.tx-amount.income {
  color: #52c41a;
}

.invite-code {
  margin-top: 20rpx;
  text-align: center;
  font-size: 56rpx;
  letter-spacing: 12rpx;
  font-weight: 700;
  color: #d92f66;
  background: #fff0f5;
  border-radius: 20rpx;
  padding: 24rpx 0;
}

.invite-expire {
  display: block;
  margin-top: 10rpx;
  text-align: center;
  font-size: 21rpx;
  color: #9aa0ac;
}

.join-card {
  margin-top: 22rpx;
}

.join-input {
  height: 88rpx;
  background: #fff4f8;
  border-radius: 18rpx;
  padding: 0 24rpx;
  font-size: 30rpx;
  letter-spacing: 6rpx;
  margin-top: 18rpx;
  box-sizing: border-box;
}
</style>
