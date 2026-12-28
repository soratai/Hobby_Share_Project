<template>
  <div class="page home">
    <div class="gradient-header">
      <div class="month-bar">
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

      <div class="summary">
        <div class="summary-main">
          <div class="summary-label">本月支出</div>
          <div class="summary-amount money">
            <span class="yuan">¥</span>{{ money(stats.expense) }}
          </div>
        </div>
        <div class="summary-side">
          <div class="summary-item">
            <span>收入</span>
            <b class="money">¥{{ money(stats.income) }}</b>
          </div>
          <div class="summary-item">
            <span>结余</span>
            <b class="money">¥{{ money(stats.balance) }}</b>
          </div>
        </div>
      </div>
    </div>

    <div class="list-wrap">
      <div v-if="loading && !groups.length" class="state-card">加载中...</div>

      <template v-else-if="groups.length">
        <div v-for="group in groups" :key="group.date" class="day-card card">
          <div class="day-head">
            <div>
              <span class="day-title">{{ dayLabel(group.date) }}</span>
              <span class="day-week">{{ weekdayLabel(group.date) }}</span>
            </div>
            <div class="day-total">
              <span v-if="group.expense">支 ¥{{ money(group.expense) }}</span>
              <span v-if="group.income">收 ¥{{ money(group.income) }}</span>
            </div>
          </div>

          <van-swipe-cell v-for="item in group.items" :key="item.id">
            <div class="tx-row">
              <div
                class="cat-icon"
                :style="{
                  background: hexToRgba(item.category.color, 0.12),
                  color: item.category.color,
                }"
              >
                <van-icon :name="item.category.icon" size="20" />
              </div>
              <div class="tx-main">
                <div class="tx-title">{{ item.merchant || item.category.name }}</div>
                <div class="tx-sub">
                  <span>{{ item.category.name }}</span>
                  <template v-if="item.description">
                    <span class="dot">·</span>
                    <span class="desc">{{ item.description }}</span>
                  </template>
                  <span v-if="item.source !== 'manual'" class="source-tag">
                    {{ sourceLabel(item.source) }}
                  </span>
                </div>
              </div>
              <div class="tx-amount money" :class="item.type">
                {{ item.type === 'expense' ? '-' : '+' }}¥{{ money(item.amount) }}
              </div>
            </div>
            <template #right>
              <van-button square type="danger" text="删除" class="delete-btn" @click="remove(item)" />
            </template>
          </van-swipe-cell>
        </div>
      </template>

      <van-empty v-else description="本月还没有记账">
        <van-button round type="primary" size="small" @click="goAdd">记一笔</van-button>
      </van-empty>
    </div>

    <div class="fab" @click="goAdd">
      <van-icon name="plus" size="24" />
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
import { useRoute, useRouter } from 'vue-router'
import { showConfirmDialog, showToast } from 'vant'

import BottomNav from '../components/BottomNav.vue'
import { deleteTransaction, fetchStats, fetchTransactions } from '../api/ledger'
import {
  currentMonth,
  dayLabel,
  money,
  monthTitle,
  shiftMonth,
  weekdayLabel,
} from '../utils/format'

const router = useRouter()
const route = useRoute()
const queryMonth =
  typeof route.query.month === 'string' && /^\d{4}-\d{2}$/.test(route.query.month)
    ? route.query.month
    : ''
const month = ref(queryMonth && queryMonth <= currentMonth() ? queryMonth : currentMonth())
const stats = ref({ expense: 0, income: 0, balance: 0 })
const items = ref([])
const loading = ref(false)
const monthPickerVisible = ref(false)
const pickerValue = ref(month.value.split('-'))
const minDate = new Date(2020, 0, 1)
const maxDate = new Date(2035, 11, 31)

const isCurrentMonth = computed(() => month.value === currentMonth())

const groups = computed(() => {
  const map = new Map()
  for (const item of items.value) {
    const date = item.occurred_at.slice(0, 10)
    if (!map.has(date)) {
      map.set(date, { date, expense: 0, income: 0, items: [] })
    }
    const group = map.get(date)
    group.items.push(item)
    group[item.type] += Number(item.amount)
  }
  return [...map.values()]
})

async function load() {
  loading.value = true
  try {
    const [statsData, listData] = await Promise.all([
      fetchStats({ month: month.value }),
      fetchTransactions({ month: month.value, page: 1, page_size: 200 }),
    ])
    stats.value = statsData
    items.value = listData.items || []
  } catch (error) {
    // 错误提示由请求拦截器统一处理
  } finally {
    loading.value = false
  }
}

onMounted(load)

function changeMonth(delta) {
  const next = shiftMonth(month.value, delta)
  if (next > currentMonth()) return
  month.value = next
  load()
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
  load()
}

async function remove(item) {
  try {
    await showConfirmDialog({
      title: '删除记录',
      message: `确定删除这笔「${item.category.name}」记录吗？`,
    })
  } catch (error) {
    return
  }
  try {
    await deleteTransaction(item.id)
    showToast('已删除')
    load()
  } catch (error) {
    // 错误提示由请求拦截器统一处理
  }
}

function goAdd() {
  router.push('/add')
}

function sourceLabel(source) {
  return source === 'alipay' ? '支付宝' : '微信'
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
.home {
  background: var(--ledger-bg);
}

.month-text {
  min-width: 96px;
  text-align: center;
}

.summary {
  position: relative;
  z-index: 1;
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  margin-top: 26px;
}

.summary-label {
  font-size: 13px;
  color: rgba(255, 255, 255, 0.78);
}

.summary-amount {
  margin-top: 6px;
  font-size: 36px;
  font-weight: 700;
  line-height: 1.1;
}

.summary-amount .yuan {
  font-size: 20px;
  margin-right: 4px;
  opacity: 0.85;
}

.summary-side {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding-bottom: 4px;
  font-size: 12px;
  color: rgba(255, 255, 255, 0.75);
}

.summary-item {
  display: flex;
  gap: 8px;
  align-items: center;
  justify-content: space-between;
}

.summary-item b {
  font-size: 14px;
  color: #fff;
}

.list-wrap {
  padding: 16px 14px 8px;
}

.state-card {
  padding: 60px 0;
  text-align: center;
  color: var(--ledger-muted);
  font-size: 13px;
}

.day-card {
  padding: 2px 14px 4px;
  margin-bottom: 12px;
}

.day-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 0;
  border-bottom: 1px solid var(--ledger-line);
  font-size: 12px;
  color: var(--ledger-muted);
}

.day-title {
  font-size: 15px;
  font-weight: 600;
  color: var(--ledger-text);
}

.day-week {
  margin-left: 6px;
}

.day-total {
  display: flex;
  gap: 10px;
}

.tx-row {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 0;
}

.cat-icon {
  width: 40px;
  height: 40px;
  flex: 0 0 40px;
  border-radius: 13px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.tx-main {
  flex: 1;
  min-width: 0;
}

.tx-title {
  font-size: 15px;
  font-weight: 500;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.tx-sub {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-top: 3px;
  font-size: 12px;
  color: var(--ledger-muted);
  white-space: nowrap;
  overflow: hidden;
}

.desc {
  overflow: hidden;
  text-overflow: ellipsis;
}

.source-tag {
  flex: 0 0 auto;
  padding: 1px 5px;
  border-radius: 4px;
  font-size: 10px;
  color: var(--ledger-primary);
  background: #fff0f5;
}

.tx-amount {
  flex: 0 0 auto;
  font-size: 16px;
  font-weight: 600;
}

.tx-amount.income {
  color: var(--ledger-success);
}

.delete-btn {
  height: 100%;
}

.fab {
  position: fixed;
  right: 20px;
  bottom: calc(84px + env(safe-area-inset-bottom));
  z-index: 20;
  width: 54px;
  height: 54px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  background: var(--ledger-gradient);
  box-shadow: 0 12px 24px rgba(255, 92, 51, 0.35);
}
</style>
