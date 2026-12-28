<template>
  <div class="login-page">
    <div class="login-hero">
      <div class="brand-mark">
        <van-icon name="balance-list-o" size="30" />
      </div>
      <h1>轻记账</h1>
      <p>手机号登录，账单随时掌握</p>
    </div>

    <div class="login-card">
      <div class="mode-switch">
        <button
          v-for="item in modeOptions"
          :key="item.value"
          type="button"
          class="mode-item"
          :class="{ active: mode === item.value }"
          @click="switchMode(item.value)"
        >
          {{ item.label }}
        </button>
      </div>

      <van-form @submit="onSubmit">
        <van-cell-group inset>
          <van-field
            v-model="form.phone"
            name="phone"
            type="tel"
            maxlength="11"
            placeholder="请输入手机号"
            left-icon="phone-o"
            clearable
            :rules="[{ required: true, message: '请输入手机号' }]"
          />
          <van-field
            v-if="mode === 'password'"
            v-model="form.password"
            type="password"
            name="password"
            placeholder="请输入密码（至少 6 位）"
            left-icon="lock"
            :rules="[{ required: true, message: '请输入密码' }]"
          />
          <van-field
            v-else
            v-model="form.smsCode"
            name="smsCode"
            type="digit"
            maxlength="6"
            placeholder="请输入短信验证码"
            left-icon="shield-o"
            :rules="[{ required: true, message: '请输入短信验证码' }]"
          >
            <template #button>
              <button
                type="button"
                class="sms-button"
                :disabled="countdown > 0 || smsSending"
                @click="sendSms"
              >
                {{ smsButtonText }}
              </button>
            </template>
          </van-field>
          <van-field
            v-if="mode === 'password' && needCaptcha"
            v-model="form.captchaCode"
            name="captchaCode"
            maxlength="4"
            placeholder="请输入图形验证码"
            left-icon="shield-o"
            clearable
            :rules="[{ required: true, message: '请输入图形验证码' }]"
          >
            <template #button>
              <button
                type="button"
                class="captcha-refresh"
                :disabled="captchaLoading"
                aria-label="刷新图形验证码"
                @click="refreshCaptcha"
              >
                <van-loading v-if="captchaLoading" size="22" />
                <img
                  v-else-if="captcha.image"
                  class="captcha-image"
                  :src="captcha.image"
                  alt="图形验证码，点击刷新"
                />
                <span v-else>获取验证码</span>
              </button>
            </template>
          </van-field>
        </van-cell-group>

        <div v-if="mode === 'password'" class="forgot-row">
          <button type="button" class="forgot-link" @click="goResetPassword">
            忘记密码？
          </button>
        </div>

        <div class="login-action">
          <van-button
            block
            round
            type="primary"
            native-type="submit"
            :loading="loading"
            loading-text="请稍候..."
          >
            {{ actionText }}
          </van-button>
        </div>
      </van-form>

      <p class="login-tip">{{ tipText }}</p>

      <button type="button" class="register-link" @click="goRegister">
        还没有账号？立即注册
      </button>
    </div>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { showToast } from 'vant'

import { getCaptcha, login, sendLoginSms, smsLogin } from '../api/auth'

const router = useRouter()
const PHONE_RE = /^1[3-9]\d{9}$/
const modeOptions = [
  { label: '短信登录', value: 'sms' },
  { label: '密码登录', value: 'password' },
]

const mode = ref('sms')
const loading = ref(false)
const needCaptcha = ref(false)
const captchaLoading = ref(false)
const smsSending = ref(false)
const countdown = ref(0)
const form = reactive({ phone: '', password: '', smsCode: '', captchaCode: '' })
const captcha = reactive({ id: '', image: '' })
let timer = null

const actionText = computed(
  () => ({ password: '登录', sms: '登录' })[mode.value],
)

const smsButtonText = computed(() => {
  if (countdown.value > 0) return `${countdown.value}s 后重发`
  return smsSending.value ? '发送中...' : '获取验证码'
})

const tipText = computed(() => {
  if (mode.value === 'password') {
    return '首次登录无需验证码，密码错误后才需要输入图形验证码'
  }
  return '验证码 5 分钟内有效，未注册手机号请先注册'
})

function switchMode(value) {
  mode.value = value
  form.smsCode = ''
  form.captchaCode = ''
}

function goRegister() {
  router.push('/register')
}

function goResetPassword() {
  router.push('/reset-password')
}

async function refreshCaptcha() {
  if (captchaLoading.value) return
  captchaLoading.value = true
  captcha.id = ''
  captcha.image = ''
  form.captchaCode = ''
  try {
    const data = await getCaptcha()
    captcha.id = data.captcha_id
    captcha.image = data.image
  } catch (error) {
    // 错误提示由请求拦截器统一处理
  } finally {
    captchaLoading.value = false
  }
}

function finishLogin(data) {
  localStorage.setItem('ledger_token', data.access_token)
  localStorage.setItem('ledger_username', form.phone)
  showToast('欢迎回来')
  router.replace('/')
}

function onSubmit() {
  if (!PHONE_RE.test(form.phone)) {
    showToast('请输入正确的手机号')
    return
  }
  if (mode.value === 'sms') {
    return submitSms()
  }
  return submitPassword()
}

async function submitPassword() {
  if (form.password.length < 6) {
    showToast('密码至少 6 位')
    return
  }
  if (needCaptcha.value && !form.captchaCode.trim()) {
    showToast('请输入图形验证码')
    return
  }

  loading.value = true
  try {
    const payload = { phone: form.phone, password: form.password }
    if (needCaptcha.value) {
      if (!captcha.id) {
        showToast('图形验证码已失效，请刷新')
        await refreshCaptcha()
        return
      }
      payload.captcha_id = captcha.id
      payload.captcha_code = form.captchaCode.trim()
    }
    const data = await login(payload)
    finishLogin(data)
  } catch (error) {
    const status = error.response?.status
    if (status === 400 || status === 401) {
      // 密码失败后本次登录开始强制图形验证码
      needCaptcha.value = true
      await refreshCaptcha()
    }
  } finally {
    loading.value = false
  }
}

async function submitSms() {
  const code = form.smsCode.trim()
  if (!code) {
    showToast('请输入短信验证码')
    return
  }
  loading.value = true
  try {
    const data = await smsLogin({ phone: form.phone, code })
    finishLogin(data)
  } catch (error) {
    // 错误提示由请求拦截器统一处理
  } finally {
    loading.value = false
  }
}

async function sendSms() {
  if (countdown.value > 0 || smsSending.value) return
  if (!PHONE_RE.test(form.phone)) {
    showToast('请输入正确的手机号')
    return
  }
  smsSending.value = true
  try {
    await sendLoginSms({ phone: form.phone })
    showToast('验证码已发送')
    startCountdown(60)
  } catch (error) {
    // 错误提示由请求拦截器统一处理
  } finally {
    smsSending.value = false
  }
}

function startCountdown(seconds) {
  countdown.value = seconds
  clearInterval(timer)
  timer = setInterval(() => {
    countdown.value -= 1
    if (countdown.value <= 0) {
      clearInterval(timer)
      timer = null
    }
  }, 1000)
}

onBeforeUnmount(() => {
  if (timer) clearInterval(timer)
})
</script>

<style scoped>
.login-page {
  min-height: 100vh;
  background: var(--ledger-gradient);
  padding: 0 20px calc(24px + env(safe-area-inset-bottom));
  display: flex;
  flex-direction: column;
}

.login-hero {
  padding: calc(64px + env(safe-area-inset-top)) 8px 40px;
  color: #fff;
}

.brand-mark {
  width: 58px;
  height: 58px;
  border-radius: 18px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(255, 255, 255, 0.2);
  backdrop-filter: blur(6px);
  margin-bottom: 22px;
}

.login-hero h1 {
  margin: 0;
  font-size: 30px;
  letter-spacing: 2px;
}

.login-hero p {
  margin: 10px 0 0;
  font-size: 14px;
  color: rgba(255, 255, 255, 0.82);
}

.login-card {
  background: #fff;
  border-radius: 22px;
  padding: 22px 16px 20px;
  box-shadow: 0 18px 40px rgba(220, 63, 115, 0.16);
}

.mode-switch {
  display: flex;
  gap: 6px;
  padding: 4px;
  margin: 0 4px 18px;
  background: #fdf2f7;
  border-radius: 12px;
}

.mode-item {
  flex: 1;
  border: none;
  background: transparent;
  padding: 10px 0;
  border-radius: 9px;
  font-size: 14px;
  font-weight: 600;
  color: var(--ledger-muted);
  transition: all 0.2s ease;
  cursor: pointer;
}

.mode-item.active {
  background: #fff;
  color: var(--ledger-primary);
  box-shadow: 0 4px 10px rgba(31, 35, 41, 0.08);
}

.login-action {
  padding: 22px 16px 0;
}

.forgot-row {
  display: flex;
  justify-content: flex-end;
  padding: 10px 20px 0;
}

.forgot-link {
  border: none;
  background: transparent;
  font-size: 12px;
  color: var(--ledger-primary);
  cursor: pointer;
}

.login-tip {
  margin: 18px 8px 0;
  text-align: center;
  font-size: 12px;
  line-height: 1.6;
  color: #b0b6c1;
}

.register-link {
  display: block;
  width: 100%;
  margin-top: 14px;
  padding: 6px 0;
  border: none;
  background: transparent;
  text-align: center;
  font-size: 13px;
  color: var(--ledger-primary);
  cursor: pointer;
}

.sms-button,
.captcha-refresh {
  border: none;
  background: transparent;
  color: var(--ledger-primary);
  font-size: 12px;
  cursor: pointer;
}

.sms-button {
  padding: 0 4px;
  white-space: nowrap;
}

.sms-button:disabled {
  color: var(--ledger-muted);
  cursor: default;
}

.captcha-refresh {
  width: 112px;
  height: 38px;
  padding: 0;
  display: flex;
  align-items: center;
  justify-content: center;
}

.captcha-refresh:disabled {
  cursor: default;
}

.captcha-image {
  width: 110px;
  height: 38px;
  object-fit: contain;
}

:deep(.van-cell-group--inset) {
  margin: 0;
  border-radius: 14px;
  background: #fdf6f9;
}

:deep(.van-field) {
  background: transparent;
}
</style>
