<template>
  <div class="page couple-page">
    <div class="gradient-header">
      <div v-if="linked" class="month-bar">
        <van-icon name="arrow-left" size="18" class="nav-icon" @click="changeMonth(-1)" />
        <div class="month-text" @click="openMonthPicker">{{ monthTitle(month) }}</div>
        <van-icon
          name="arrow"
          size="18"
          class="nav-icon"
          :class="{ 'is-disabled': isCurrentMonth }"
          @click="changeMonth(1)"
        />
      </div>

      <div class="couple-hero" :class="{ compact: linked }">
        <div class="hero-title">
          <van-icon name="friends-o" size="26" />
          <h1>情侣账本</h1>
        </div>
        <p v-if="linked">与 {{ partnerName }} 已绑定 · 账单实时互通</p>
        <p v-else>绑定另一半，互相查看账单，一起合计开销</p>
      </div>
    </div>

    <div class="content">
      <div v-if="statusLoading" class="card state-card">加载中...</div>

      <template v-else-if="!linked">
        <div class="card setup-card">
          <div class="card-title">邀请另一半</div>
          <p class="hint">生成 6 位邀请码，30 分钟内有效</p>
          <van-button
            block
            round
            type="primary"
            :loading="inviteLoading"
            @click="createInvite"
          >
            {{ inviteCode ? '重新生成邀请码' : '生成邀请码' }}
          </van-button>
          <div v-if="inviteCode" class="invite-box">
            <div class="invite-code money">{{ inviteCode }}</div>
            <van-button size="small" round plain type="primary" @click="copyInvite">
              复制邀请码
            </van-button>
          </div>
        </div>

        <div class="card setup-card">
          <div class="card-title">输入对方的邀请码</div>
          <p class="hint">绑定后两人可以互相查看账单，并一起合计</p>
          <van-field
            v-model="joinCode"
            class="join-field"
            maxlength="6"
            placeholder="请输入 6 位邀请码"
            clearable
          />
          <van-button
            block
            round
            type="primary"
            :loading="joinLoading"
            @click="submitJoin"
          >
            绑定情侣
          </van-button>
        </div>
      </template>

      <template v-else>
        <div class="card total-card">
          <div class="total-label">{{ monthTitle(month) }} · 两人合计支出</div>
          <div class="total-amount money">
            <span class="yuan">¥</span>{{ money(stats.expense) }}
          </div>
          <div class="total-grid">
            <div class="total-item">
              <span>合计收入</span>
              <b class="money">¥{{ money(stats.income) }}</b>
            </div>
            <div class="total-item">
              <span>合计结余</span>
              <b class="money">¥{{ money(stats.balance) }}</b>
            </div>
            <div class="total-item">
              <span>合计笔数</span>
              <b class="money">{{ stats.count }} 笔</b>
            </div>
          </div>
        </div>

        <div class="card member-card">
          <div class="card-title">各自支出</div>
          <div v-for="member in stats.members" :key="member.user_id" class="member-row">
            <div class="member-avatar">{{ memberLabel(member).slice(0, 1).toUpperCase() }}</div>
            <div class="member-main">
              <div class="member-name">{{ memberLabel(member) }}</div>
              <div class="member-sub">
                {{ member.count }} 笔 · 收入 ¥{{ money(member.income) }}
              </div>
            </div>
            <div class="member-expense money">
              <span>支出</span>¥{{ money(member.expense) }}
            </div>
          </div>
        </div>

        <div class="card bill-card">
          <div class="bill-head">
            <span class="card-title">合并账单</span>
            <div class="owner-switch">
              <button
                v-for="option in ownerOptions"
                :key="option.value"
                type="button"
                class="owner-item"
                :class="{ active: owner === option.value }"
                @click="switchOwner(option.value)"
              >
                {{ option.label }}
              </button>
            </div>
          </div>

          <div v-if="billLoading && !items.length" class="state-inline">加载中...</div>

          <template v-else-if="items.length">
            <div v-for="item in items" :key="item.id" class="bill-row">
              <div
                class="cat-icon"
                :style="{
                  background: hexToRgba(item.category.color, 0.12),
                  color: item.category.color,
                }"
              >
                <van-icon :name="item.category.icon" size="19" />
              </div>
              <div class="bill-main">
                <div class="bill-title">{{ item.merchant || item.category.name }}</div>
                <div class="bill-sub">
                  <span class="owner-tag" :class="{ mine: item.is_me }">
                    {{ item.is_me ? '我' : item.owner_name }}
                  </span>
                  <span>{{ dayLabel(item.occurred_at) }}</span>
                  <span class="dot">·</span>
                  <span>{{ item.category.name }}</span>
                </div>
              </div>
              <div class="bill-amount money" :class="item.type">
                {{ item.type === 'expense' ? '-' : '+' }}¥{{ money(item.amount) }}
              </div>
            </div>
          </template>

          <van-empty v-else description="本月还没有两人账单" image-size="70" />
        </div>
      </template>
    </div>

    <van-popup v-model:show="monthPickerVisible" position="bottom" round>
      <van-date-picker
        v-model="pickerValue"
        :columns-type="['year', 'month']"
        :min-date="minDate"
        :max-date="maxDate"
        title="选择月份"
        @confirm="onMonthConfirm"
        @cancel="monthPickerVisible = false"
      />
    </van-popup>

    <BottomNav />
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { showToast } from 'vant'

import BottomNav from '../components/BottomNav.vue'
import {
  createCoupleInvite,
  fetchCoupleStats,
  fetchCoupleStatus,
  fetchCoupleTransactions,
  joinCouple as submitJoinApi,
} from '../api/couple'
import { currentMonth, dayLabel, money, monthTitle, shiftMonth } from '../utils/format'

const ownerOptions = [
  { label: '全部', value: 'all' },
  { label: '我', value: 'me' },
  { label: '对方', value: 'partner' },
]

const statusLoading = ref(true)
const linked = ref(false)
const partner = ref(null)
const inviteCode = ref('')
const inviteLoading = ref(false)
const joinCode = ref('')
const joinLoading = ref(false)

const month = ref(currentMonth())
const stats = ref({ expense: 0, income: 0, balance: 0, count: 0, members: [] })
const items = ref([])
const billLoading = ref(false)
const owner = ref('all')

const monthPickerVisible = ref(false)
const pickerValue = ref(month.value.split('-'))
const minDate = new Date(2020, 0, 1)
const maxDate = new Date(2035, 11, 31)

const isCurrentMonth = computed(() => month.value === currentMonth())
const partnerName = computed(() => partner.value?.username || '另一半')

function memberLabel(member) {
  return member.is_me ? '我' : member.username
}

function applyStatus(data) {
  linked.value = Boolean(data.linked)
  partner.value = data.partner || null
  inviteCode.value = data.invite_code || ''
}

async function loadStatus() {
  statusLoading.value = true
  try {
    const data = await fetchCoupleStatus()
    applyStatus(data)
    if (data.linked) {
      await loadData()
    }
  } catch (error) {
    // 错误提示由请求拦截器统一处理
  } finally {
    statusLoading.value = false
  }
}

async function loadData() {
  billLoading.value = true
  try {
    const [statsData, listData] = await Promise.all([
      fetchCoupleStats({ month: month.value }),
      fetchCoupleTransactions({
        month: month.value,
        owner: owner.value,
        page: 1,
        page_size: 200,
      }),
    ])
    stats.value = statsData
    items.value = listData.items || []
  } catch (error) {
    // 错误提示由请求拦截器统一处理
  } finally {
    billLoading.value = false
  }
}

onMounted(loadStatus)

async function createInvite() {
  inviteLoading.value = true
  try {
    const data = await createCoupleInvite()
    inviteCode.value = data.code
    showToast('邀请码已生成')
  } catch (error) {
    // 错误提示由请求拦截器统一处理
  } finally {
    inviteLoading.value = false
  }
}

async function copyInvite() {
  try {
    if (!navigator.clipboard?.writeText) {
      throw new Error('clipboard unavailable')
    }
    await navigator.clipboard.writeText(inviteCode.value)
    showToast('邀请码已复制')
  } catch (error) {
    showToast(`邀请码：${inviteCode.value}`)
  }
}

async function submitJoin() {
  const code = joinCode.value.trim().toUpperCase()
  if (code.length !== 6) {
    showToast('请输入 6 位邀请码')
    return
  }
  joinLoading.value = true
  try {
    const data = await submitJoinApi({ code })
    applyStatus(data)
    joinCode.value = ''
    showToast('绑定成功')
    await loadData()
  } catch (error) {
    // 错误提示由请求拦截器统一处理
  } finally {
    joinLoading.value = false
  }
}

function switchOwner(value) {
  if (owner.value === value) return
  owner.value = value
  loadData()
}

function changeMonth(delta) {
  const next = shiftMonth(month.value, delta)
  if (next > currentMonth()) return
  month.value = next
  loadData()
}

function openMonthPicker() {
  pickerValue.value = month.value.split('-')
  monthPickerVisible.value = true
}

function onMonthConfirm() {
  const value = pickerValue.value.join('-')
  if (value > currentMonth()) {
    showToast('不能查看未来月份')
    return
  }
  month.value = value
  monthPickerVisible.value = false
  loadData()
}

function hexToRgba(hex, alpha) {
  const value = (hex || '#8c8c8c').replace('#', '')
  const normalized =
    value.length === 3
      ? value.split('').map((char) => char + char).join('')
      : value
  const red = parseInt(normalized.slice(0, 2), 16)
  const green = parseInt(normalized.slice(2, 4), 16)
  const blue = parseInt(normalized.slice(4, 6), 16)
  return `rgba(${red}, ${green}, ${blue}, ${alpha})`
}
</script>

<style scoped>
.couple-page {
  background: var(--ledger-bg);
}

.month-text {
  min-width: 96px;
  text-align: center;
}

.couple-hero {
  position: relative;
  z-index: 1;
  margin-top: 26px;
}

.couple-hero.compact {
  margin-top: 18px;
}

.hero-title {
  display: flex;
  align-items: center;
  gap: 10px;
}

.hero-title h1 {
  margin: 0;
  font-size: 24px;
  letter-spacing: 1px;
}

.couple-hero p {
  margin: 8px 0 0;
  font-size: 13px;
  color: rgba(255, 255, 255, 0.8);
}

.content {
  padding: 16px 14px 8px;
}

.state-card {
  padding: 60px 0;
  text-align: center;
  color: var(--ledger-muted);
  font-size: 13px;
}

.setup-card {
  padding: 20px 16px;
  margin-bottom: 14px;
}

.card-title {
  font-size: 15px;
  font-weight: 600;
}

.hint {
  margin: 8px 0 16px;
  font-size: 12px;
  color: var(--ledger-muted);
}

.invite-box {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 14px;
  margin-top: 14px;
  border-radius: 14px;
  background: #fff6f9;
}

.invite-code {
  font-size: 26px;
  font-weight: 700;
  letter-spacing: 6px;
  color: var(--ledger-primary);
}

.join-field {
  margin: 0 0 16px;
  border-radius: 12px;
  background: #f8f9fc;
}

.total-card {
  padding: 20px 18px;
  margin-bottom: 14px;
}

.total-label {
  font-size: 13px;
  color: var(--ledger-muted);
}

.total-amount {
  margin-top: 8px;
  font-size: 38px;
  font-weight: 700;
  line-height: 1.1;
}

.total-amount .yuan {
  font-size: 20px;
  margin-right: 4px;
  opacity: 0.85;
}

.total-grid {
  display: flex;
  gap: 10px;
  margin-top: 18px;
}

.total-item {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 5px;
  padding: 10px 12px;
  border-radius: 12px;
  background: #f8f9fc;
  font-size: 11px;
  color: var(--ledger-muted);
}

.total-item b {
  font-size: 14px;
  color: var(--ledger-text);
}

.member-card {
  padding: 18px 16px 8px;
  margin-bottom: 14px;
}

.member-row {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 0;
  border-bottom: 1px solid var(--ledger-line);
}

.member-row:last-child {
  border-bottom: none;
}

.member-avatar {
  width: 40px;
  height: 40px;
  flex: 0 0 40px;
  border-radius: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 16px;
  font-weight: 700;
  color: var(--ledger-primary);
  background: #fff0f5;
}

.member-main {
  flex: 1;
  min-width: 0;
}

.member-name {
  font-size: 15px;
  font-weight: 500;
}

.member-sub {
  margin-top: 4px;
  font-size: 12px;
  color: var(--ledger-muted);
}

.member-expense {
  text-align: right;
  font-size: 16px;
  font-weight: 600;
}

.member-expense span {
  display: block;
  margin-bottom: 3px;
  font-size: 10px;
  font-weight: 400;
  color: var(--ledger-muted);
}

.bill-card {
  padding: 18px 16px 6px;
}

.bill-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 4px;
}

.owner-switch {
  display: flex;
  gap: 6px;
  padding: 3px;
  border-radius: 10px;
  background: #f5f6fa;
}

.owner-item {
  border: none;
  background: transparent;
  padding: 6px 12px;
  border-radius: 8px;
  font-size: 12px;
  color: var(--ledger-muted);
}

.owner-item.active {
  color: var(--ledger-primary);
  background: #fff;
  box-shadow: 0 2px 6px rgba(31, 35, 41, 0.08);
}

.state-inline {
  padding: 40px 0;
  text-align: center;
  font-size: 13px;
  color: var(--ledger-muted);
}

.bill-row {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 0;
  border-bottom: 1px solid var(--ledger-line);
}

.bill-row:last-child {
  border-bottom: none;
}

.cat-icon {
  width: 38px;
  height: 38px;
  flex: 0 0 38px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.bill-main {
  flex: 1;
  min-width: 0;
}

.bill-title {
  font-size: 14px;
  font-weight: 500;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.bill-sub {
  display: flex;
  align-items: center;
  gap: 5px;
  margin-top: 4px;
  font-size: 11px;
  color: var(--ledger-muted);
  white-space: nowrap;
  overflow: hidden;
}

.owner-tag {
  flex: 0 0 auto;
  padding: 1px 6px;
  border-radius: 5px;
  font-size: 10px;
  color: #5b8ff9;
  background: #eef4ff;
}

.owner-tag.mine {
  color: var(--ledger-primary);
  background: #fff0f5;
}

.bill-amount {
  flex: 0 0 auto;
  font-size: 15px;
  font-weight: 600;
}

.bill-amount.income {
  color: var(--ledger-success);
}
</style>
