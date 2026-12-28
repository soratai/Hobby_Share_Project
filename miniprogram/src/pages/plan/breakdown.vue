<template>
  <view class="page">
    <view class="card goal-info">
      <text class="goal-title">{{ goalTitle || '目标拆解' }}</text>
      <text class="muted">把目标拆成可以每天执行的小计划，完成后回到日历勾选</text>
    </view>

    <view class="card">
      <view v-for="(row, index) in rows" :key="index" class="row">
        <view class="row-head">
          <text class="row-index">第 {{ index + 1 }} 天</text>
          <text v-if="rows.length > 1" class="remove" @click="removeRow(index)">
            删除
          </text>
        </view>

        <picker
          mode="date"
          :value="row.plan_date"
          @change="onDateChange(index, $event)"
        >
          <view class="picker-value">{{ row.plan_date }}</view>
        </picker>

        <input
          v-model="row.title"
          class="field-input"
          maxlength="200"
          placeholder="这一天要完成什么"
        />
      </view>

      <view class="add-row" @click="addRow">+ 添加一行</view>

      <view class="primary-button" @click="submit">
        {{ saving ? '生成中...' : '生成每日计划' }}
      </view>
    </view>
  </view>
</template>

<script setup>
import { onLoad } from '@dcloudio/uni-app'
import { ref } from 'vue'
import { breakdownGoal, getGoal } from '../../api/plans'
import { addDays, todayString } from '../../utils/date'

const goalId = ref('')
const goalTitle = ref('')
const saving = ref(false)
const rows = ref([{ plan_date: todayString(), title: '' }])

function showError(error) {
  uni.showToast({
    title: (error && error.message) || '操作失败，请稍后重试',
    icon: 'none',
    duration: 2500,
  })
}

onLoad(async (options) => {
  goalId.value = options.id || ''
  if (!goalId.value) {
    uni.showToast({ title: '目标不存在', icon: 'none' })
    return
  }
  try {
    const goal = await getGoal(goalId.value)
    goalTitle.value = goal.title
  } catch (error) {
    showError(error)
  }
})

function onDateChange(index, event) {
  rows.value[index].plan_date = event.detail.value
}

function addRow() {
  const last = rows.value[rows.value.length - 1]
  rows.value.push({
    plan_date: addDays(last.plan_date, 1),
    title: '',
  })
}

function removeRow(index) {
  if (rows.value.length <= 1) return
  rows.value.splice(index, 1)
}

async function submit() {
  if (saving.value) return

  const items = rows.value.map((row) => ({
    plan_date: row.plan_date,
    title: row.title.trim(),
    priority: 'medium',
  }))
  if (items.some((item) => !item.title)) {
    uni.showToast({ title: '请填写每一行的计划内容', icon: 'none' })
    return
  }

  saving.value = true
  try {
    await breakdownGoal(goalId.value, items)
    uni.showToast({ title: '已生成每日计划', icon: 'success' })
    setTimeout(() => uni.navigateBack(), 500)
  } catch (error) {
    showError(error)
  } finally {
    saving.value = false
  }
}
</script>

<style scoped>
.goal-info {
  margin-bottom: 22rpx;
}

.goal-title {
  display: block;
  font-size: 32rpx;
  font-weight: 600;
  margin-bottom: 10rpx;
}

.row {
  padding: 22rpx 0;
  border-bottom: 1rpx solid #ffe8ef;
}

.row-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 14rpx;
}

.row-index {
  font-size: 25rpx;
  color: #d92f66;
  font-weight: 600;
}

.remove {
  font-size: 23rpx;
  color: #b0b6c1;
}

.picker-value,
.field-input {
  height: 84rpx;
  line-height: 84rpx;
  background: #fff4f8;
  border-radius: 18rpx;
  padding: 0 22rpx;
  font-size: 27rpx;
  box-sizing: border-box;
}

.field-input {
  margin-top: 14rpx;
}

.add-row {
  text-align: center;
  padding: 22rpx 0;
  font-size: 25rpx;
  color: #d92f66;
}
</style>
