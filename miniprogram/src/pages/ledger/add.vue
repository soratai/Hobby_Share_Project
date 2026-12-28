<template>
  <view class="page">
    <view class="card">
      <view class="type-switch">
        <view
          class="type-item"
          :class="{ active: type === 'expense' }"
          @click="selectType('expense')"
        >
          支出
        </view>
        <view
          class="type-item"
          :class="{ active: type === 'income' }"
          @click="selectType('income')"
        >
          收入
        </view>
      </view>

      <view class="amount-row">
        <text class="currency">￥</text>
        <input
          v-model="form.amount"
          class="amount-input"
          type="digit"
          maxlength="12"
          placeholder="0.00"
        />
      </view>

      <text class="field-label">分类</text>
      <view class="category-grid">
        <view
          v-for="category in visibleCategories"
          :key="category.id"
          class="category"
          :class="{ selected: form.category_id === category.id }"
          @click="selectCategory(category)"
        >
          <view class="category-icon" :style="{ background: category.color }">
            {{ category.name.slice(0, 1) }}
          </view>
          <text class="category-name">{{ category.name }}</text>
        </view>
      </view>

      <view class="field">
        <text class="field-label">商户</text>
        <input
          v-model="form.merchant"
          class="field-input"
          maxlength="128"
          placeholder="例如：便利店、地铁"
        />
      </view>

      <view class="field">
        <text class="field-label">备注</text>
        <input
          v-model="form.description"
          class="field-input"
          maxlength="255"
          placeholder="可不填"
        />
      </view>

      <view class="field-row">
        <view class="field-half">
          <text class="field-label">日期</text>
          <picker mode="date" :value="form.date" @change="onDateChange">
            <view class="picker-value">{{ form.date }}</view>
          </picker>
        </view>
        <view class="field-half">
          <text class="field-label">时间</text>
          <picker mode="time" :value="form.time" @change="onTimeChange">
            <view class="picker-value">{{ form.time }}</view>
          </picker>
        </view>
      </view>

      <view class="primary-button" @click="save">
        {{ saving ? '保存中...' : '保存' }}
      </view>
    </view>
  </view>
</template>

<script setup>
import { computed, reactive, ref } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { createTransaction, getCategories } from '../../api/ledger'
import { nowTimeString, todayString } from '../../utils/date'

const type = ref('expense')
const categories = ref([])
const saving = ref(false)

const form = reactive({
  amount: '',
  category_id: null,
  merchant: '',
  description: '',
  date: todayString(),
  time: nowTimeString(),
})

const visibleCategories = computed(() =>
  categories.value.filter((category) => category.type === type.value)
)

function showError(error) {
  uni.showToast({
    title: (error && error.message) || '操作失败，请稍后重试',
    icon: 'none',
    duration: 2500,
  })
}

function ensureCategory() {
  const list = visibleCategories.value
  if (!list.some((category) => category.id === form.category_id)) {
    form.category_id = list.length ? list[0].id : null
  }
}

onLoad(async () => {
  try {
    categories.value = await getCategories()
    ensureCategory()
  } catch (error) {
    showError(error)
  }
})

function selectType(nextType) {
  type.value = nextType
  ensureCategory()
}

function selectCategory(category) {
  form.category_id = category.id
}

function onDateChange(event) {
  form.date = event.detail.value
}

function onTimeChange(event) {
  form.time = event.detail.value
}

async function save() {
  if (saving.value) return

  if (!/^\d+(\.\d{1,2})?$/.test(form.amount) || Number(form.amount) <= 0) {
    uni.showToast({ title: '请输入正确的金额，最多两位小数', icon: 'none' })
    return
  }
  if (!form.category_id) {
    uni.showToast({ title: '请选择分类', icon: 'none' })
    return
  }

  saving.value = true
  try {
    await createTransaction({
      type: type.value,
      amount: Number(form.amount),
      category_id: form.category_id,
      merchant: form.merchant.trim(),
      description: form.description.trim(),
      occurred_at: `${form.date}T${form.time}:00`,
    })
    uni.showToast({ title: '已记账', icon: 'success' })
    setTimeout(() => uni.navigateBack(), 400)
  } catch (error) {
    showError(error)
  } finally {
    saving.value = false
  }
}
</script>

<style scoped>
.type-switch {
  display: flex;
  gap: 8rpx;
  padding: 4rpx;
  background: #f5f6fa;
  border-radius: 14rpx;
}

.type-item {
  flex: 1;
  text-align: center;
  padding: 14rpx 0;
  border-radius: 11rpx;
  font-size: 27rpx;
  color: #9aa0ac;
}

.type-item.active {
  background: #ffffff;
  color: #d92f66;
  font-weight: 600;
  box-shadow: 0 4rpx 12rpx rgba(31, 35, 41, 0.06);
}

.amount-row {
  display: flex;
  align-items: baseline;
  gap: 10rpx;
  padding: 30rpx 4rpx 12rpx;
}

.currency {
  font-size: 36rpx;
  color: #d92f66;
  font-weight: 600;
}

.amount-input {
  flex: 1;
  font-size: 64rpx;
  font-weight: 700;
  color: #1f2329;
}

.field-label {
  display: block;
  font-size: 25rpx;
  color: #5c6270;
  margin: 24rpx 0 12rpx;
}

.category-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 18rpx 0;
}

.category {
  width: 20%;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8rpx;
  padding: 10rpx 0;
  border-radius: 16rpx;
}

.category.selected {
  background: #fff0f5;
}

.category-icon {
  width: 62rpx;
  height: 62rpx;
  border-radius: 20rpx;
  color: #ffffff;
  font-size: 25rpx;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: center;
}

.category-name {
  font-size: 21rpx;
  color: #5c6270;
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

.field-row {
  display: flex;
  gap: 18rpx;
}

.field-half {
  flex: 1;
}
</style>
