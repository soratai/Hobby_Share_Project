<template>
  <view class="page">
    <view v-if="!trip" class="card">
      <view class="empty">旅行记录加载中...</view>
    </view>

    <template v-else>
      <image
        v-if="trip.cover_url"
        class="cover"
        :src="trip.cover_url"
        mode="aspectFill"
      />
      <view v-else class="cover placeholder">{{ trip.title.slice(0, 1) }}</view>

      <view class="card head-card">
        <view class="title-row">
          <text class="title">{{ trip.title }}</text>
          <text v-if="!trip.is_me" class="owner-tag">{{ trip.owner_name }}</text>
        </view>
        <text class="meta">
          {{ trip.start_date }} - {{ trip.end_date }}
          <text v-if="trip.companions"> · {{ trip.companions }}</text>
        </text>
        <view v-if="trip.tags.length" class="tags">
          <text v-for="tag in trip.tags" :key="tag" class="tag">{{ tag }}</text>
        </view>
        <text v-if="trip.notes" class="notes">{{ trip.notes }}</text>
        <view class="primary-button" @click="goEdit">编辑旅行</view>
      </view>

      <view v-if="trip.places.length" class="card">
        <text class="section-title">旅行地点</text>
        <map
          class="map"
          :latitude="mapCenter.latitude"
          :longitude="mapCenter.longitude"
          :scale="8"
          :markers="markers"
        />
        <view class="place-list">
          <view v-for="place in trip.places" :key="place.id" class="place">
            <text class="place-name">{{ place.name }}</text>
            <text class="place-address">{{ place.address || '未填写地址' }}</text>
          </view>
        </view>
      </view>

      <view class="card">
        <view class="section-head">
          <text class="section-title">旅行相册</text>
          <text class="muted">{{ trip.photos.length }} 张</text>
        </view>
        <view class="photo-grid">
          <image
            v-for="(photo, index) in trip.photos"
            :key="photo.id"
            class="photo"
            :src="photo.url"
            mode="aspectFill"
            @click="previewPhoto(index)"
            @longpress="photoMenu(photo)"
          />
          <view class="photo add" @click="uploadPhotos">
            {{ uploading ? '上传中' : '+ 添加' }}
          </view>
        </view>
        <text class="hint">长按图片可设为封面或删除</text>
      </view>
    </template>
  </view>
</template>

<script setup>
import { computed, ref } from 'vue'
import { onLoad, onShow } from '@dcloudio/uni-app'
import {
  addTripPhoto,
  deleteTripPhoto,
  getTrip,
  updateTrip,
} from '../../api/travel'
import { chooseAndUploadImages } from '../../utils/upload'

const tripId = ref('')
const trip = ref(null)
const uploading = ref(false)

const markers = computed(() => {
  if (!trip.value) return []
  return trip.value.places.map((place, index) => ({
    id: index + 1,
    latitude: place.latitude,
    longitude: place.longitude,
    iconPath: '/static/marker-visited.png',
    width: 32,
    height: 32,
    callout: {
      content: place.name,
      display: 'BYCLICK',
      padding: 6,
      borderRadius: 6,
    },
  }))
})

const mapCenter = computed(() => {
  const place = trip.value && trip.value.places[0]
  return {
    latitude: place ? place.latitude : 35.86,
    longitude: place ? place.longitude : 104.2,
  }
})

function showError(error) {
  uni.showToast({
    title: (error && error.message) || '操作失败，请稍后重试',
    icon: 'none',
    duration: 2500,
  })
}

async function load() {
  if (!tripId.value) return
  try {
    trip.value = await getTrip(tripId.value)
  } catch (error) {
    showError(error)
  }
}

onLoad((options) => {
  tripId.value = options.id || ''
})

onShow(load)

function goEdit() {
  uni.navigateTo({ url: `/pages/travel/trip-edit?id=${tripId.value}` })
}

async function uploadPhotos() {
  if (uploading.value) return
  uploading.value = true
  try {
    const urls = await chooseAndUploadImages({ count: 9 })
    for (const url of urls) {
      await addTripPhoto(tripId.value, { url })
    }
    uni.showToast({ title: `已添加 ${urls.length} 张`, icon: 'none' })
    await load()
  } catch (error) {
    showError(error)
  } finally {
    uploading.value = false
  }
}

function previewPhoto(index) {
  const urls = trip.value.photos.map((photo) => photo.url)
  uni.previewImage({ urls, current: urls[index] })
}

function photoMenu(photo) {
  uni.showActionSheet({
    itemList: ['设为封面', '删除图片'],
    success: async (res) => {
      try {
        if (res.tapIndex === 0) {
          trip.value = await updateTrip(tripId.value, {
            cover_url: photo.url,
            version: trip.value.version,
          })
          uni.showToast({ title: '已设为封面', icon: 'none' })
          return
        }
        const confirmed = await new Promise((resolve) => {
          uni.showModal({
            title: '删除图片',
            content: '确定删除这张图片吗？',
            success: (modal) => resolve(modal.confirm),
          })
        })
        if (!confirmed) return
        await deleteTripPhoto(photo.id)
        uni.showToast({ title: '已删除', icon: 'success' })
        await load()
      } catch (error) {
        showError(error)
      }
    },
  })
}
</script>

<style scoped>
.cover {
  width: 100%;
  height: 360rpx;
  border-radius: 26rpx;
}

.cover.placeholder {
  background: linear-gradient(135deg, #f4568a 0%, #ffb3c9 100%);
  color: #ffffff;
  font-size: 80rpx;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
}

.head-card {
  margin-top: 22rpx;
}

.title {
  display: block;
  font-size: 38rpx;
  font-weight: 700;
}

.title-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 12rpx;
}

.owner-tag {
  font-size: 20rpx;
  color: #4e8cff;
  background: #eef4ff;
  border-radius: 999rpx;
  padding: 3rpx 12rpx;
}

.meta {
  display: block;
  margin-top: 10rpx;
  font-size: 23rpx;
  color: #9aa0ac;
}

.tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8rpx;
  margin-top: 14rpx;
}

.tag {
  font-size: 20rpx;
  color: #d92f66;
  background: #fff0f5;
  border-radius: 999rpx;
  padding: 3rpx 12rpx;
}

.notes {
  display: block;
  margin-top: 18rpx;
  font-size: 26rpx;
  line-height: 1.7;
  color: #5c6270;
  white-space: pre-wrap;
}

.card {
  margin-top: 22rpx;
}

.map {
  width: 100%;
  height: 360rpx;
  border-radius: 18rpx;
  margin-top: 12rpx;
}

.place-list {
  margin-top: 8rpx;
}

.place {
  padding: 16rpx 0;
  border-bottom: 1rpx solid #ffe8ef;
}

.place:last-child {
  border-bottom: none;
}

.place-name {
  display: block;
  font-size: 26rpx;
  font-weight: 600;
}

.place-address {
  display: block;
  margin-top: 4rpx;
  font-size: 21rpx;
  color: #9aa0ac;
}

.section-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8rpx;
}

.photo-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 12rpx;
  margin-top: 12rpx;
}

.photo {
  width: calc((100% - 24rpx) / 3);
  height: 200rpx;
  border-radius: 14rpx;
  background: #fff4f8;
}

.photo.add {
  display: flex;
  align-items: center;
  justify-content: center;
  color: #d92f66;
  font-size: 24rpx;
  border: 2rpx dashed #ffb3c9;
  box-sizing: border-box;
}

.hint {
  display: block;
  margin-top: 14rpx;
  text-align: center;
  font-size: 20rpx;
  color: #b0b6c1;
}
</style>
