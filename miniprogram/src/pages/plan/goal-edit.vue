<template>
  <view class="page">
    <view class="card">
      <text class="section-title">{{ editing ? '编辑目标' : '新建目标' }}</text>

      <view class="field">
        <text class="field-label">目标名称</text>
        <input
          v-model="form.title"
          class="field-input"
          maxlength="200"
          placeholder="例如：三个月内学会游泳"
        />
      </view>

      <view class="field">
        <text class="field-label">目标日期</text>
        <picker mode="date" :value="form.target_date" @change="onDateChange">
          <view class="picker-value">{{ form.target_date }}</view>
        </picker>
      </view>

      <view class="field">
        <text class="field-label">分类</text>
        <input
          v-model="form.category"
          class="field-input"
          maxlength="32"
          placeholder="例如：学习、健康、旅行"
        />
      </view>

      <view class="field">
        <text class="field-label">目标描述</text>
        <textarea
          v-model="form.description"
          class="field-textarea"
          maxlength="2000"
          placeholder="写下为什么要完成这个目标"
        />
      </view>

      <view class="field-row">
        <text class="field-label">标记为已完成</text>
        <switch
          :checked="form.status === 'done'"
          color="#f4568a"
          @change="onStatusChange"
        />
      </view>

      <view class="primary-button" @click="save">
        {{ saving ? '保存中...' : '保存目标' }}
      </view>

      <view v-if="editing" class="secondary-button" @click="goBreakdown">
        拆解为每日计划
      </view>
      <view v-if="editing" class="danger-button" @click="removeGoal">
        删除目标
      </view>
    </view>
  </view>
</template>

<script setup>
import { onLoad } from '@dcloudio/uni-app'
import { reactive, ref } from 'vue'
import {
  createGoal,
  deleteGoal,
  getGoal,
  updateGoal,
} from '../../api/plans'
import { currentMonth, monthEndDate } from '../../utils/date'

const editing = ref(false)
const goalId = ref('')
const month = ref(currentMonth())
const saving = ref(false)
const form = reactive({
  title: '',
  description: '',
  target_date: monthEndDate(currentMonth()),
  category: '个人',
  status: 'active',
  version: 1,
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
  form.target_date = monthEndDate(month.value)

  if (options.id) {
    editing.value = true
    goalId.value = options.id
    try {
      const data = await getGoal(options.id)
      form.title = data.title
      form.description = data.description || ''
      form.target_date = data.target_date
      form.category = data.category
      form.status = data.status
      form.version = data.version
    } catch (error) {
      showError(error)
    }
  }
})

function onDateChange(event) {
  form.target_date = event.detail.value
}

function onStatusChange(event) {
  form.status = event.detail.value ? 'done' : 'active'
}

async function save() {
  const title = form.title.trim()
  if (!title) {
    uni.showToast({ title: '请输入目标名称', icon: 'none' })
    return
  }
  if (saving.value) return

  saving.value = true
  try {
    const payload = {
      title,
      description: form.description.trim() || null,
      target_date: form.target_date,
      category: form.category.trim() || '个人',
      status: form.status,
    }
    if (editing.value) {
      payload.version = form.version
      await updateGoal(goalId.value, payload)
    } else {
      await createGoal(payload)
    }
    uni.showToast({ title: editing.value ? '已保存' : '已创建', icon: 'success' })
    setTimeout(() => uni.navigateBack(), 400)
  } catch (error) {
    showError(error)
  } finally {
    saving.value = false
  }
}

function goBreakdown() {
  uni.navigateTo({
    url: `/pages/plan/breakdown?id=${goalId.value}&month=${month.value}`,
  })
}

function removeGoal() {
  uni.showModal({
    title: '删除目标',
    content: '关联的每日计划会保留，但会解除与该目标的关系。',
    success: async (res) => {
      if (!res.confirm) return
      try {
        await deleteGoal(goalId.value)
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
  height: 200rpx;
  background: #fff4f8;
  border-radius: 18rpx;
  padding: 20rpx 24rpx;
  font-size: 27rpx;
  box-sizing: border-box;
}

.field-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 30rpx;
}

.field-row .field-label {
  margin-bottom: 0;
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
