<template>
  <view class="page">
    <view class="month-bar">
      <text class="month-arrow" @click="changeMonth(-1)">‹</text>
      <text class="month-label">{{ monthLabel }}</text>
      <text class="month-arrow" @click="changeMonth(1)">›</text>
    </view>

    <view v-if="!loggedIn" class="card login-card">
      <text class="section-title">登录后使用计划</text>
      <view class="empty">登录后可以编辑月计划、记录完成情况，并把目标拆解成每日任务</view>
      <view class="primary-button" @click="goLogin">去登录</view>
    </view>

    <template v-else>
      <view class="stats-card">
        <view class="stat">
          <text class="stat-value">{{ plan.stats.total }}</text>
          <text class="stat-label">总计划</text>
        </view>
        <view class="stat">
          <text class="stat-value">{{ plan.stats.done }}</text>
          <text class="stat-label">已完成</text>
        </view>
        <view class="stat">
          <text class="stat-value">{{ plan.stats.completion_rate }}%</text>
          <text class="stat-label">完成率</text>
        </view>
        <view class="stat">
          <text class="stat-value">{{ plan.stats.streak }}</text>
          <text class="stat-label">连续天数</text>
        </view>
      </view>

      <view class="actions">
        <view class="action-btn" @click="addGoal">新建目标</view>
        <view class="action-btn action-btn-primary" @click="addItem">添加今日计划</view>
      </view>

      <view class="card">
        <view class="section-head">
          <text class="section-title">本月目标</text>
          <text class="section-action" @click="addGoal">+ 新建</text>
        </view>
        <view v-if="!plan.goals.length" class="empty">本月还没有目标</view>
        <view
          v-for="goal in plan.goals"
          :key="goal.id"
          class="goal"
          @click="editGoal(goal)"
        >
          <view class="goal-top">
            <view class="goal-main">
              <view class="goal-title-row">
                <text class="goal-title">{{ goal.title }}</text>
                <text v-if="!goal.is_me" class="owner-tag">
                  {{ goal.owner_name }}
                </text>
              </view>
              <text class="goal-meta">{{ goal.target_date }} · {{ goal.category }}</text>
            </view>
            <text class="goal-count">{{ goal.done_items }}/{{ goal.total_items }}</text>
          </view>
          <view class="progress-track">
            <view class="progress-fill" :style="{ width: `${goal.progress}%` }" />
          </view>
          <view class="goal-bottom">
            <text class="goal-percent">{{ goal.progress }}%</text>
            <text class="goal-action" @click.stop="openBreakdown(goal)">拆解为每日计划</text>
          </view>
        </view>
      </view>

      <view class="card items-card">
        <view class="section-head">
          <text class="section-title">每日计划</text>
          <text class="section-action" @click="addItem">+ 添加</text>
        </view>
        <view v-if="!groups.length" class="empty">本月还没有每日计划</view>
        <view v-for="group in groups" :key="group.date" class="day-group">
          <view class="day-head">
            <text class="day-label" :class="{ today: group.date === today }">
              {{ group.label }}
            </text>
            <text v-if="group.date === today" class="today-tag">今天</text>
            <text class="day-week">{{ group.weekday }}</text>
          </view>
          <view
            v-for="item in group.items"
            :key="item.id"
            class="item-row"
            @click="editItem(item)"
          >
            <view
              class="check"
              :class="{ done: item.status === 'done' }"
              @click.stop="toggleItem(item)"
            >
              <text v-if="item.status === 'done'">✓</text>
            </view>
            <view class="item-main">
              <text class="item-title" :class="{ done: item.status === 'done' }">
                {{ item.title }}
              </text>
              <view class="item-meta">
                <text v-if="item.goal_title" class="tag">{{ item.goal_title }}</text>
                <text v-if="!item.is_me" class="owner-tag small">
                  {{ item.owner_name }}
                </text>
                <text v-if="item.estimated_minutes" class="meta">
                  {{ item.estimated_minutes }} 分钟
                </text>
                <text class="priority" :class="item.priority">
                  {{ priorityLabel(item.priority) }}
                </text>
              </view>
            </view>
          </view>
        </view>
      </view>
    </template>
  </view>
</template>

<script setup>
import { computed, ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { getPlanMonth, updateItemStatus } from '../../api/plans'
import { isLoggedIn } from '../../utils/auth'
import {
  currentMonth,
  formatDateLabel,
  formatMonthLabel,
  shiftMonth,
  todayString,
  weekdayLabel,
} from '../../utils/date'

const month = ref(currentMonth())
const loggedIn = ref(false)
const loading = ref(false)
const updating = ref(false)
const today = todayString()
const plan = ref({
  goals: [],
  items: [],
  stats: { total: 0, done: 0, completion_rate: 0, streak: 0 },
})

const monthLabel = computed(() => formatMonthLabel(month.value))

const groups = computed(() => {
  const map = new Map()
  for (const item of plan.value.items) {
    if (!map.has(item.plan_date)) map.set(item.plan_date, [])
    map.get(item.plan_date).push(item)
  }
  return Array.from(map.entries()).map(([date, items]) => ({
    date,
    label: formatDateLabel(date),
    weekday: weekdayLabel(date),
    items,
  }))
})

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
    plan.value = {
      goals: [],
      items: [],
      stats: { total: 0, done: 0, completion_rate: 0, streak: 0 },
    }
    return
  }
  loading.value = true
  try {
    plan.value = await getPlanMonth(month.value)
  } catch (error) {
    showError(error)
  } finally {
    loading.value = false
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

function addGoal() {
  uni.navigateTo({ url: `/pages/plan/goal-edit?month=${month.value}` })
}

function editGoal(goal) {
  uni.navigateTo({
    url: `/pages/plan/goal-edit?id=${goal.id}&month=${month.value}`,
  })
}

function addItem() {
  uni.navigateTo({
    url: `/pages/plan/item-edit?date=${today}&month=${month.value}`,
  })
}

function editItem(item) {
  uni.navigateTo({
    url: `/pages/plan/item-edit?id=${item.id}&month=${month.value}`,
  })
}

function openBreakdown(goal) {
  uni.navigateTo({
    url: `/pages/plan/breakdown?id=${goal.id}&month=${month.value}`,
  })
}

function priorityLabel(priority) {
  if (priority === 'high') return '高优先级'
  if (priority === 'low') return '低优先级'
  return '中优先级'
}

async function toggleItem(item) {
  if (updating.value) return
  updating.value = true
  try {
    const nextStatus = item.status === 'done' ? 'todo' : 'done'
    await updateItemStatus(item.id, nextStatus, item.version)
    await load()
  } catch (error) {
    showError(error)
  } finally {
    updating.value = false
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

.login-card {
  margin-top: 12rpx;
}

.stats-card {
  display: flex;
  justify-content: space-between;
  background: linear-gradient(135deg, #f4568a 0%, #d92f66 100%);
  border-radius: 26rpx;
  padding: 28rpx 18rpx;
  color: #ffffff;
}

.stat {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8rpx;
}

.stat-value {
  font-size: 38rpx;
  font-weight: 700;
}

.stat-label {
  font-size: 21rpx;
  opacity: 0.82;
}

.actions {
  display: flex;
  gap: 18rpx;
  margin: 22rpx 0;
}

.action-btn {
  flex: 1;
  text-align: center;
  padding: 20rpx 0;
  border-radius: 999rpx;
  background: #ffffff;
  color: #d92f66;
  font-size: 26rpx;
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

.section-action {
  font-size: 24rpx;
  color: #f4568a;
}

.goal {
  padding: 22rpx 0;
  border-bottom: 1rpx solid #ffe8ef;
}

.goal:last-child {
  border-bottom: none;
}

.goal-top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16rpx;
}

.goal-main {
  flex: 1;
}

.goal-title-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10rpx;
}

.owner-tag {
  font-size: 19rpx;
  color: #4e8cff;
  background: #eef4ff;
  border-radius: 999rpx;
  padding: 2rpx 10rpx;
}

.owner-tag.small {
  font-size: 18rpx;
}

.goal-title {
  display: block;
  font-size: 29rpx;
  font-weight: 600;
}

.goal-meta {
  display: block;
  margin-top: 8rpx;
  font-size: 22rpx;
  color: #9aa0ac;
}

.goal-count {
  font-size: 24rpx;
  color: #d92f66;
  font-weight: 600;
}

.progress-track {
  height: 12rpx;
  border-radius: 999rpx;
  background: #ffe3ec;
  margin-top: 18rpx;
  overflow: hidden;
}

.progress-fill {
  height: 100%;
  border-radius: 999rpx;
  background: linear-gradient(90deg, #f4568a 0%, #ff8fb1 100%);
  transition: width 0.2s ease;
}

.goal-bottom {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 12rpx;
}

.goal-percent {
  font-size: 22rpx;
  color: #9aa0ac;
}

.goal-action {
  font-size: 23rpx;
  color: #d92f66;
}

.items-card {
  margin-top: 22rpx;
}

.day-group {
  margin-top: 18rpx;
}

.day-head {
  display: flex;
  align-items: center;
  gap: 10rpx;
  padding-bottom: 10rpx;
}

.day-label {
  font-size: 25rpx;
  font-weight: 600;
  color: #5c6270;
}

.day-label.today {
  color: #d92f66;
}

.today-tag {
  font-size: 20rpx;
  color: #ffffff;
  background: #f4568a;
  border-radius: 999rpx;
  padding: 2rpx 12rpx;
}

.day-week {
  margin-left: auto;
  font-size: 21rpx;
  color: #b0b6c1;
}

.item-row {
  display: flex;
  align-items: flex-start;
  gap: 16rpx;
  padding: 16rpx 0;
}

.check {
  width: 38rpx;
  height: 38rpx;
  border-radius: 50%;
  border: 2rpx solid #ffb3c9;
  color: #ffffff;
  font-size: 24rpx;
  line-height: 34rpx;
  text-align: center;
  flex-shrink: 0;
  margin-top: 2rpx;
}

.check.done {
  background: #f4568a;
  border-color: #f4568a;
}

.item-main {
  flex: 1;
}

.item-title {
  display: block;
  font-size: 28rpx;
  line-height: 1.5;
}

.item-title.done {
  color: #b0b6c1;
  text-decoration: line-through;
}

.item-meta {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 12rpx;
  margin-top: 8rpx;
}

.tag {
  font-size: 20rpx;
  color: #d92f66;
  background: #fff0f5;
  border-radius: 999rpx;
  padding: 3rpx 12rpx;
}

.meta {
  font-size: 21rpx;
  color: #9aa0ac;
}

.priority {
  font-size: 20rpx;
  color: #9aa0ac;
}

.priority.high {
  color: #f5222d;
}

.priority.medium {
  color: #d48806;
}

.priority.low {
  color: #8c8c8c;
}
</style>
