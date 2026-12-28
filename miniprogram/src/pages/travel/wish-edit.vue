<template>
  <view class="page">
    <view class="card">
      <text class="section-title">{{ editing ? '编辑愿望地点' : '添加愿望地点' }}</text>

      <view class="field">
        <text class="field-label">地点名称</text>
        <input
          v-model="form.name"
          class="field-input"
          maxlength="200"
          placeholder="例如：大理洱海"
        />
      </view>

      <view class="field">
        <text class="field-label">位置</text>
        <view class="location-row" @click="chooseLocation">
          <text class="location-name">{{ form.name || '点击选择地点' }}</text>
          <text class="location-action">选择</text>
        </view>
        <text v-if="form.address" class="location-address">{{ form.address }}</text>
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
        <text class="field-label">计划时间</text>
        <view class="date-row">
          <picker
            mode="date"
            :value="form.planned_date || today"
            @change="onDateChange"
          >
            <view class="picker-value flex-value">
              {{ form.planned_date || '暂未设置' }}
            </view>
          </picker>
          <text v-if="form.planned_date" class="clear-date" @click="clearDate">
            清除
          </text>
        </view>
      </view>

      <view class="field">
        <text class="field-label">预算（元）</text>
        <input
          v-model="form.budget"
          class="field-input"
          type="digit"
          maxlength="10"
          placeholder="可不填"
        />
      </view>

      <view class="field">
        <text class="field-label">状态</text>
        <picker
          mode="selector"
          :range="statusOptions"
          range-key="label"
          :value="statusIndex"
          @change="onStatusChange"
        >
          <view class="picker-value">{{ statusOptions[statusIndex].label }}</view>
        </picker>
      </view>

      <view class="field">
        <text class="field-label">备注</text>
        <textarea
          v-model="form.notes"
          class="field-textarea"
          maxlength="1000"
          placeholder="为什么想去这里"
        />
      </view>

      <view class="primary-button" @click="save">
        {{ saving ? '保存中...' : '保存愿望' }}
      </view>
      <view v-if="editing" class="danger-button" @click="removeWish">删除愿望</view>
    </view>
  </view>
</template>

<script setup>
import { onLoad } from '@dcloudio/uni-app'
import { computed, reactive, ref } from 'vue'
import {
  createWish,
  deleteWish,
  listWishlist,
  updateWish,
} from '../../api/travel'
import { todayString } from '../../utils/date'

const editing = ref(false)
const wishId = ref('')
const saving = ref(false)
const today = todayString()

const form = reactive({
  name: '',
  address: '',
  latitude: null,
  longitude: null,
  priority: 'medium',
  planned_date: '',
  budget: '',
  notes: '',
  status: 'wish',
  version: 1,
})

const priorityOptions = [
  { value: 'low', label: '低优先级' },
  { value: 'medium', label: '中优先级' },
  { value: 'high', label: '高优先级' },
]

const statusOptions = [
  { value: 'wish', label: '想去' },
  { value: 'planned', label: '已计划' },
  { value: 'visited', label: '已去过' },
]

const priorityIndex = computed(() => {
  const index = priorityOptions.findIndex((item) => item.value === form.priority)
  return index >= 0 ? index : 1
})

const statusIndex = computed(() => {
  const index = statusOptions.findIndex((item) => item.value === form.status)
  return index >= 0 ? index : 0
})

function showError(error) {
  uni.showToast({
    title: (error && error.message) || '操作失败，请稍后重试',
    icon: 'none',
    duration: 2500,
  })
}

onLoad(async (options) => {
  if (!options.id) return
  editing.value = true
  wishId.value = options.id
  try {
    // 列表接口已包含完整字段，直接查找，避免新增单条接口
    const wishes = await listWishlist()
    const data = wishes.find((item) => item.id === options.id)
    if (!data) throw new Error('愿望地点不存在')
    form.name = data.name
    form.address = data.address || ''
    form.latitude = data.latitude
    form.longitude = data.longitude
    form.priority = data.priority
    form.planned_date = data.planned_date || ''
    form.budget =
      data.budget === null || data.budget === undefined ? '' : String(data.budget)
    form.notes = data.notes || ''
    form.status = data.status
    form.version = data.version
  } catch (error) {
    showError(error)
  }
})

function chooseLocation() {
  uni.chooseLocation({
    success: (res) => {
      form.name = res.name || form.name
      form.address = res.address || ''
      form.latitude = res.latitude
      form.longitude = res.longitude
    },
    fail: () => {
      uni.showToast({ title: '未选择地点', icon: 'none' })
    },
  })
}

function onPriorityChange(event) {
  form.priority = priorityOptions[Number(event.detail.value)].value
}

function onStatusChange(event) {
  form.status = statusOptions[Number(event.detail.value)].value
}

function onDateChange(event) {
  form.planned_date = event.detail.value
}

function clearDate() {
  form.planned_date = ''
}

async function save() {
  const name = form.name.trim()
  if (!name) {
    uni.showToast({ title: '请输入地点名称', icon: 'none' })
    return
  }
  if (form.latitude === null || form.longitude === null) {
    uni.showToast({ title: '请先选择地点位置', icon: 'none' })
    return
  }
  if (
    form.budget !== '' &&
    (Number.isNaN(Number(form.budget)) || Number(form.budget) < 0)
  ) {
    uni.showToast({ title: '预算不能为负数', icon: 'none' })
    return
  }
  if (saving.value) return

  saving.value = true
  try {
    const payload = {
      name,
      address: form.address.trim() || null,
      latitude: form.latitude,
      longitude: form.longitude,
      priority: form.priority,
      planned_date: form.planned_date || null,
      budget: form.budget === '' ? null : Number(form.budget),
      notes: form.notes.trim() || null,
      status: form.status,
    }
    if (editing.value) {
      payload.version = form.version
      await updateWish(wishId.value, payload)
    } else {
      await createWish(payload)
    }
    uni.showToast({ title: editing.value ? '已保存' : '已添加', icon: 'success' })
    setTimeout(() => uni.navigateBack(), 400)
  } catch (error) {
    showError(error)
  } finally {
    saving.value = false
  }
}

function removeWish() {
  uni.showModal({
    title: '删除愿望地点',
    content: '确定删除这个愿望地点吗？',
    success: async (res) => {
      if (!res.confirm) return
      try {
        await deleteWish(wishId.value)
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
  height: 84rpx;
  line-height: 84rpx;
  background: #fff4f8;
  border-radius: 18rpx;
  padding: 0 22rpx;
  font-size: 27rpx;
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

.location-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #fff4f8;
  border-radius: 18rpx;
  padding: 22rpx;
}

.location-name {
  flex: 1;
  font-size: 27rpx;
  color: #1f2329;
}

.location-action {
  font-size: 24rpx;
  color: #d92f66;
}

.location-address {
  display: block;
  margin-top: 8rpx;
  font-size: 21rpx;
  color: #9aa0ac;
}

.date-row {
  display: flex;
  align-items: center;
  gap: 16rpx;
}

.flex-value {
  flex: 1;
}

.clear-date {
  font-size: 23rpx;
  color: #b0b6c1;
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
