<template>
  <div class="page profile-page">
    <div class="gradient-header profile-header">
      <div class="avatar">{{ initial }}</div>
      <div class="profile-info">
        <h2>{{ username }}</h2>
        <p>轻记账 · 个人账本</p>
      </div>
    </div>

    <div class="content">
      <van-cell-group inset class="menu-group">
        <van-cell
          title="导入账单"
          icon="records"
          label="支持支付宝 / 微信 CSV"
          is-link
          @click="router.push('/import')"
        />
        <van-cell
          title="月度统计"
          icon="bar-chart-o"
          label="查看分类占比与趋势"
          is-link
          @click="router.push('/stats')"
        />
      </van-cell-group>

      <van-cell-group inset class="menu-group">
        <van-cell title="数据存储" icon="cluster-o" value="PostgreSQL" />
        <van-cell title="版本" icon="info-o" value="v1.0.0" />
      </van-cell-group>

      <div class="logout-wrap">
        <van-button block round plain type="danger" @click="logout">退出登录</van-button>
      </div>
    </div>

    <BottomNav />
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { showConfirmDialog } from 'vant'

import BottomNav from '../components/BottomNav.vue'

const router = useRouter()
const username = localStorage.getItem('ledger_username') || '记账用户'
const initial = computed(() => username.slice(0, 1).toUpperCase())

async function logout() {
  try {
    await showConfirmDialog({
      title: '退出登录',
      message: '退出后需要重新登录才能继续记账，确定退出吗？',
    })
  } catch (error) {
    return
  }
  localStorage.removeItem('ledger_token')
  localStorage.removeItem('ledger_username')
  router.replace('/login')
}
</script>

<style scoped>
.profile-page {
  background: var(--ledger-bg);
}

.profile-header {
  display: flex;
  align-items: center;
  gap: 16px;
  padding-bottom: 34px;
}

.avatar {
  position: relative;
  z-index: 1;
  width: 64px;
  height: 64px;
  border-radius: 22px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 26px;
  font-weight: 700;
  color: #fff;
  background: rgba(255, 255, 255, 0.22);
  backdrop-filter: blur(6px);
}

.profile-info {
  position: relative;
  z-index: 1;
}

.profile-info h2 {
  margin: 0;
  font-size: 21px;
}

.profile-info p {
  margin: 6px 0 0;
  font-size: 12px;
  color: rgba(255, 255, 255, 0.78);
}

.content {
  padding: 18px 0 0;
}

.menu-group {
  margin-bottom: 14px;
}

.logout-wrap {
  padding: 14px 20px calc(20px + env(safe-area-inset-bottom));
}

:deep(.van-cell__label) {
  font-size: 11px;
}
</style>
