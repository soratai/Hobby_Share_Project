<template>
  <div class="page page--plain import-page">
    <van-nav-bar
      title="导入账单"
      left-arrow
      fixed
      placeholder
      @click-left="router.back()"
    />

    <div class="intro card">
      <div class="intro-icon">
        <van-icon name="records" size="26" />
      </div>
      <div>
        <h2>一键导入历史账单</h2>
        <p>自动识别支付宝 / 微信导出的 CSV 账单，按消费内容智能归类</p>
      </div>
    </div>

    <div class="upload-card card">
      <div
        class="upload-box"
        :class="{ busy: uploading }"
        role="button"
        @click="pickFile"
      >
        <van-loading v-if="uploading" size="26" />
        <van-icon v-else name="upgrade" size="30" />
        <p>{{ uploading ? '正在解析账单...' : '选择 CSV 账单文件' }}</p>
        <span>支持支付宝、微信导出的账单</span>
      </div>
      <input
        ref="fileInput"
        class="file-input"
        type="file"
        accept=".csv,.txt,text/csv"
        @change="onFileChange"
      />
    </div>

    <div v-if="result" class="result-card card">
      <div class="result-head">
        <van-icon name="passed" size="26" color="#1fc46a" />
        <div>
          <h3>导入完成</h3>
          <p>{{ result.message }}</p>
        </div>
      </div>
      <div class="result-stats">
        <div class="result-stat">
          <b class="money">{{ result.imported }}</b>
          <span>成功导入</span>
        </div>
        <div class="result-stat">
          <b class="money">{{ result.duplicated }}</b>
          <span>重复跳过</span>
        </div>
        <div class="result-stat">
          <b class="money">{{ result.failed }}</b>
          <span>无效跳过</span>
        </div>
      </div>
      <van-button block round type="primary" @click="router.replace('/')">
        查看账单
      </van-button>
    </div>

    <div class="help-card card">
      <h3>如何导出账单</h3>
      <div class="help-item">
        <span class="help-tag alipay">支付宝</span>
        <p>我的 → 账单 → 右上角「…」→ 开具交易流水证明 / 导出账单 → 下载 CSV 文件</p>
      </div>
      <div class="help-item">
        <span class="help-tag wechat">微信</span>
        <p>我 → 服务 → 钱包 → 账单 → 常见问题 → 下载账单 → 用于个人对账，解压后上传 CSV</p>
      </div>
      <p class="help-note">重复导入的账单会自动去重，不会产生重复记录。</p>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { showToast } from 'vant'

import { importBill } from '../api/ledger'

const router = useRouter()
const fileInput = ref(null)
const uploading = ref(false)
const result = ref(null)

function pickFile() {
  if (!uploading.value) {
    fileInput.value?.click()
  }
}

async function onFileChange(event) {
  const rawFile = event.target.files?.[0]
  event.target.value = ''
  if (!rawFile) return

  if (!/\.(csv|txt)$/i.test(rawFile.name)) {
    showToast('请选择 CSV 格式的账单文件')
    return
  }

  uploading.value = true
  result.value = null
  try {
    result.value = await importBill(rawFile)
    showToast('账单导入完成')
  } catch (error) {
    // 错误提示由请求拦截器统一处理
  } finally {
    uploading.value = false
  }
}
</script>

<style scoped>
.import-page {
  background: var(--ledger-bg);
  padding-bottom: calc(24px + env(safe-area-inset-bottom));
}

.intro {
  display: flex;
  align-items: flex-start;
  gap: 14px;
  margin: 16px;
  padding: 18px;
}

.intro-icon {
  flex: 0 0 48px;
  width: 48px;
  height: 48px;
  border-radius: 15px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  background: var(--ledger-gradient);
  box-shadow: 0 8px 16px rgba(255, 92, 51, 0.28);
}

.intro h2 {
  margin: 2px 0 6px;
  font-size: 16px;
}

.intro p {
  margin: 0;
  font-size: 12px;
  line-height: 1.6;
  color: var(--ledger-muted);
}

.upload-card {
  margin: 0 16px 14px;
  padding: 16px;
}

.file-input {
  display: none;
}

.upload-box {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 30px 16px;
  border: 1.5px dashed #ffc9de;
  border-radius: 14px;
  background: #fff9fb;
  color: var(--ledger-primary);
  cursor: pointer;
}

.upload-box p {
  margin: 0;
  font-size: 15px;
  font-weight: 600;
}

.upload-box span {
  font-size: 11px;
  color: var(--ledger-muted);
}

.upload-box.busy {
  opacity: 0.8;
}

.result-card {
  margin: 0 16px 14px;
  padding: 18px;
}

.result-head {
  display: flex;
  align-items: flex-start;
  gap: 12px;
}

.result-head h3 {
  margin: 0 0 4px;
  font-size: 16px;
}

.result-head p {
  margin: 0;
  font-size: 12px;
  color: var(--ledger-muted);
}

.result-stats {
  display: flex;
  padding: 16px 0;
  margin: 14px 0;
  border-top: 1px solid var(--ledger-line);
  border-bottom: 1px solid var(--ledger-line);
}

.result-stat {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
}

.result-stat b {
  font-size: 22px;
  color: var(--ledger-text);
}

.result-stat span {
  font-size: 11px;
  color: var(--ledger-muted);
}

.help-card {
  margin: 0 16px;
  padding: 18px;
}

.help-card h3 {
  margin: 0 0 14px;
  font-size: 14px;
}

.help-item {
  display: flex;
  gap: 10px;
  align-items: flex-start;
  margin-bottom: 12px;
}

.help-tag {
  flex: 0 0 46px;
  padding: 3px 0;
  border-radius: 6px;
  font-size: 11px;
  text-align: center;
  color: #fff;
}

.help-tag.alipay {
  background: #1677ff;
}

.help-tag.wechat {
  background: #07c160;
}

.help-item p {
  margin: 0;
  font-size: 12px;
  line-height: 1.7;
  color: #5c6370;
}

.help-note {
  margin: 6px 0 0;
  font-size: 11px;
  color: var(--ledger-muted);
}

:deep(.van-nav-bar__title) {
  font-weight: 600;
}
</style>
