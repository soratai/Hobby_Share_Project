<template>
  <div class="page page--plain add-page">
    <van-nav-bar
      title="记一笔"
      left-arrow
      fixed
      placeholder
      @click-left="router.back()"
    />

    <div class="type-switch">
      <button
        type="button"
        class="type-item"
        :class="{ active: form.type === 'expense' }"
        @click="switchType('expense')"
      >
        支出
      </button>
      <button
        type="button"
        class="type-item"
        :class="{ active: form.type === 'income' }"
        @click="switchType('income')"
      >
        收入
      </button>
    </div>

    <div class="amount-panel card" @click="keyboardVisible = true">
      <div class="amount-label">{{ form.type === 'expense' ? '支出金额' : '收入金额' }}</div>
      <div class="amount-value money" :class="{ placeholder: !form.amount }">
        <span class="yuan">¥</span>{{ form.amount || '0.00' }}
      </div>
    </div>

    <div class="form-card card">
      <div class="section-title">选择分类</div>
      <div v-if="visibleCategories.length" class="cat-grid">
        <button
          v-for="category in visibleCategories"
          :key="category.id"
          type="button"
          class="cat-item"
          :class="{ active: form.category_id === category.id }"
          @click="form.category_id = category.id"
        >
          <span class="cat-icon" :style="{ color: category.color, background: category.color + '1a' }">
            <van-icon :name="category.icon" size="20" />
          </span>
          <span class="cat-name">{{ category.name }}</span>
        </button>
      </div>
      <div v-else class="cat-loading">分类加载中...</div>
    </div>

    <van-cell-group inset class="detail-group">
      <van-cell title="日期" :value="dateText" is-link @click="openDatePicker" />
      <van-field
        v-model="form.merchant"
        label="商家"
        placeholder="商家或用途（选填）"
        maxlength="30"
      />
      <van-field
        v-model="form.description"
        label="备注"
        placeholder="补充说明（选填）"
        maxlength="60"
      />
    </van-cell-group>

    <div class="save-bar">
      <van-button block round type="primary" :loading="saving" @click="save">保存</van-button>
    </div>

    <van-popup v-model:show="datePickerVisible" position="bottom" round>
      <van-date-picker
        v-model="dateValue"
        :min-date="minDate"
        :max-date="maxDate"
        title="选择日期"
        @confirm="onDateConfirm"
        @cancel="datePickerVisible = false"
      />
    </van-popup>

    <van-number-keyboard
      v-model="form.amount"
      :show="keyboardVisible"
      extra-key="."
      close-button-text="完成"
      :maxlength="10"
      safe-area-inset-bottom
      @blur="keyboardVisible = false"
    />
  </div>
</template>

<script setup>
import dayjs from 'dayjs'
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { showToast } from 'vant'

import { createTransaction, fetchCategories } from '../api/ledger'

const router = useRouter()
const categories = ref([])
const keyboardVisible = ref(false)
const datePickerVisible = ref(false)
const saving = ref(false)

const today = dayjs()
const form = reactive({
  type: 'expense',
  amount: '',
  category_id: null,
  merchant: '',
  description: '',
  date: today.format('YYYY-MM-DD'),
})

const dateValue = ref(form.date.split('-'))
const minDate = new Date(2020, 0, 1)
const maxDate = new Date(2035, 11, 31)

const visibleCategories = computed(() =>
  categories.value.filter((category) => category.type === form.type),
)

const dateText = computed(() => dayjs(form.date).format('M月D日'))

watch(
  () => form.amount,
  (value) => {
    let next = String(value).replace(/[^\d.]/g, '')
    const firstDot = next.indexOf('.')
    if (firstDot !== -1) {
      next = next.slice(0, firstDot + 1) + next.slice(firstDot + 1).replace(/\./g, '')
    }
    const [integer, decimal] = next.split('.')
    next = integer.slice(0, 7) + (decimal !== undefined ? `.${decimal.slice(0, 2)}` : '')
    if (next !== value) {
      form.amount = next
    }
  },
)

onMounted(async () => {
  try {
    categories.value = await fetchCategories()
    selectFirstCategory()
    setTimeout(() => {
      keyboardVisible.value = true
    }, 300)
  } catch (error) {
    // 错误提示由请求拦截器统一处理
  }
})

function selectFirstCategory() {
  if (!visibleCategories.value.some((category) => category.id === form.category_id)) {
    form.category_id = visibleCategories.value[0]?.id ?? null
  }
}

function switchType(type) {
  form.type = type
  selectFirstCategory()
}

function openDatePicker() {
  dateValue.value = form.date.split('-')
  datePickerVisible.value = true
}

function onDateConfirm() {
  form.date = dateValue.value.join('-')
  datePickerVisible.value = false
}

async function save() {
  const amountValue = Number(form.amount)
  if (!form.amount || !Number.isFinite(amountValue) || amountValue <= 0) {
    showToast('请输入正确的金额')
    return
  }
  if (!form.category_id) {
    showToast('请选择分类')
    return
  }

  saving.value = true
  try {
    const time = form.date === today.format('YYYY-MM-DD')
      ? dayjs().format('HH:mm:ss')
      : '12:00:00'
    await createTransaction({
      type: form.type,
      amount: amountValue,
      category_id: form.category_id,
      merchant: form.merchant.trim(),
      description: form.description.trim(),
      occurred_at: `${form.date}T${time}`,
      source: 'manual',
    })
    showToast('已保存')
    router.replace({ path: '/', query: { month: form.date.slice(0, 7) } })
  } catch (error) {
    // 错误提示由请求拦截器统一处理
  } finally {
    saving.value = false
  }
}
</script>

<style scoped>
.add-page {
  background: var(--ledger-bg);
  padding-bottom: calc(24px + env(safe-area-inset-bottom));
}

.type-switch {
  display: flex;
  gap: 8px;
  margin: 14px 16px 0;
  padding: 4px;
  background: #fff;
  border-radius: 14px;
  box-shadow: 0 6px 18px rgba(31, 35, 41, 0.05);
}

.type-item {
  flex: 1;
  border: none;
  background: transparent;
  padding: 10px 0;
  border-radius: 11px;
  font-size: 15px;
  font-weight: 600;
  color: var(--ledger-muted);
  transition: all 0.2s ease;
}

.type-item.active {
  color: #fff;
  background: var(--ledger-gradient);
  box-shadow: 0 8px 16px rgba(255, 92, 51, 0.28);
}

.amount-panel {
  margin: 14px 16px 0;
  padding: 18px 20px 20px;
}

.amount-label {
  font-size: 12px;
  color: var(--ledger-muted);
}

.amount-value {
  margin-top: 6px;
  font-size: 40px;
  font-weight: 700;
  color: var(--ledger-text);
}

.amount-value.placeholder {
  color: #c9ced8;
}

.amount-value .yuan {
  font-size: 22px;
  margin-right: 4px;
  color: var(--ledger-primary);
}

.form-card {
  margin: 14px 16px 0;
  padding: 16px;
}

.section-title {
  font-size: 13px;
  font-weight: 600;
  color: var(--ledger-muted);
  margin-bottom: 10px;
}

.cat-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 6px;
}

.cat-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  padding: 10px 0;
  border: 2px solid transparent;
  border-radius: 14px;
  background: transparent;
  transition: all 0.18s ease;
}

.cat-item.active {
  background: #fff6f9;
  border-color: var(--ledger-primary);
}

.cat-icon {
  width: 42px;
  height: 42px;
  border-radius: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.cat-name {
  font-size: 12px;
  color: var(--ledger-muted);
}

.cat-item.active .cat-name {
  color: var(--ledger-primary);
  font-weight: 600;
}

.cat-loading {
  padding: 24px 0;
  text-align: center;
  font-size: 13px;
  color: var(--ledger-muted);
}

.detail-group {
  margin-top: 14px;
}

.save-bar {
  padding: 22px 20px calc(10px + env(safe-area-inset-bottom));
}

:deep(.van-nav-bar__title) {
  font-weight: 600;
}
</style>
