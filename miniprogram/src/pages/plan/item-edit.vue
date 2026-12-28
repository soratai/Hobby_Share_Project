<template>
  <view class="page">
    <view class="card">
      <text class="section-title">{{ editing ? '编辑每日计划' : '新增每日计划' }}</text>

      <view class="field">
        <text class="field-label">计划内容</text>
        <input
          v-model="form.title"
          class="field-input"
          maxlength="200"
          placeholder="今天要完成什么"
        />
      </view>

      <view class="field">
        <text class="field-label">计划日期</text>
        <picker mode="date" :value="form.plan_date" @change="onDateChange">
          <view class="picker-value">{{ form.plan_date }}</view>
        </picker>
      </view>

      <view class="field">
        <text class="field-label">关联目标</text>
        <picker
          mode="selector"
          :range="goalOptions"
          range-key="title"
          :value="goalIndex"
          @change="onGoalChange"
        >
          <view class="picker-value">{{ goalOptions[goalIndex].title }}</view>
        </picker>
      </view>

      <view class="field">
        <text class="field-label">优先级</text>
        <picker
          mode="selector"
          :range="priorityOptions"
          range-key="label"
          :value="priorityIndex"
          @change="onPriorityChange"
        >
          <view class="picker-value">{{ priorityOptions[priorityIndex].label }}</view>
        </picker>
      </view>

      <view class="field">
        <text class="field-label">预计时长（分钟）</text>
        <input
          v-model="form.estimated_minutes"
          class="field-input"
          type="number"
          maxlength="4"
          placeholder="可不填，例如 30"
        />
      </view>

      <view class="field">
        <text class="field-label">备注</text>
        <textarea
          v-model="form.note"
          class="field-textarea"
          maxlength="1000"
          placeholder="补充说明，可不填"
        />
      </view>

      <view class="primary-button" @click="save">
        {{ saving ? '保存中...' : '保存计划' }}
      </view>

      <view v-if="editing" class="secondary-button" @click="toggleStatus">
        {{ status === 'done' ? '取消完成' : '标记完成' }}
      </view>
      <view v-if="editing" class="danger-button" @click="removeItem">删除计划</view>
    </view>
  </view>
</template>

<script setup>
import { onLoad } from '@dcloudio/uni-app'
import { computed, reactive, ref } from 'vue'
import {
  createItem,
  deleteItem,
  getItem,
  listGoals,
  updateItem,
  updateItemStatus,
} from '../../api/plans'
import { currentMonth, todayString } from '../../utils/date'

const editing = ref(false)
const itemId = ref('')
const month = ref(currentMonth())
const status = ref('todo')
const saving = ref(false)
const goals = ref([])

const form = reactive({
  title: '',
  plan_date: todayString(),
  goal_id: '',
  note: '',
  priority: 'medium',
  estimated_minutes: '',
  version: 1,
})

const goalOptions = computed(() => [
  { id: '', title: '不关联目标' },
  ...goals.value.map((goal) => ({ id: goal.id, title: goal.title })),
])

const goalIndex = computed(() => {
  const index = goalOptions.value.findIndex((item) => item.id === form.goal_id)
  return index >= 0 ? index : 0
})

const priorityOptions = [
  { value: 'low', label: '低优先级' },
  { value: 'medium', label: '中优先级' },
  { value: 'high', label: '高优先级' },
]

const priorityIndex = computed(() => {
  const index = priorityOptions.findIndex((item) => item.value === form.priority)
  return index >= 0 ? index : 1
})

function showError(error) {
  uni.showToast({
    title: (error && error.message) || '操作失败，请稍后重试',
    icon: 'none',
    duration: 2500,
  })
}

onLoad(async (options) => {
  month.value = options.month || currentMonth()
  if (options.date) form.plan_date = options.date
  if (options.goal_id) form.goal_id = options.goal_id

  try {
    goals.value = await listGoals()
  } catch (error) {
    showError(error)
  }

  if (!options.id) return
  editing.value = true
  itemId.value = options.id
  try {
    const data = await getItem(options.id)
    form.title = data.title
    form.plan_date = data.plan_date
    form.goal_id = data.goal_id || ''
    form.note = data.note || ''
    form.priority = data.priority
    form.estimated_minutes =
      data.estimated_minutes === null ? '' : String(data.estimated_minutes)
    form.version = data.version
    status.value = data.status
  } catch (error) {
    showError(error)
  }
})

function onDateChange(event) {
  form.plan_date = event.detail.value
}

function onGoalChange(event) {
  form.goal_id = goalOptions.value[Number(event.detail.value)].id
}

function onPriorityChange(event) {
  form.priority = priorityOptions[Number(event.detail.value)].value
}

async function save() {
  const title = form.title.trim()
  if (!title) {
    uni.showToast({ title: '请输入计划内容', icon: 'none' })
    return
  }

  let minutes = null
  if (form.estimated_minutes !== '') {
    minutes = Number(form.estimated_minutes)
    if (Number.isNaN(minutes) || minutes < 0 || minutes > 1440) {
      uni.showToast({ title: '预计时长需在 0-1440 分钟之间', icon: 'none' })
      return
    }
  }

  if (saving.value) return
  saving.value = true
  try {
    const payload = {
      title,
      plan_date: form.plan_date,
      goal_id: form.goal_id || null,
      note: form.note.trim() || null,
      priority: form.priority,
      estimated_minutes: minutes,
    }
    if (editing.value) {
      payload.version = form.version
      await updateItem(itemId.value, payload)
    } else {
      await createItem(payload)
    }
    uni.showToast({ title: editing.value ? '已保存' : '已创建', icon: 'success' })
    setTimeout(() => uni.navigateBack(), 400)
  } catch (error) {
    showError(error)
  } finally {
    saving.value = false
  }
}

async function toggleStatus() {
  try {
    const nextStatus = status.value === 'done' ? 'todo' : 'done'
    const data = await updateItemStatus(itemId.value, nextStatus, form.version)
    status.value = data.status
    form.version = data.version
    uni.showToast({
      title: data.status === 'done' ? '已完成' : '已取消完成',
      icon: 'none',
    })
  } catch (error) {
    showError(error)
  }
}

function removeItem() {
  uni.showModal({
    title: '删除计划',
    content: '确定删除这条每日计划吗？',
    success: async (res) => {
      if (!res.confirm) return
      try {
        await deleteItem(itemId.value)
        uni.showToast({ title: '已删除', icon: 'success' })
        setTimeout(() => uni.navigateBack(), 400)
      } catch (error) {
        showError(error)
      }
    },
  })
}
</script>

<style scoped>
.field {
  margin-top: 28rpx;
}

.field-label {
  display: block;
  font-size: 25rpx;
  color: #5c6270;
  margin-bottom: 12rpx;
}

.field-input,
.picker-value {
  height: 88rpx;
  line-height: 88rpx;
  background: #fff4f8;
  border-radius: 18rpx;
  padding: 0 24rpx;
  font-size: 28rpx;
  box-sizing: border-box;
}

.field-textarea {
  width: 100%;
  height: 180rpx;
  background: #fff4f8;
  border-radius: 18rpx;
  padding: 20rpx 24rpx;
  font-size: 27rpx;
  box-sizing: border-box;
}

.secondary-button {
  margin-top: 20rpx;
  text-align: center;
  padding: 20rpx 0;
  border-radius: 999rpx;
  background: #fff0f5;
  color: #d92f66;
  font-size: 27rpx;
}

.danger-button {
  margin-top: 20rpx;
  text-align: center;
  padding: 20rpx 0;
  border-radius: 999rpx;
  border: 1rpx solid #ffd6e2;
  color: #f5222d;
  font-size: 26rpx;
}
</style>
