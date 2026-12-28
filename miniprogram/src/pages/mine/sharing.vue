<template>
  <view class="page">
    <view v-if="!loggedIn" class="card">
      <text class="section-title">登录后设置共享</text>
      <view class="empty">共享设置只对已绑定的情侣生效</view>
      <view class="primary-button" @click="goLogin">去登录</view>
    </view>

    <template v-else>
      <view v-if="!status.linked" class="card">
        <text class="section-title">还没有绑定情侣</text>
        <view class="empty">先完成情侣绑定，才能开启账本、计划和旅行的共享</view>
        <view class="primary-button" @click="goBind">去绑定</view>
      </view>

      <template v-else>
        <view class="card partner-card">
          <text class="partner-label">已绑定</text>
          <text class="partner-name">{{ status.partner.username }}</text>
          <text class="partner-desc">以下开关对双方同时生效</text>
        </view>

        <view class="card">
          <view class="switch-row">
            <view class="switch-text">
              <text class="switch-title">账本共享</text>
              <text class="switch-desc">互相查看账单并合计月度收支</text>
            </view>
            <switch
              :checked="status.share_ledger"
              :disabled="Boolean(updating)"
              color="#f4568a"
              @change="toggle('share_ledger', $event)"
            />
          </view>

          <view class="switch-row">
            <view class="switch-text">
              <text class="switch-title">计划共享</text>
              <text class="switch-desc">共同查看、编辑目标和每日计划</text>
            </view>
            <switch
              :checked="status.share_plans"
              :disabled="Boolean(updating)"
              color="#f4568a"
              @change="toggle('share_plans', $event)"
            />
          </view>

          <view class="switch-row">
            <view class="switch-text">
              <text class="switch-title">旅行共享</text>
              <text class="switch-desc">共同查看、编辑旅行和愿望地点</text>
            </view>
            <switch
              :checked="status.share_trips"
              :disabled="Boolean(updating)"
              color="#f4568a"
              @change="toggle('share_trips', $event)"
            />
          </view>
        </view>

        <text class="hint">
          关闭后双方立即只能看到自己的数据，重新开启即可恢复共享。
        </text>
      </template>
    </template>
  </view>
</template>

<script setup>
import { ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { getCoupleStatus, updateCoupleSettings } from '../../api/ledger'
import { isLoggedIn } from '../../utils/auth'

const loggedIn = ref(false)
const updating = ref('')
const status = ref({
  linked: false,
  partner: null,
  share_ledger: true,
  share_plans: true,
  share_trips: true,
})

function showError(error) {
  uni.showToast({
    title: (error && error.message) || '操作失败，请稍后重试',
    icon: 'none',
    duration: 2500,
  })
}

async function load() {
  loggedIn.value = isLoggedIn()
  if (!loggedIn.value) return
  try {
    status.value = await getCoupleStatus()
  } catch (error) {
    showError(error)
  }
}

onShow(load)

async function toggle(field, event) {
  if (updating.value) return
  updating.value = field
  try {
    status.value = await updateCoupleSettings({
      [field]: event.detail.value,
    })
    uni.showToast({ title: '已更新共享设置', icon: 'none' })
  } catch (error) {
    showError(error)
    await load()
  } finally {
    updating.value = ''
  }
}

function goLogin() {
  uni.navigateTo({ url: '/pages/login/index' })
}

function goBind() {
  uni.navigateTo({ url: '/pages/ledger/couple' })
}
</script>

<style scoped>
.partner-card {
  margin-bottom: 22rpx;
}

.partner-label {
  font-size: 21rpx;
  color: #d92f66;
  background: #fff0f5;
  border-radius: 999rpx;
  padding: 3rpx 12rpx;
}

.partner-name {
  display: block;
  margin-top: 12rpx;
  font-size: 34rpx;
  font-weight: 700;
}

.partner-desc {
  display: block;
  margin-top: 8rpx;
  font-size: 22rpx;
  color: #9aa0ac;
}

.switch-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20rpx;
  padding: 24rpx 0;
  border-bottom: 1rpx solid #ffe8ef;
}

.switch-row:last-child {
  border-bottom: none;
}

.switch-text {
  flex: 1;
}

.switch-title {
  display: block;
  font-size: 28rpx;
  font-weight: 600;
}

.switch-desc {
  display: block;
  margin-top: 6rpx;
  font-size: 21rpx;
  color: #9aa0ac;
}

.hint {
  display: block;
  margin: 24rpx 8rpx;
  font-size: 21rpx;
  line-height: 1.7;
  color: #b0b6c1;
}
</style>
