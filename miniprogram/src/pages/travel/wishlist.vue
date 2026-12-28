<template>
  <view class="page">
    <view v-if="!loggedIn" class="card">
      <text class="section-title">登录后添加愿望地点</text>
      <view class="empty">登录后可以记录未来想去的地方，并在地图上标记</view>
      <view class="primary-button" @click="goLogin">去登录</view>
    </view>

    <template v-else>
      <view class="primary-button top-button" @click="goCreate">+ 添加愿望地点</view>

      <view v-if="!wishes.length" class="card">
        <view class="empty">还没有愿望地点，先添加一个吧</view>
      </view>

      <view
        v-for="wish in wishes"
        :key="wish.id"
        class="card wish-card"
        @click="goEdit(wish.id)"
        @longpress="removeWish(wish)"
      >
        <view class="wish-head">
          <text class="wish-name">{{ wish.name }}</text>
          <text class="status" :class="wish.status">{{ statusLabel(wish.status) }}</text>
        </view>
        <text class="wish-address">{{ wish.address || '未填写地址' }}</text>
        <view class="wish-meta">
          <text v-if="!wish.is_me" class="owner-tag">{{ wish.owner_name }}</text>
          <text class="priority" :class="wish.priority">
            {{ priorityLabel(wish.priority) }}
          </text>
          <text v-if="wish.planned_date" class="meta">
            计划 {{ wish.planned_date }}
          </text>
          <text v-if="wish.budget" class="meta">
            预算 ￥{{ Number(wish.budget).toFixed(0) }}
          </text>
        </view>
        <text v-if="wish.notes" class="notes">{{ wish.notes }}</text>
      </view>
    </template>
  </view>
</template>

<script setup>
import { ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { deleteWish, listWishlist } from '../../api/travel'
import { isLoggedIn } from '../../utils/auth'

const loggedIn = ref(false)
const wishes = ref([])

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
    wishes.value = []
    return
  }
  try {
    wishes.value = await listWishlist()
  } catch (error) {
    showError(error)
  }
}

onShow(load)

function priorityLabel(priority) {
  if (priority === 'high') return '高优先级'
  if (priority === 'low') return '低优先级'
  return '中优先级'
}

function statusLabel(status) {
  if (status === 'planned') return '已计划'
  if (status === 'visited') return '已去过'
  return '想去'
}

function goLogin() {
  uni.navigateTo({ url: '/pages/login/index' })
}

function goCreate() {
  uni.navigateTo({ url: '/pages/travel/wish-edit' })
}

function goEdit(id) {
  uni.navigateTo({ url: `/pages/travel/wish-edit?id=${id}` })
}

function removeWish(wish) {
  uni.showModal({
    title: '删除愿望地点',
    content: `确定删除「${wish.name}」吗？`,
    success: async (res) => {
      if (!res.confirm) return
      try {
        await deleteWish(wish.id)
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
.top-button {
  margin-top: 0;
  margin-bottom: 22rpx;
}

.wish-card {
  margin-top: 18rpx;
}

.wish-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16rpx;
}

.wish-name {
  font-size: 30rpx;
  font-weight: 600;
}

.status {
  font-size: 20rpx;
  color: #8c8c8c;
  background: #f5f6fa;
  border-radius: 999rpx;
  padding: 3rpx 12rpx;
}

.status.planned {
  color: #d48806;
  background: #fffbe6;
}

.status.visited {
  color: #52c41a;
  background: #f6ffed;
}

.wish-address {
  display: block;
  margin-top: 8rpx;
  font-size: 22rpx;
  color: #9aa0ac;
}

.wish-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 12rpx;
  margin-top: 12rpx;
  align-items: center;
}

.priority {
  font-size: 20rpx;
  color: #8c8c8c;
}

.owner-tag {
  font-size: 19rpx;
  color: #4e8cff;
  background: #eef4ff;
  border-radius: 999rpx;
  padding: 2rpx 10rpx;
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

.meta {
  font-size: 21rpx;
  color: #9aa0ac;
}

.notes {
  display: block;
  margin-top: 12rpx;
  font-size: 23rpx;
  line-height: 1.6;
  color: #5c6270;
}
</style>
