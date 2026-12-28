<template>
  <view class="page">
    <view class="profile">
      <image
        v-if="user && user.avatar_url"
        class="avatar-img"
        :src="user.avatar_url"
        mode="aspectFill"
      />
      <view v-else class="avatar">{{ avatarText }}</view>
      <view class="profile-info">
        <text class="profile-name">{{ loggedIn ? displayName(user) : '未登录' }}</text>
        <text class="muted">
          {{ loggedIn ? ((user && user.phone) || '已登录') : '微信登录后同步你的计划、账本和旅行' }}
        </text>
      </view>
    </view>

    <view v-if="!loggedIn" class="primary-button" @click="goLogin">微信登录</view>
    <view v-else class="logout" @click="logout">退出登录</view>

    <view class="card menu">
      <view class="menu-item" @click="goCouple">
        <text>情侣绑定</text>
        <text class="arrow">›</text>
      </view>
      <view class="menu-item" @click="goSharing">
        <text>共享设置</text>
        <text class="arrow">›</text>
      </view>
      <view class="menu-item" @click="handleMenu('关于')">
        <text>关于</text>
        <text class="arrow">›</text>
      </view>
    </view>

    <text class="version">轻记工具箱 1.0.0</text>
  </view>
</template>

<script setup>
import { computed, ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { getMe } from '../../api/auth'
import {
  clearAuth,
  displayName,
  getUser,
  isLoggedIn,
  setUser,
} from '../../utils/auth'

const loggedIn = ref(false)
const user = ref(null)

const avatarText = computed(() => {
  const name = displayName(user.value)
  return name ? name.slice(0, 1) : '轻'
})

async function refresh() {
  loggedIn.value = isLoggedIn()
  user.value = getUser()
  if (loggedIn.value && !user.value) {
    try {
      const data = await getMe()
      setUser(data)
      user.value = data
    } catch (error) {
      // 登录过期时请求层会统一跳转登录页
    }
  }
}

onShow(refresh)

function goLogin() {
  uni.navigateTo({ url: '/pages/login/index' })
}

function handleMenu(name) {
  uni.showToast({ title: `${name}功能将在后续接入`, icon: 'none' })
}

function goCouple() {
  if (!loggedIn.value) {
    goLogin()
    return
  }
  uni.navigateTo({ url: '/pages/ledger/couple' })
}

function goSharing() {
  if (!loggedIn.value) {
    goLogin()
    return
  }
  uni.navigateTo({ url: '/pages/mine/sharing' })
}

function logout() {
  uni.showModal({
    title: '退出登录',
    content: '确定退出当前账号吗？',
    success: (res) => {
      if (!res.confirm) return
      clearAuth()
      user.value = null
      loggedIn.value = false
      uni.showToast({ title: '已退出登录', icon: 'none' })
    },
  })
}
</script>

<style scoped>
.profile {
  display: flex;
  align-items: center;
  gap: 22rpx;
  padding: 28rpx 8rpx 30rpx;
}

.avatar,
.avatar-img {
  width: 108rpx;
  height: 108rpx;
  border-radius: 32rpx;
  flex-shrink: 0;
}

.avatar {
  background: linear-gradient(135deg, #f4568a 0%, #d92f66 100%);
  color: #ffffff;
  font-size: 38rpx;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
}

.profile-info {
  display: flex;
  flex-direction: column;
  gap: 8rpx;
}

.profile-name {
  font-size: 34rpx;
  font-weight: 600;
}

.logout {
  text-align: center;
  padding: 20rpx 0;
  border-radius: 999rpx;
  background: #ffffff;
  color: #d92f66;
  font-size: 27rpx;
  box-shadow: 0 8rpx 30rpx rgba(220, 63, 115, 0.08);
  margin-bottom: 24rpx;
}

.menu {
  padding: 0 28rpx;
}

.menu-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 28rpx 0;
  border-bottom: 1rpx solid #ffe8ef;
  font-size: 28rpx;
}

.menu-item:last-child {
  border-bottom: none;
}

.arrow {
  color: #c7ccd6;
  font-size: 34rpx;
}

.version {
  display: block;
  text-align: center;
  margin-top: 36rpx;
  color: #b0b6c1;
  font-size: 22rpx;
}
</style>
