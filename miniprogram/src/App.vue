<script>
export default {
  onLaunch() {
    // 预留：小程序启动时检查本地登录态
  },
}
</script>

<style>
page {
  background: #fff6f9;
  color: #1f2329;
  font-family: -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Helvetica,
    'PingFang SC', 'Microsoft YaHei', sans-serif;
}

.page {
  min-height: 100vh;
  padding: 24rpx 24rpx 48rpx;
  box-sizing: border-box;
}

.card {
  background: #ffffff;
  border-radius: 24rpx;
  padding: 28rpx;
  box-shadow: 0 8rpx 30rpx rgba(220, 63, 115, 0.08);
}

.section-title {
  display: block;
  font-size: 30rpx;
  font-weight: 600;
  margin-bottom: 16rpx;
}

.muted {
  color: #9aa0ac;
  font-size: 24rpx;
}

.empty {
  padding: 48rpx 0;
  text-align: center;
  color: #b0b6c1;
  font-size: 26rpx;
}

.primary-button {
  margin-top: 24rpx;
  background: #f4568a;
  color: #ffffff;
  border-radius: 999rpx;
  font-size: 28rpx;
  padding: 18rpx 0;
  text-align: center;
}
</style>
