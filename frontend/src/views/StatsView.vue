<template>
  <div class="page stats-page">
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

      <div class="stats-summary">
        <div class="summary-label">{{ type === 'expense' ? '总支出' : '总收入' }}</div>
        <div class="summary-amount money">
          <span class="yuan">¥</span>{{ money(total) }}
        </div>
        <div class="summary-sub">共 {{ typeCount }} 笔记录</div>
      </div>
    </div>

    <div class="content">
      <div class="type-switch card">
        <button
          type="button"
          class="type-item"
          :class="{ active: type === 'expense' }"
          @click="type = 'expense'"
        >
          支出
        </button>
        <button
          type="button"
          class="type-item"
          :class="{ active: type === 'income' }"
          @click="type = 'income'"
        >
          收入
        </button>
      </div>

      <div class="chart-card card">
        <div class="card-title">每日趋势</div>
        <div v-if="dailyBars.length" class="bar-chart">
          <div v-for="(bar, index) in dailyBars" :key="bar.date" class="bar-col">
            <div class="bar-wrap">
              <div class="bar" :class="type" :style="{ height: bar.height + '%' }"></div>
            </div>
            <span class="bar-label">{{ showLabel(index) ? bar.label : '' }}</span>
          </div>
        </div>
        <van-empty v-else description="本月暂无数据" image-size="70" />
      </div>

      <div class="chart-card card">
        <div class="card-title">分类占比</div>
        <template v-if="categoryStats.length">
          <div v-for="item in categoryStats" :key="item.category_id" class="stat-row">
            <span
              class="stat-icon"
              :style="{ color: item.color, background: item.color + '1a' }"
            >
              <van-icon :name="item.icon" size="18" />
            </span>
            <div class="stat-main">
              <div class="stat-line">
                <span class="stat-name">
                  {{ item.name }}
                  <em>{{ item.count }} 笔</em>
                </span>
                <b class="money">¥{{ money(item.amount) }}</b>
              </div>
              <div class="progress">
                <div
                  class="progress-inner"
                  :style="{ width: item.percentage + '%', background: item.color }"
                ></div>
              </div>
              <div class="stat-percent">{{ item.percentage }}%</div>
            </div>
          </div>
        </template>
        <van-empty v-else description="本月暂无数据" image-size="70" />
      </div>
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
import dayjs from 'dayjs'
import { computed, onMounted, ref } from 'vue'
import { showToast } from 'vant'

import BottomNav from '../components/BottomNav.vue'
import { fetchStats } from '../api/ledger'
import { currentMonth, money, monthTitle, shiftMonth } from '../utils/format'

const month = ref(currentMonth())
const type = ref('expense')
const stats = ref({ expense: 0, income: 0, balance: 0, count: 0, by_category: [], daily: [] })
const loading = ref(false)
const monthPickerVisible = ref(false)
const pickerValue = ref(month.value.split('-'))
const minDate = new Date(2020, 0, 1)
const maxDate = new Date(2035, 11, 31)

const isCurrentMonth = computed(() => month.value === currentMonth())

const total = computed(() =>
  type.value === 'expense' ? stats.value.expense : stats.value.income,
)

const categoryStats = computed(() =>
  (stats.value.by_category || []).filter((item) => item.type === type.value),
)

const typeCount = computed(() =>
  categoryStats.value.reduce((sum, item) => sum + item.count, 0),
)

const dailyBars = computed(() => {
  const rows = (stats.value.daily || [])
    .map((day) => ({
      date: day.date,
      value: type.value === 'expense' ? day.expense : day.income,
    }))
    .filter((day) => day.value > 0)
  const max = Math.max(...rows.map((day) => day.value), 0)
  return rows.map((day) => ({
    ...day,
    height: max ? Math.max(8, Math.round((day.value / max) * 100)) : 0,
    label: dayjs(day.date).format('D'),
  }))
})

function showLabel(index) {
  return (
    index === 0 ||
    index === dailyBars.value.length - 1 ||
    index % 3 === 0
  )
}

async function load() {
  loading.value = true
  try {
    stats.value = await fetchStats({ month: month.value })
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
</script>

<style scoped>
.stats-page {
  background: var(--ledger-bg);
}

.month-text {
  min-width: 96px;
  text-align: center;
}

.stats-summary {
  position: relative;
  z-index: 1;
  margin-top: 26px;
}

.summary-label {
  font-size: 13px;
  color: rgba(255, 255, 255, 0.78);
}

.summary-amount {
  margin-top: 6px;
  font-size: 38px;
  font-weight: 700;
  line-height: 1.1;
}

.summary-amount .yuan {
  font-size: 20px;
  margin-right: 4px;
  opacity: 0.85;
}

.summary-sub {
  margin-top: 8px;
  font-size: 12px;
  color: rgba(255, 255, 255, 0.72);
}

.content {
  padding: 14px 14px 8px;
}

.type-switch {
  display: flex;
  gap: 8px;
  padding: 4px;
  margin-bottom: 12px;
}

.type-item {
  flex: 1;
  border: none;
  background: transparent;
  padding: 9px 0;
  border-radius: 11px;
  font-size: 14px;
  font-weight: 600;
  color: var(--ledger-muted);
  transition: all 0.2s ease;
}

.type-item.active {
  color: var(--ledger-primary);
  background: #fff2f7;
}

.chart-card {
  padding: 16px;
  margin-bottom: 12px;
}

.card-title {
  font-size: 14px;
  font-weight: 600;
  margin-bottom: 16px;
}

.bar-chart {
  display: flex;
  align-items: flex-end;
  gap: 3px;
  height: 130px;
  padding-top: 6px;
}

.bar-col {
  flex: 1;
  min-width: 0;
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: flex-end;
}

.bar-wrap {
  width: 100%;
  flex: 1;
  display: flex;
  align-items: flex-end;
  justify-content: center;
}

.bar {
  width: 70%;
  max-width: 12px;
  min-height: 2px;
  border-radius: 4px 4px 2px 2px;
  background: var(--ledger-gradient);
  transition: height 0.3s ease;
}

.bar.income {
  background: linear-gradient(180deg, #4ade80 0%, #16a34a 100%);
}

.bar-label {
  margin-top: 6px;
  height: 14px;
  font-size: 9px;
  color: var(--ledger-muted);
}

.stat-row {
  display: flex;
  gap: 12px;
  padding: 12px 0;
  border-bottom: 1px solid var(--ledger-line);
}

.stat-row:last-child {
  border-bottom: none;
}

.stat-icon {
  width: 38px;
  height: 38px;
  flex: 0 0 38px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.stat-main {
  flex: 1;
  min-width: 0;
}

.stat-line {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 14px;
}

.stat-name em {
  margin-left: 4px;
  font-style: normal;
  font-size: 11px;
  color: var(--ledger-muted);
}

.stat-line b {
  font-size: 14px;
}

.progress {
  position: relative;
  height: 6px;
  margin-top: 8px;
  border-radius: 3px;
  background: #f1f2f6;
  overflow: hidden;
}

.progress-inner {
  height: 100%;
  border-radius: 3px;
  transition: width 0.3s ease;
}

.stat-percent {
  margin-top: 4px;
  font-size: 10px;
  color: var(--ledger-muted);
  text-align: right;
}
</style>
