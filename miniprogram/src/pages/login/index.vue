<template>
  <view class="login-page">
    <view class="hero">
      <view class="brand">轻</view>
      <text class="title">轻记工具箱</text>
      <text class="subtitle">计划、记账、旅行，一处搞定</text>
    </view>

    <view class="login-card">
      <template v-if="stage === 'wechat'">
        <text class="card-title">微信登录</text>
        <text class="card-desc">
          使用微信身份登录；首次登录需要绑定手机号，用于同步你已有的账本数据。
        </text>
        <button
          class="primary-btn"
          :loading="loading"
          :disabled="loading"
          @click="handleWechatLogin"
        >
          微信一键登录
        </button>
        <text class="tip">
          个人主体小程序使用短信验证码绑定手机号，不会获取你的微信手机号。
        </text>
      </template>

      <template v-else>
        <text class="card-title">绑定手机号</text>
        <text class="card-desc">
          绑定后会把微信身份与你已有的手机号账号合并，原有账本数据会保留。
        </text>

        <view class="field">
          <text class="field-label">手机号</text>
          <input
            v-model="phone"
            class="field-input"
            type="number"
            maxlength="11"
            placeholder="请输入 11 位手机号"
          />
        </view>

        <view class="field">
          <text class="field-label">短信验证码</text>
          <view class="code-row">
            <input
              v-model="smsCode"
              class="field-input code-input"
              type="number"
              maxlength="6"
              placeholder="6 位验证码"
            />
            <button
              class="code-btn"
              size="mini"
              :disabled="countdown > 0 || sending"
              @click="sendBindCode"
            >
              {{ countdown > 0 ? `${countdown}s` : '获取验证码' }}
            </button>
          </view>
        </view>

        <button
          class="primary-btn"
          :loading="binding"
          :disabled="binding"
          @click="bindAndLogin"
        >
          绑定并登录
        </button>
        <text class="link" @click="backToWechat">重新微信登录</text>
      </template>
    </view>
  </view>
</template>

<script setup>
import { onUnmounted, ref } from 'vue'
import { bindPhone, getMe, sendSmsCode, wechatLogin } from '../../api/auth'
import { setAuth, setUser } from '../../utils/auth'

const stage = ref('wechat')
const loading = ref(false)
const binding = ref(false)
const sending = ref(false)
const phone = ref('')
const smsCode = ref('')
const bindTicket = ref('')
const countdown = ref(0)
let timer = null

const phonePattern = /^1[3-9]\d{9}$/

function showError(error) {
  uni.showToast({
    title: (error && error.message) || '操作失败，请稍后重试',
    icon: 'none',
    duration: 2500,
  })
}

function wechatLoginByUni() {
  return new Promise((resolve, reject) => {
    // #ifdef MP-WEIXIN
    uni.login({
      provider: 'weixin',
      success: (res) => {
        if (res.code) resolve(res)
        else reject(new Error('未获取到微信登录凭证'))
      },
      fail: () => reject(new Error('微信登录已取消')),
    })
    // #endif
    // #ifndef MP-WEIXIN
    reject(new Error('请在微信小程序中登录'))
    // #endif
  })
}

async function finishLogin(data) {
  setAuth(data)
  try {
    const user = await getMe()
    setUser(user)
  } catch (error) {
    // 用户信息拉取失败不阻断登录，页面会稍后重试
  }
  uni.reLaunch({ url: '/pages/index/index' })
}

async function handleWechatLogin() {
  if (loading.value) return
  loading.value = true
  try {
    const loginResult = await wechatLoginByUni()
    const data = await wechatLogin(loginResult.code)
    if (data.need_bind_phone) {
      bindTicket.value = data.bind_ticket
      stage.value = 'bind'
      uni.showToast({ title: '请先绑定手机号', icon: 'none' })
      return
    }
    await finishLogin(data)
  } catch (error) {
    showError(error)
  } finally {
    loading.value = false
  }
}

function startCountdown() {
  countdown.value = 60
  timer = setInterval(() => {
    countdown.value -= 1
    if (countdown.value <= 0) {
      clearInterval(timer)
      timer = null
    }
  }, 1000)
}

async function sendBindCode() {
  if (!phonePattern.test(phone.value)) {
    uni.showToast({ title: '请输入正确的手机号', icon: 'none' })
    return
  }
  if (!bindTicket.value) {
    uni.showToast({ title: '绑定已过期，请重新微信登录', icon: 'none' })
    stage.value = 'wechat'
    return
  }
  if (countdown.value > 0 || sending.value) return

  sending.value = true
  try {
    await sendSmsCode({
      phone: phone.value,
      scene: 'bind',
      bind_ticket: bindTicket.value,
    })
    startCountdown()
    uni.showToast({ title: '验证码已发送', icon: 'none' })
  } catch (error) {
    showError(error)
  } finally {
    sending.value = false
  }
}

async function bindAndLogin() {
  if (!phonePattern.test(phone.value)) {
    uni.showToast({ title: '请输入正确的手机号', icon: 'none' })
    return
  }
  if (!/^\d{6}$/.test(smsCode.value)) {
    uni.showToast({ title: '请输入 6 位短信验证码', icon: 'none' })
    return
  }
  if (!bindTicket.value) {
    uni.showToast({ title: '绑定已过期，请重新微信登录', icon: 'none' })
    stage.value = 'wechat'
    return
  }
  if (binding.value) return

  binding.value = true
  try {
    const data = await bindPhone({
      bind_ticket: bindTicket.value,
      phone: phone.value,
      sms_code: smsCode.value,
    })
    await finishLogin(data)
  } catch (error) {
    showError(error)
  } finally {
    binding.value = false
  }
}

function backToWechat() {
  stage.value = 'wechat'
  smsCode.value = ''
  bindTicket.value = ''
}

onUnmounted(() => {
  if (timer) {
    clearInterval(timer)
    timer = null
  }
})
</script>

<style scoped>
.login-page {
  min-height: 100vh;
  background: linear-gradient(160deg, #f4568a 0%, #d92f66 42%, #fff6f9 42%);
  padding: calc(56rpx + env(safe-area-inset-top)) 32rpx
    calc(40rpx + env(safe-area-inset-bottom));
  box-sizing: border-box;
}

.hero {
  padding: 24rpx 8rpx 48rpx;
  color: #ffffff;
}

.brand {
  width: 96rpx;
  height: 96rpx;
  border-radius: 28rpx;
  background: rgba(255, 255, 255, 0.22);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 42rpx;
  font-weight: 700;
  margin-bottom: 26rpx;
}

.title {
  display: block;
  font-size: 46rpx;
  font-weight: 700;
  letter-spacing: 2rpx;
}

.subtitle {
  display: block;
  margin-top: 12rpx;
  font-size: 25rpx;
  color: rgba(255, 255, 255, 0.82);
}

.login-card {
  background: #ffffff;
  border-radius: 28rpx;
  padding: 36rpx 30rpx;
  box-shadow: 0 16rpx 40rpx rgba(160, 43, 82, 0.16);
}

.card-title {
  display: block;
  font-size: 34rpx;
  font-weight: 600;
}

.card-desc {
  display: block;
  margin-top: 14rpx;
  font-size: 25rpx;
  line-height: 1.7;
  color: #8b909c;
}

.primary-btn {
  margin-top: 36rpx;
  background: #f4568a;
  color: #ffffff;
  border-radius: 999rpx;
  font-size: 29rpx;
  line-height: 2.9;
}

.primary-btn[disabled] {
  background: #ffb3c9;
  color: #ffffff;
}

.tip {
  display: block;
  margin-top: 22rpx;
  font-size: 22rpx;
  line-height: 1.6;
  color: #b0b6c1;
  text-align: center;
}

.field {
  margin-top: 26rpx;
}

.field-label {
  display: block;
  font-size: 25rpx;
  color: #5c6270;
  margin-bottom: 12rpx;
}

.field-input {
  height: 88rpx;
  background: #fff4f8;
  border-radius: 18rpx;
  padding: 0 24rpx;
  font-size: 28rpx;
  box-sizing: border-box;
}

.code-row {
  display: flex;
  align-items: center;
  gap: 16rpx;
}

.code-input {
  flex: 1;
}

.code-btn {
  margin: 0;
  background: #ffe3ec;
  color: #d92f66;
  border-radius: 18rpx;
  font-size: 24rpx;
  padding: 0 22rpx;
  line-height: 88rpx;
}

.code-btn[disabled] {
  color: #c7ccd6;
  background: #f5f6fa;
}

.link {
  display: block;
  margin-top: 26rpx;
  text-align: center;
  font-size: 24rpx;
  color: #d92f66;
}
</style>
