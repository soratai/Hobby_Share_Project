<template>
  <view class="page">
    <view class="hero">
      <text class="hero-title">轻记工具箱</text>
      <text class="hero-sub">计划、记账、旅行，一处搞定</text>
    </view>

    <view v-if="!loggedIn" class="login-tip" @click="goLogin">
      <view class="login-tip-text">
        <text class="login-tip-title">登录后同步数据</text>
        <text class="login-tip-desc">计划、账本和旅行都会跟着你</text>
      </view>
      <text class="login-tip-action">去登录</text>
    </view>
    <view v-else class="welcome">
      <text>你好，{{ userName }}</text>
    </view>

    <view class="entry-grid">
      <view class="entry-card" @click="go('/pages/plan/index')">
        <view class="entry-icon icon-plan">计</view>
        <text class="entry-title">每日计划</text>
        <text class="entry-desc">月计划与目标拆解</text>
      </view>
      <view class="entry-card" @click="go('/pages/ledger/index')">
        <view class="entry-icon icon-ledger">账</view>
        <text class="entry-title">记账本</text>
        <text class="entry-desc">收支流水与统计</text>
      </view>
      <view class="entry-card" @click="go('/pages/travel/index')">
        <view class="entry-icon icon-travel">游</view>
        <text class="entry-title">旅行</text>
        <text class="entry-desc">足迹地图与愿望清单</text>
      </view>
    </view>

    <view class="card overview">
      <text class="section-title">今日概览</text>
      <view class="empty">登录后在这里展示今日计划、本月收支和旅行足迹</view>
    </view>
  </view>
</template>

<script setup>
import { ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { displayName, getUser, isLoggedIn } from '../../utils/auth'

const loggedIn = ref(false)
const userName = ref('')

function refreshAuth() {
  loggedIn.value = isLoggedIn()
  userName.value = displayName(getUser())
}

onShow(refreshAuth)

function go(url) {
  uni.switchTab({ url })
}

function goLogin() {
  uni.navigateTo({ url: '/pages/login/index' })
}
</script>

<style scoped>
.hero {
  padding: 36rpx 8rpx 28rpx;
}

.hero-title {
  display: block;
  font-size: 48rpx;
  font-weight: 700;
  color: #d92f66;
}

.hero-sub {
  display: block;
  margin-top: 12rpx;
  font-size: 26rpx;
  color: #9a5a70;
}

.login-tip {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #ffffff;
  border-radius: 22rpx;
  padding: 24rpx 26rpx;
  margin-bottom: 20rpx;
  box-shadow: 0 8rpx 30rpx rgba(220, 63, 115, 0.08);
}

.login-tip-text {
  display: flex;
  flex-direction: column;
  gap: 6rpx;
}

.login-tip-title {
  font-size: 27rpx;
  font-weight: 600;
}

.login-tip-desc {
  font-size: 22rpx;
  color: #9aa0ac;
}

.login-tip-action {
  font-size: 25rpx;
  color: #f4568a;
  font-weight: 600;
}

.welcome {
  padding: 4rpx 8rpx 22rpx;
  font-size: 26rpx;
  color: #8b5a6c;
}

.entry-grid {
  display: flex;
  gap: 18rpx;
}

.entry-card {
  flex: 1;
  background: #ffffff;
  border-radius: 24rpx;
  padding: 24rpx 18rpx;
  box-shadow: 0 8rpx 30rpx rgba(220, 63, 115, 0.08);
}

.entry-icon {
  width: 64rpx;
  height: 64rpx;
  border-radius: 20rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #ffffff;
  font-size: 30rpx;
  font-weight: 700;
  margin-bottom: 16rpx;
}

.icon-plan {
  background: #f4568a;
}

.icon-ledger {
  background: #ff8fb1;
}

.icon-travel {
  background: #ffb3c9;
}

.entry-title {
  display: block;
  font-size: 28rpx;
  font-weight: 600;
}

.entry-desc {
  display: block;
  margin-top: 8rpx;
  font-size: 22rpx;
  color: #9aa0ac;
}

.overview {
  margin-top: 28rpx;
}
</style>
