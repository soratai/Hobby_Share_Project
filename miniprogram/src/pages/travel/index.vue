<template>
  <view class="page">
    <view v-if="!loggedIn" class="card">
      <text class="section-title">登录后记录旅行</text>
      <view class="empty">登录后可以在地图上记录去过的地点，保存旅行照片和未来想去的地方</view>
      <view class="primary-button" @click="goLogin">去登录</view>
    </view>

    <template v-else>
      <view class="map-card">
        <map
          class="map"
          :latitude="latitude"
          :longitude="longitude"
          :scale="scale"
          :markers="markers"
          show-location
          @markertap="onMarkerTap"
        />
        <view class="legend">
          <view class="legend-item">
            <view class="legend-dot visited" />
            <text>去过</text>
          </view>
          <view class="legend-item">
            <view class="legend-dot wish" />
            <text>想去</text>
          </view>
        </view>
      </view>

      <view class="actions">
        <view class="action-btn action-btn-primary" @click="goTripCreate">
          记录旅行
        </view>
        <view class="action-btn" @click="goWishCreate">添加愿望地点</view>
      </view>

      <view class="card">
        <view class="section-head">
          <text class="section-title">旅行记录</text>
          <text class="muted">{{ mapData.trips.length }} 段</text>
        </view>
        <view v-if="!mapData.trips.length" class="empty">还没有旅行记录</view>
        <view
          v-for="trip in mapData.trips"
          :key="trip.id"
          class="trip"
          @click="goTripDetail(trip.id)"
        >
          <image
            v-if="trip.cover_url"
            class="trip-cover"
            :src="trip.cover_url"
            mode="aspectFill"
          />
          <view v-else class="trip-cover placeholder">
            {{ trip.title.slice(0, 1) }}
          </view>
          <view class="trip-main">
            <view class="trip-title-row">
              <text class="trip-title">{{ trip.title }}</text>
              <text v-if="!trip.is_me" class="owner-tag">{{ trip.owner_name }}</text>
            </view>
            <text class="trip-meta">
              {{ formatRange(trip) }} · {{ trip.place_count }} 个地点 ·
              {{ trip.photo_count }} 张照片
            </text>
            <view v-if="trip.tags.length" class="tags">
              <text v-for="tag in trip.tags" :key="tag" class="tag">{{ tag }}</text>
            </view>
          </view>
        </view>
      </view>

      <view class="card">
        <view class="section-head">
          <text class="section-title">想去的地方</text>
          <text class="section-action" @click="goWishlist">全部</text>
        </view>
        <view v-if="!mapData.wishes.length" class="empty">还没有愿望地点</view>
        <view
          v-for="wish in mapData.wishes"
          :key="wish.id"
          class="wish"
          @click="goWishEdit(wish.id)"
        >
          <view class="wish-main">
            <text class="wish-name">{{ wish.name }}</text>
            <text class="wish-address">{{ wish.address || '未填写地址' }}</text>
            <view class="wish-meta">
              <text v-if="!wish.is_me" class="owner-tag">{{ wish.owner_name }}</text>
              <text class="priority" :class="wish.priority">
                {{ priorityLabel(wish.priority) }}
              </text>
              <text v-if="wish.planned_date" class="wish-date">
                计划 {{ wish.planned_date }}
              </text>
              <text v-if="wish.budget" class="wish-budget">
                预算 ￥{{ Number(wish.budget).toFixed(0) }}
              </text>
            </view>
          </view>
          <text class="arrow">›</text>
        </view>
      </view>
    </template>
  </view>
</template>

<script setup>
import { ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { getTravelMap } from '../../api/travel'
import { isLoggedIn } from '../../utils/auth'

const loggedIn = ref(false)
const mapData = ref({ trips: [], wishes: [] })
const latitude = ref(35.86)
const longitude = ref(104.2)
const scale = ref(4)
const markers = ref([])
const markerTargets = ref({})

function showError(error) {
  uni.showToast({
    title: (error && error.message) || '加载失败，请稍后重试',
    icon: 'none',
    duration: 2500,
  })
}

function buildMarkers(data) {
  const nextMarkers = []
  const targets = {}
  let markerId = 1

  for (const trip of data.trips) {
    for (const place of trip.places) {
      nextMarkers.push({
        id: markerId,
        latitude: place.latitude,
        longitude: place.longitude,
        iconPath: '/static/marker-visited.png',
        width: 32,
        height: 32,
        callout: {
          content: `${trip.title} · ${place.name}`,
          display: 'BYCLICK',
          padding: 6,
          borderRadius: 6,
        },
      })
      targets[markerId] = { type: 'trip', id: trip.id }
      markerId += 1
    }
  }

  for (const wish of data.wishes) {
    nextMarkers.push({
      id: markerId,
      latitude: wish.latitude,
      longitude: wish.longitude,
      iconPath: '/static/marker-wish.png',
      width: 32,
      height: 32,
      callout: {
        content: wish.name,
        display: 'BYCLICK',
        padding: 6,
        borderRadius: 6,
      },
    })
    targets[markerId] = { type: 'wish', id: wish.id }
    markerId += 1
  }

  markers.value = nextMarkers
  markerTargets.value = targets
  if (nextMarkers.length) {
    latitude.value = nextMarkers[0].latitude
    longitude.value = nextMarkers[0].longitude
    scale.value = 7
  } else {
    latitude.value = 35.86
    longitude.value = 104.2
    scale.value = 4
  }
}

async function load() {
  loggedIn.value = isLoggedIn()
  if (!loggedIn.value) {
    mapData.value = { trips: [], wishes: [] }
    markers.value = []
    return
  }
  try {
    const data = await getTravelMap()
    mapData.value = data
    buildMarkers(data)
  } catch (error) {
    showError(error)
  }
}

onShow(load)

function onMarkerTap(event) {
  const markerId = event.detail.markerId
  const target = markerTargets.value[markerId]
  if (!target) return
  if (target.type === 'trip') {
    goTripDetail(target.id)
  } else {
    goWishEdit(target.id)
  }
}

function formatRange(trip) {
  return `${trip.start_date.slice(5)} - ${trip.end_date.slice(5)}`
}

function priorityLabel(priority) {
  if (priority === 'high') return '高优先级'
  if (priority === 'low') return '低优先级'
  return '中优先级'
}

function goLogin() {
  uni.navigateTo({ url: '/pages/login/index' })
}

function goTripCreate() {
  uni.navigateTo({ url: '/pages/travel/trip-edit' })
}

function goTripDetail(id) {
  uni.navigateTo({ url: `/pages/travel/trip-detail?id=${id}` })
}

function goWishCreate() {
  uni.navigateTo({ url: '/pages/travel/wish-edit' })
}

function goWishlist() {
  uni.navigateTo({ url: '/pages/travel/wishlist' })
}

function goWishEdit(id) {
  uni.navigateTo({ url: `/pages/travel/wish-edit?id=${id}` })
}
</script>

<style scoped>
.map-card {
  position: relative;
  border-radius: 26rpx;
  overflow: hidden;
  box-shadow: 0 10rpx 30rpx rgba(220, 63, 115, 0.12);
}

.map {
  width: 100%;
  height: 420rpx;
}

.legend {
  position: absolute;
  right: 18rpx;
  bottom: 18rpx;
  display: flex;
  gap: 16rpx;
  background: rgba(255, 255, 255, 0.92);
  border-radius: 999rpx;
  padding: 8rpx 16rpx;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 6rpx;
  font-size: 20rpx;
  color: #5c6270;
}

.legend-dot {
  width: 16rpx;
  height: 16rpx;
  border-radius: 50%;
}

.legend-dot.visited {
  background: #f4568a;
}

.legend-dot.wish {
  background: #4e8cff;
}

.actions {
  display: flex;
  gap: 16rpx;
  margin: 22rpx 0;
}

.action-btn {
  flex: 1;
  text-align: center;
  padding: 20rpx 0;
  border-radius: 999rpx;
  background: #ffffff;
  color: #d92f66;
  font-size: 25rpx;
  box-shadow: 0 8rpx 24rpx rgba(220, 63, 115, 0.08);
}

.action-btn-primary {
  background: #f4568a;
  color: #ffffff;
}

.card {
  margin-top: 22rpx;
}

.section-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8rpx;
}

.section-action {
  font-size: 23rpx;
  color: #d92f66;
}

.trip {
  display: flex;
  gap: 18rpx;
  padding: 20rpx 0;
  border-bottom: 1rpx solid #ffe8ef;
}

.trip:last-of-type {
  border-bottom: none;
}

.trip-cover {
  width: 150rpx;
  height: 110rpx;
  border-radius: 18rpx;
  flex-shrink: 0;
}

.trip-cover.placeholder {
  background: linear-gradient(135deg, #f4568a 0%, #ffb3c9 100%);
  color: #ffffff;
  font-size: 44rpx;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
}

.trip-main {
  flex: 1;
  min-width: 0;
}

.trip-title-row {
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

.trip-title {
  display: block;
  font-size: 29rpx;
  font-weight: 600;
}

.trip-meta {
  display: block;
  margin-top: 8rpx;
  font-size: 21rpx;
  color: #9aa0ac;
}

.tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8rpx;
  margin-top: 10rpx;
}

.tag {
  font-size: 19rpx;
  color: #d92f66;
  background: #fff0f5;
  border-radius: 999rpx;
  padding: 2rpx 10rpx;
}

.wish {
  display: flex;
  align-items: center;
  gap: 16rpx;
  padding: 20rpx 0;
  border-bottom: 1rpx solid #ffe8ef;
}

.wish:last-of-type {
  border-bottom: none;
}

.wish-main {
  flex: 1;
}

.wish-name {
  display: block;
  font-size: 28rpx;
  font-weight: 600;
}

.wish-address {
  display: block;
  margin-top: 6rpx;
  font-size: 21rpx;
  color: #9aa0ac;
}

.wish-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 10rpx;
  margin-top: 8rpx;
  align-items: center;
}

.priority {
  font-size: 19rpx;
  color: #8c8c8c;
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

.wish-date,
.wish-budget {
  font-size: 20rpx;
  color: #9aa0ac;
}

.arrow {
  color: #c7ccd6;
  font-size: 34rpx;
}
</style>
