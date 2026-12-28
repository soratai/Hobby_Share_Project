<template>
  <div class="reset-page">
    <div class="reset-hero">
      <button type="button" class="back-button" aria-label="返回登录" @click="goLogin">
        <van-icon name="arrow-left" size="20" />
      </button>
      <h1>重置密码</h1>
      <p>通过手机短信验证后设置新密码</p>
    </div>

    <div class="reset-card">
      <van-form @submit="onSubmit">
        <van-cell-group inset>
          <van-field
            v-model="form.phone"
            name="phone"
            type="tel"
            maxlength="11"
            placeholder="请输入注册手机号"
            left-icon="phone-o"
            clearable
            :rules="[{ required: true, message: '请输入手机号' }]"
          />
          <van-field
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
            v-model="form.password"
            type="password"
            name="password"
            placeholder="设置新密码（至少 6 位）"
            left-icon="lock"
            :rules="[{ required: true, message: '请设置新密码' }]"
          />
          <van-field
            v-model="form.confirmPassword"
            type="password"
            name="confirmPassword"
            placeholder="请再次输入新密码"
            left-icon="lock"
            :rules="[{ required: true, message: '请再次输入新密码' }]"
          />
        </van-cell-group>

        <div class="reset-action">
          <van-button
            block
            round
            type="primary"
            native-type="submit"
            :loading="loading"
            loading-text="提交中..."
          >
            重置密码
          </van-button>
        </div>
      </van-form>

      <p class="reset-tip">验证码 5 分钟内有效，重置成功后请使用新密码登录</p>

      <button type="button" class="login-link" @click="goLogin">
        想起密码了？返回登录
      </button>
    </div>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { showToast } from 'vant'

import { resetPassword, sendResetSms } from '../api/auth'

const router = useRouter()
const PHONE_RE = /^1[3-9]\d{9}$/

const form = reactive({
  phone: '',
  smsCode: '',
  password: '',
  confirmPassword: '',
})
const loading = ref(false)
const smsSending = ref(false)
const countdown = ref(0)
let timer = null

const smsButtonText = computed(() => {
  if (countdown.value > 0) return `${countdown.value}s 后重发`
  return smsSending.value ? '发送中...' : '获取验证码'
})

function goLogin() {
  router.replace('/login')
}

async function sendSms() {
  if (countdown.value > 0 || smsSending.value) return
  if (!PHONE_RE.test(form.phone)) {
    showToast('请输入正确的手机号')
    return
  }
  smsSending.value = true
  try {
    await sendResetSms({ phone: form.phone })
    showToast('验证码已发送')
    startCountdown(60)
  } catch (error) {
    // 错误提示由请求拦截器统一处理
  } finally {
    smsSending.value = false
  }
}

async function onSubmit() {
  if (!PHONE_RE.test(form.phone)) {
    showToast('请输入正确的手机号')
    return
  }
  const code = form.smsCode.trim()
  if (!code) {
    showToast('请输入短信验证码')
    return
  }
  if (form.password.length < 6) {
    showToast('密码至少 6 位')
    return
  }
  if (form.password !== form.confirmPassword) {
    showToast('两次输入的密码不一致')
    return
  }

  loading.value = true
  try {
    await resetPassword({
      phone: form.phone,
      sms_code: code,
      new_password: form.password,
    })
    showToast('密码已重置，请重新登录')
    router.replace('/login')
  } catch (error) {
    // 错误提示由请求拦截器统一处理
  } finally {
    loading.value = false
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
.reset-page {
  min-height: 100vh;
  background: var(--ledger-gradient);
  padding: 0 20px calc(24px + env(safe-area-inset-bottom));
  display: flex;
  flex-direction: column;
}

.reset-hero {
  padding: calc(48px + env(safe-area-inset-top)) 8px 36px;
  color: #fff;
}

.back-button {
  width: 38px;
  height: 38px;
  margin-bottom: 20px;
  border: none;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.2);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
}

.reset-hero h1 {
  margin: 0;
  font-size: 28px;
  letter-spacing: 1px;
}

.reset-hero p {
  margin: 10px 0 0;
  font-size: 14px;
  color: rgba(255, 255, 255, 0.82);
}

.reset-card {
  background: #fff;
  border-radius: 22px;
  padding: 24px 16px 20px;
  box-shadow: 0 18px 40px rgba(220, 63, 115, 0.16);
}

.reset-action {
  padding: 22px 16px 0;
}

.reset-tip {
  margin: 18px 8px 0;
  text-align: center;
  font-size: 12px;
  line-height: 1.6;
  color: #b0b6c1;
}

.login-link {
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

.sms-button {
  border: none;
  background: transparent;
  color: var(--ledger-primary);
  font-size: 12px;
  padding: 0 4px;
  white-space: nowrap;
  cursor: pointer;
}

.sms-button:disabled {
  color: var(--ledger-muted);
  cursor: default;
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
