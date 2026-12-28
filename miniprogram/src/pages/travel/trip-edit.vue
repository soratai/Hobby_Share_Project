<template>
  <view class="page">
    <view class="card">
      <text class="section-title">{{ editing ? '编辑旅行' : '记录一次旅行' }}</text>

      <view class="cover-area" @click="uploadCover">
        <image
          v-if="form.cover_url"
          class="cover"
          :src="form.cover_url"
          mode="aspectFill"
        />
        <view v-else class="cover placeholder">
          <text>{{ uploading ? '上传中...' : '上传旅行封面' }}</text>
        </view>
      </view>

      <view class="field">
        <text class="field-label">旅行标题</text>
        <input
          v-model="form.title"
          class="field-input"
          maxlength="200"
          placeholder="例如：成都周末"
        />
      </view>

      <view class="field-row">
        <view class="field-half">
          <text class="field-label">开始日期</text>
          <picker mode="date" :value="form.start_date" @change="onStartDate">
            <view class="picker-value">{{ form.start_date }}</view>
          </picker>
        </view>
        <view class="field-half">
          <text class="field-label">结束日期</text>
          <picker mode="date" :value="form.end_date" @change="onEndDate">
            <view class="picker-value">{{ form.end_date }}</view>
          </picker>
        </view>
      </view>

      <view class="field">
        <text class="field-label">同行人</text>
        <input
          v-model="form.companions"
          class="field-input"
          maxlength="200"
          placeholder="可不填"
        />
      </view>

      <view class="field">
        <text class="field-label">标签</text>
        <input
          v-model="form.tagsText"
          class="field-input"
          maxlength="200"
          placeholder="用逗号分隔，例如：周末、美食"
        />
      </view>

      <view class="field">
        <text class="field-label">旅行记录</text>
        <textarea
          v-model="form.notes"
          class="field-textarea"
          maxlength="5000"
          placeholder="写下这次旅行的回忆"
        />
      </view>

      <view class="places-head">
        <text class="field-label">旅行地点</text>
        <text class="add-place" @click="choosePlace">+ 选择地点</text>
      </view>

      <view v-if="!form.places.length" class="empty">还没有地点，添加后会显示在地图上</view>
      <view v-for="(place, index) in form.places" :key="index" class="place">
        <view class="place-main">
          <text class="place-name">{{ place.name }}</text>
          <text class="place-address">{{ place.address || '未填写地址' }}</text>
        </view>
        <text class="remove" @click="removePlace(index)">删除</text>
      </view>

      <view class="primary-button" @click="save">
        {{ saving ? '保存中...' : '保存旅行' }}
      </view>
      <view v-if="editing" class="danger-button" @click="removeTrip">删除旅行</view>
    </view>
  </view>
</template>

<script setup>
import { onLoad } from '@dcloudio/uni-app'
import { reactive, ref } from 'vue'
import {
  createTrip,
  deleteTrip,
  getTrip,
  updateTrip,
} from '../../api/travel'
import { todayString } from '../../utils/date'
import { chooseAndUploadImages } from '../../utils/upload'

const editing = ref(false)
const tripId = ref('')
const saving = ref(false)
const uploading = ref(false)

const form = reactive({
  title: '',
  start_date: todayString(),
  end_date: todayString(),
  companions: '',
  tagsText: '',
  notes: '',
  cover_url: '',
  places: [],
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
  if (!options.id) return
  editing.value = true
  tripId.value = options.id
  try {
    const data = await getTrip(options.id)
    form.title = data.title
    form.start_date = data.start_date
    form.end_date = data.end_date
    form.companions = data.companions || ''
    form.tagsText = (data.tags || []).join('、')
    form.notes = data.notes || ''
    form.cover_url = data.cover_url || ''
    form.places = (data.places || []).map((place) => ({
      name: place.name,
      address: place.address || '',
      latitude: place.latitude,
      longitude: place.longitude,
    }))
    form.version = data.version
  } catch (error) {
    showError(error)
  }
})

function onStartDate(event) {
  form.start_date = event.detail.value
}

function onEndDate(event) {
  form.end_date = event.detail.value
}

function choosePlace() {
  uni.chooseLocation({
    success: (res) => {
      form.places.push({
        name: res.name || '未命名地点',
        address: res.address || '',
        latitude: res.latitude,
        longitude: res.longitude,
      })
    },
    fail: () => {
      uni.showToast({ title: '未选择地点', icon: 'none' })
    },
  })
}

function removePlace(index) {
  form.places.splice(index, 1)
}

async function uploadCover() {
  if (uploading.value) return
  uploading.value = true
  try {
    const urls = await chooseAndUploadImages({ count: 1 })
    form.cover_url = urls[0] || ''
  } catch (error) {
    showError(error)
  } finally {
    uploading.value = false
  }
}

async function save() {
  const title = form.title.trim()
  if (!title) {
    uni.showToast({ title: '请输入旅行标题', icon: 'none' })
    return
  }
  if (form.end_date < form.start_date) {
    uni.showToast({ title: '结束日期不能早于开始日期', icon: 'none' })
    return
  }
  if (saving.value) return

  const tags = form.tagsText
    .split(/[,，、]/)
    .map((tag) => tag.trim())
    .filter(Boolean)

  saving.value = true
  try {
    const payload = {
      title,
      start_date: form.start_date,
      end_date: form.end_date,
      cover_url: form.cover_url || null,
      notes: form.notes.trim() || null,
      companions: form.companions.trim() || null,
      tags,
      places: form.places.map((place, index) => ({
        name: place.name,
        address: place.address || null,
        latitude: place.latitude,
        longitude: place.longitude,
        sort_order: index,
      })),
    }
    if (editing.value) {
      payload.version = form.version
      await updateTrip(tripId.value, payload)
    } else {
      await createTrip(payload)
    }
    uni.showToast({ title: editing.value ? '已保存' : '已创建', icon: 'success' })
    setTimeout(() => uni.navigateBack(), 400)
  } catch (error) {
    showError(error)
  } finally {
    saving.value = false
  }
}

function removeTrip() {
  uni.showModal({
    title: '删除旅行',
    content: '旅行地点和照片都会一并删除，确定继续吗？',
    success: async (res) => {
      if (!res.confirm) return
      try {
        await deleteTrip(tripId.value)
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
.cover-area {
  margin-top: 22rpx;
}

.cover {
  width: 100%;
  height: 260rpx;
  border-radius: 20rpx;
}

.cover.placeholder {
  background: #fff0f5;
  border: 2rpx dashed #ffb3c9;
  color: #d92f66;
  font-size: 26rpx;
  display: flex;
  align-items: center;
  justify-content: center;
}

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
  height: 200rpx;
  background: #fff4f8;
  border-radius: 18rpx;
  padding: 20rpx 24rpx;
  font-size: 27rpx;
  box-sizing: border-box;
}

.field-row {
  display: flex;
  gap: 18rpx;
  margin-top: 28rpx;
}

.field-half {
  flex: 1;
}

.places-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 28rpx;
}

.add-place {
  font-size: 24rpx;
  color: #d92f66;
}

.place {
  display: flex;
  align-items: center;
  gap: 16rpx;
  padding: 18rpx 0;
  border-bottom: 1rpx solid #ffe8ef;
}

.place-main {
  flex: 1;
}

.place-name {
  display: block;
  font-size: 27rpx;
  font-weight: 600;
}

.place-address {
  display: block;
  margin-top: 6rpx;
  font-size: 21rpx;
  color: #9aa0ac;
}

.remove {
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
