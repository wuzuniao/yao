<template>
  <view :data-theme="themeKey" class="register-page">
    <!-- 顶部返回按钮（次级页面统一返回组件） -->
    <BackButton />

    <view class="register-page__canvas">
      <!-- 白色卡片容器 -->
      <view class="register-page__card guide-target-register-card">
        <!-- 标题区 -->
        <view class="register-page__header">
          <text class="register-page__title">{{ $t('auth.registerTitle') }}</text>
          <text class="register-page__subtitle">{{ $t('auth.registerSubtitle') }}</text>
        </view>

        <!-- 注册表单 -->
        <view class="register-page__form">
          <!-- 用户名 -->
          <view class="register-page__field">
            <text class="register-page__label">{{ $t('auth.usernameOrEmail') }}</text>
            <input
              class="register-page__input"
              :class="{ 'register-page__input--error': errors.username }"
              v-model="form.username"
              :placeholder="$t('validate.usernamePlaceholder')"
              placeholder-class="register-page__placeholder"
              :placeholder-style="phStyle('username')"
              :maxlength="usernameLimit.max"
              @input="e => form.username = usernameLimit.handleInput(e)"
              @focus="handleFocus('username')"
              @blur="handleBlur('username')"
            />
            <text v-if="errors.username" class="register-page__error-text">{{ errors.username }}</text>
            <text v-if="usernameLimit.limitReached" class="register-page__limit-text">{{ usernameLimit.limitHint }}</text>
          </view>

          <!-- 密码 -->
          <view class="register-page__field">
            <text class="register-page__label">{{ $t('auth.password') }}</text>
            <view
              class="register-page__password-row"
              :class="{ 'register-page__password-row--error': errors.password }"
            >
              <input
                class="register-page__input register-page__input--password"
                v-model="form.password"
                :password="!showPassword"
                :key="'reg-pwd-' + showPassword"
                :placeholder="$t('auth.passwordPlaceholder')"
                placeholder-class="register-page__placeholder"
                :placeholder-style="phStyle('password')"
                :maxlength="passwordLimit.max"
                @input="e => form.password = passwordLimit.handleInput(e)"
                @focus="handleFocus('password')"
                @blur="handleBlur('password')"
              />
              <view class="register-page__eye" @click="togglePassword">
                <PasswordEye :visible="showPassword" />
              </view>
            </view>
            <text v-if="errors.password" class="register-page__error-text">{{ errors.password }}</text>
            <text v-if="passwordLimit.limitReached" class="register-page__limit-text">{{ passwordLimit.limitHint }}</text>
          </view>

          <!-- 确认密码 -->
          <view class="register-page__field">
            <text class="register-page__label">{{ $t('auth.confirmPassword') }}</text>
            <view
              class="register-page__password-row"
              :class="{ 'register-page__password-row--error': errors.confirmPassword }"
            >
              <input
                class="register-page__input register-page__input--password"
                v-model="form.confirmPassword"
                :password="!showConfirmPassword"
                :key="'reg-cpwd-' + showConfirmPassword"
                :placeholder="$t('auth.confirmPasswordPlaceholder')"
                placeholder-class="register-page__placeholder"
                :placeholder-style="phStyle('confirmPassword')"
                :maxlength="confirmPwdLimit.max"
                @input="e => form.confirmPassword = confirmPwdLimit.handleInput(e)"
                @focus="handleFocus('confirmPassword')"
                @blur="handleBlur('confirmPassword')"
              />
              <view class="register-page__eye" @click="toggleConfirmPassword">
                <PasswordEye :visible="showConfirmPassword" />
              </view>
            </view>
            <text v-if="errors.confirmPassword" class="register-page__error-text">{{ errors.confirmPassword }}</text>
            <text v-if="confirmPwdLimit.limitReached" class="register-page__limit-text">{{ confirmPwdLimit.limitHint }}</text>
          </view>

          <!-- 电子邮箱 -->
          <view class="register-page__field">
            <text class="register-page__label">{{ $t('auth.email') }}</text>
            <input
              class="register-page__input"
              :class="{ 'register-page__input--error': errors.email }"
              v-model="form.email"
              :placeholder="$t('auth.emailPlaceholder')"
              placeholder-class="register-page__placeholder"
              :placeholder-style="phStyle('email')"
              :maxlength="emailLimit.max"
              @input="e => form.email = emailLimit.handleInput(e)"
              @focus="handleFocus('email')"
              @blur="handleBlur('email')"
            />
            <text v-if="errors.email" class="register-page__error-text">{{ errors.email }}</text>
            <text v-if="emailLimit.limitReached" class="register-page__limit-text">{{ emailLimit.limitHint }}</text>
          </view>

          <!-- 验证码 -->
          <view class="register-page__field">
            <text class="register-page__label">{{ $t('auth.code') }}</text>
            <view class="register-page__code-row">
              <input
                class="register-page__code-input"
                :class="{ 'register-page__code-input--error': errors.code }"
                v-model="form.code"
                :placeholder="$t('auth.codePlaceholder')"
                placeholder-class="register-page__placeholder"
                :placeholder-style="phStyle('code')"
                :maxlength="codeLimit.max"
                @input="e => form.code = codeLimit.handleInput(e)"
                @focus="handleFocus('code')"
                @blur="handleBlur('code')"
              />
              <view
                class="register-page__code-btn"
                :class="{ 'register-page__code-btn--disabled': counting || isSending }"
                @click="handleGetCode"
              >
                <text class="register-page__code-btn-text">{{ codeText }}</text>
              </view>
            </view>
            <text v-if="errors.code" class="register-page__error-text">{{ errors.code }}</text>
            <text v-if="codeLimit.limitReached" class="register-page__limit-text">{{ codeLimit.limitHint }}</text>
          </view>

          <!-- 协议勾选 -->
          <view class="register-page__agree" @click="toggleAgree">
            <view class="register-page__checkbox" :class="{ 'register-page__checkbox--checked': agreed }">
              <view v-if="agreed" class="register-page__checkmark"></view>
            </view>
            <!-- #ifdef MP-WEIXIN -->
            <!-- 小程序端不展示外部协议链接：文案引导查看小程序自身《用户隐私保护指引》 -->
            <text class="register-page__agree-text">{{ $t('auth.agreeReadPrefix') }}</text>
            <text class="register-page__agree-link" @click.stop="openPrivacy">{{ $t('auth.privacyGuideName') }}</text>
            <!-- #endif -->
            <!-- #ifndef MP-WEIXIN -->
            <text class="register-page__agree-text">{{ $t('auth.agreePrefix') }}</text>
            <text class="register-page__agree-link" @click.stop="openAgreement">{{ $t('auth.agreementName') }}</text>
            <text class="register-page__agree-text">{{ $t('auth.and') }}</text>
            <text class="register-page__agree-link" @click.stop="openPrivacy">{{ $t('auth.privacyName') }}</text>
            <!-- #endif -->
          </view>

          <!-- 注册按钮 -->
          <view class="register-page__submit guide-target-register-submit" @click="handleRegister">
            <text class="register-page__submit-text">{{ $t('auth.register') }}</text>
          </view>
        </view>
      </view>

      <!-- 底部登录链接（仅“去登录”可点击） -->
      <view class="register-page__footer">
        <text class="register-page__footer-text">{{ $t('auth.hasAccount') }}</text>
        <text class="register-page__footer-link" @click="goLogin">{{ $t('auth.goLogin') }}</text>
      </view>
    </view>
  </view>
</template>

<script setup>
/**
 * 注册页（register.vue）
 * --------------------------------------------------------------------------
 * 功能：新用户账号注册（前端 + 后端双重校验）
 *  - 表单字段：用户名、密码、确认密码、电子邮箱、验证码
 *  - 输入校验（前端）：
 *      · 用户名：仅中文/英文/数字，长度 2-15
 *      · 密码：8-20 位，大小写字母/数字/特殊符号至少三种
 *      · 邮箱：标准邮箱格式
 *      · 验证码：6 位数字，需通过后端发送并匹配（后端二次校验）
 *  - 验证码：点击「获取验证码」调用后端发送邮件，60 秒倒计时防重复
 *  - 隐私政策同意机制：
 *      · 已勾选 → 直接提交
 *      · 未勾选 → 弹出确认弹窗（确认/取消）；确认则自动勾选并提交，取消则关闭弹窗
 *  - 注册按钮：前端校验通过后调用后端 /register 接口入库
 *  - 底部提供登录入口，跳转 login.vue
 *  - 协议查看入口分端（pages/user/composables/useAgreement.js）：
 *    小程序端不展示《服务协议》《隐私政策》外链，改引导查看小程序自身
 *    《用户隐私保护指引》（wx.openPrivacyContract 直接打开）；
 *    App/H5 端跳转站内协议页直接阅读全文，均不复制链接到剪贴板
 * 输入框 placeholder 聚焦交互复用 composables/usePlaceholder.js
 */
import { reactive, ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import BackButton from '../../components/BackButton.vue'
import PasswordEye from '../../components/PasswordEye.vue'
import { usePlaceholder } from '../../composables/usePlaceholder'
import { useInputLimit } from '../../composables/useInputLimit'
import { sendRegisterCode, registerUser } from '../../api/modules/user'
import { useShare } from '../../composables/useShare'
import { useGuideTarget } from '../../composables/useGuideTarget'
import { openAgreement, openPrivacy } from './composables/useAgreement'
import { useGuideStore } from '../../store/modules/guide'
import { t } from '../../locale'

useShare({ title: t('share.register') })

const guideStore = useGuideStore()

// 新手引导：上报注册卡片位置（非微信小程序端第 3 步目标）
// 高亮整个注册卡片而非仅注册按钮，确保用户可填写表单后再点击注册
useGuideTarget('register-card', '.guide-target-register-card')

const form = reactive({
  username: '',
  password: '',
  confirmPassword: '',
  email: '',
  code: ''
})

// 各字段错误信息（失焦时实时校验并写入，输入时清空）
const errors = reactive({
  username: '',
  password: '',
  confirmPassword: '',
  email: '',
  code: ''
})

const agreed = ref(false)
const codeText = ref(t('auth.codeGet'))
const counting = ref(false)
const isSending = ref(false)
const submitting = ref(false)

// 输入框 placeholder 聚焦交互：聚焦变浅灰 var(--color-text-disabled)，失焦恢复 placeholder-class 原始色
const { onFocus, onBlur, phStyle } = usePlaceholder()

// 输入框字符限制（与后端字段长度严格匹配）
const usernameLimit = useInputLimit(15, /^[\u4e00-\u9fa5a-zA-Z0-9]$/)
const passwordLimit = useInputLimit(20)
const confirmPwdLimit = useInputLimit(20)
const emailLimit = useInputLimit(254)
const codeLimit = useInputLimit(6, /^\d$/)

// 新手引导：页面显示时上报当前页面（引导激活时推进/回退步骤）
onShow(() => {
  guideStore.onPageEnter('register')
})

// 密码显隐切换（默认隐藏，点击眼睛睁眼显示明文）
const showPassword = ref(false)
const showConfirmPassword = ref(false)
function togglePassword() {
  showPassword.value = !showPassword.value
}
function toggleConfirmPassword() {
  showConfirmPassword.value = !showConfirmPassword.value
}

// ===== 前端输入校验（与后端规则保持一致）=====
function validateUsername(v) {
  if (!v) return t('validate.usernameRequired')
  if (v.length < 2 || v.length > 15) return t('validate.usernameLength')
  if (!/^[\u4e00-\u9fa5a-zA-Z0-9]+$/.test(v)) return t('validate.usernameFormat')
  return ''
}

function validatePassword(v) {
  if (!v) return t('validate.passwordRequired')
  if (v.length < 8 || v.length > 20) return t('validate.passwordLength')
  let categories = 0
  if (/[a-z]/.test(v)) categories++
  if (/[A-Z]/.test(v)) categories++
  if (/[0-9]/.test(v)) categories++
  if (/[^a-zA-Z0-9]/.test(v)) categories++
  if (categories < 3) return t('validate.passwordStrength')
  return ''
}

function validateConfirmPassword(v) {
  if (!v) return t('validate.confirmPasswordRequired')
  if (v !== form.password) return t('validate.confirmPasswordMismatch')
  return ''
}

function validateEmail(v) {
  if (!v) return t('validate.emailRequired')
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v)) return t('validate.emailFormat')
  return ''
}

// 失焦时校验指定字段并写入 errors（实时反馈）
function validateField(field) {
  const map = {
    username: validateUsername,
    password: validatePassword,
    confirmPassword: validateConfirmPassword,
    email: validateEmail,
    code: (v) => (!v ? t('validate.codeRequired') : '')
  }
  errors[field] = map[field](form[field])
}

// 失焦处理：先恢复 placeholder 原始色，再触发字段校验
function handleBlur(field) {
  onBlur()
  // 密码修改后需联动重新校验确认密码
  if (field === 'password' && form.confirmPassword) {
    validateField('confirmPassword')
  }
  validateField(field)
}

// 聚焦处理：记录聚焦字段并清空该字段错误
function handleFocus(field) {
  onFocus(field)
  errors[field] = ''
}

function toggleAgree() {
  agreed.value = !agreed.value
}

// ===== 获取验证码：前端校验邮箱 → 调用后端发送邮件 → 倒计时 =====
async function handleGetCode() {
  if (counting.value || isSending.value) return
  const emailErr = validateEmail(form.email)
  if (emailErr) {
    errors.email = emailErr
    uni.showToast({ title: emailErr, icon: 'none' })
    return
  }
  await requestCode()
}

// 网络错误时提供重试机制：modal 提示原因，确认则重试
async function requestCode() {
  isSending.value = true
  codeText.value = t('auth.codeSending')
  try {
    await sendRegisterCode(form.email)
    uni.showToast({ title: t('auth.codeSent'), icon: 'none' })
    startCountdown()
  } catch (e) {
    // 发送失败恢复按钮，允许用户立即重试
    codeText.value = t('auth.codeGet')
    if (e.isNetworkError) {
      // 网络错误：弹窗提示原因并提供重试入口
      uni.showModal({
        title: t('auth.sendFailed'),
        content: e.message,
        confirmText: t('common.confirm'),
        cancelText: t('common.cancel'),
        success: (res) => {
          if (res.confirm) requestCode()
        }
      })
    } else {
      // 业务错误（如邮箱已注册）：toast 提示
      uni.showToast({ title: e.message, icon: 'none' })
    }
  } finally {
    isSending.value = false
  }
}

function startCountdown() {
  let sec = 60
  counting.value = true
  codeText.value = `${sec}s`
  const timer = setInterval(() => {
    sec--
    if (sec <= 0) {
      clearInterval(timer)
      counting.value = false
      codeText.value = t('auth.codeGet')
    } else {
      codeText.value = `${sec}s`
    }
  }, 1000)
}

// ===== 注册提交：前端校验 → 隐私政策确认 → 调用后端入库 =====
function handleRegister() {
  if (submitting.value) return

  // 1. 前端字段校验（同步写入 errors 以展示视觉反馈）
  validateField('username')
  validateField('password')
  validateField('confirmPassword')
  validateField('email')
  validateField('code')
  const firstErr = ['username', 'password', 'confirmPassword', 'email', 'code'].find(
    (f) => errors[f]
  )
  if (firstErr) {
    uni.showToast({ title: errors[firstErr], icon: 'none' })
    return
  }

  // 2. 隐私政策同意机制
  if (!agreed.value) {
    uni.showModal({
      title: t('common.tip'),
      // #ifdef MP-WEIXIN
      /* 小程序端不引导复制外部协议链接，改引导查看小程序自身隐私保护指引 */
      content: t('auth.agreePrivacyMp'),
      // #endif
      // #ifndef MP-WEIXIN
      content: t('auth.agreePrivacyOnly'),
      // #endif
      confirmText: t('common.confirm'),
      cancelText: t('common.cancel'),
      success: (res) => {
        // 用户点击「确认」：自动勾选并提交表单
        if (res.confirm) {
          agreed.value = true
          submitForm()
        }
        // 用户点击「取消」：关闭弹窗，不提交
      }
    })
    return
  }

  // 3. 已勾选，直接提交
  submitForm()
}

async function submitForm() {
  submitting.value = true
  try {
    await registerUser({
      username: form.username,
      password: form.password,
      email: form.email,
      code: form.code
    })
    uni.showToast({ title: t('auth.registerSuccess'), icon: 'success' })
    // 注册成功后推进新手引导（离开注册卡片步骤，避免回登录页时残留引导）
    guideStore.nextStep()
    // 注册成功后跳转登录页（带 mode=normal 直接展示账号密码登录卡片）
    setTimeout(() => {
      uni.redirectTo({ url: '/pages/user/login?mode=normal' })
    }, 1500)
  } catch (e) {
    // 验证码错误时统一提示"请输入正确验证码"
    const msg = /验证码/.test(e.message) ? t('auth.codeIncorrectHint') : e.message
    uni.showToast({ title: msg, icon: 'none' })
  } finally {
    submitting.value = false
  }
}

function goLogin() {
  // 推进新手引导：用户从注册页返回登录页前，先离开「注册账号」步骤，
  // 避免回登录页时 onPageEnter 判定为上一步而回退到「立即注册」引导重复出现
  if (guideStore.isActive) {
    const step = guideStore.currentStepData
    if (step && step.page === 'register' && step.target === 'register-card') {
      guideStore.nextStep()
    }
  }
  // 带 mode=normal 直接展示账号密码登录卡片
  uni.navigateTo({ url: '/pages/user/login?mode=normal' })
}
</script>

<style lang="scss">
/* ==========================================================================
 * 响应式单位说明（px → rpx 转换）
 * --------------------------------------------------------------------------
 * 基准：375px 设计稿，1px = 2rpx（uni-app 标准 750rpx = 屏宽）
 * 转 rpx：width/height/padding/margin/gap/font-size/line-height/border-radius/定位偏移
 * 保留 px：1px 边框、box-shadow 偏移/模糊、9999px、百分比、vh、z-index
 * 平板/折叠屏断点：≥768px 锁定关键尺寸为 px，避免 rpx 过度放大
 * ========================================================================== */
.register-page {
  min-height: 100vh;
  background-color: var(--page-bg-color);
  position: relative;
  box-sizing: border-box;
}

.register-page__canvas {
  /* padding-top 105px：通知按钮 top约50px + 高40px = 底部约90px，留 15px 间隙避免与卡片重叠 */
  padding: 210rpx 48rpx 72rpx;
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  min-height: 100vh;
}

/* ===== 白色卡片容器 ===== */
.register-page__card {
  width: 684rpx;
  padding: 48rpx;
  box-sizing: border-box;
  background: var(--color-card-bg);
  border-radius: 48rpx;
  display: flex;
  flex-direction: column;
  gap: 48rpx;
}

/* ===== 标题区 ===== */
.register-page__header {
  display: flex;
  flex-direction: column;
  gap: 16rpx;
  align-items: center;
}

.register-page__title {
  color: var(--color-text-primary);
  font-size: 64rpx;
  line-height: 72rpx;
  font-weight: $font-weight-strong;
  text-align: center;
}

.register-page__subtitle {
  color: var(--color-text-secondary);
  font-size: 32rpx;
  line-height: 48rpx;
  font-weight: 400;
  text-align: center;
}

/* ===== 注册表单 ===== */
.register-page__form {
  display: flex;
  flex-direction: column;
  gap: 32rpx;
}

.register-page__field {
  display: flex;
  flex-direction: column;
  gap: 16rpx;
}

.register-page__label {
  color: var(--color-text-primary);
  font-size: 28rpx;
  line-height: 40rpx;
  font-weight: 400;
}

.register-page__input {
  height: 98rpx;
  padding: 28rpx 24rpx 24rpx;
  box-sizing: border-box;
  background: var(--color-card-bg);
  border-radius: 24rpx;
  box-shadow: inset 0 0 0 1px var(--color-border-input);
  color: var(--color-text-primary);
  font-size: 32rpx;
  line-height: 42rpx;
}

.register-page__placeholder {
  color: var(--color-text-secondary);
  font-size: 32rpx;
}

/* 密码行：统一边框容器，内含输入框与眼睛图标（用 border 而非 box-shadow，避免原生 input 白色背景覆盖 inset shadow） */
.register-page__password-row {
  position: relative;
  display: flex;
  align-items: stretch;
  border: 1px solid var(--color-border-input);
  border-radius: 24rpx;
  background: var(--color-card-bg);
}

.register-page__password-row:focus-within {
  border-color: var(--color-text-secondary);
}

.register-page__password-row--error {
  border-color: var(--color-form-error);
}

.register-page__input--password {
  flex: 1;
  border: none;
  box-shadow: none;
  background-color: transparent;
  border-radius: 24rpx 0 0 24rpx;
  padding-right: 24rpx;
}

.register-page__eye {
  flex: none;
  position: relative;
  z-index: 2;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0 24rpx;
  border-radius: 0 24rpx 24rpx 0;
}

/* 输入框错误态：红色边框（覆盖默认 var(--color-border-input)） */
.register-page__input--error {
  box-shadow: inset 0 0 0 1px var(--color-form-error);
}

/* 错误提示文字 */
.register-page__error-text {
  color: var(--color-form-error);
  font-size: 24rpx;
  line-height: 32rpx;
}

/* 字符限制提示文字 */
.register-page__limit-text {
  color: var(--color-warning);
  font-size: 24rpx;
  line-height: 32rpx;
  margin-top: 8rpx;
}

/* ===== 验证码行 ===== */
.register-page__code-row {
  display: flex;
  flex-direction: row;
  gap: 16rpx;
}

.register-page__code-input {
  flex: 1;
  height: 98rpx;
  padding: 28rpx 24rpx 24rpx;
  box-sizing: border-box;
  background: var(--color-card-bg);
  border-radius: 24rpx;
  box-shadow: inset 0 0 0 1px var(--color-border-input);
  color: var(--color-text-primary);
  font-size: 32rpx;
  line-height: 42rpx;
}

/* 验证码输入框错误态：红色边框 */
.register-page__code-input--error {
  box-shadow: inset 0 0 0 1px var(--color-form-error);
}

.register-page__code-btn {
  width: 192rpx;
  height: 98rpx;
  padding: 27rpx 24rpx 29rpx;
  box-sizing: border-box;
  border-radius: 24rpx;
  box-shadow: inset 0 0 0 1px var(--color-border-input);
  display: flex;
  justify-content: center;
  align-items: center;
  flex-shrink: 0;
}

.register-page__code-btn--disabled {
  opacity: 0.6;
}

.register-page__code-btn-text {
  color: var(--color-text-primary);
  font-size: 28rpx;
  line-height: 40rpx;
  font-weight: 400;
}

/* ===== 协议勾选 ===== */
.register-page__agree {
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 16rpx;
  padding-bottom: 16rpx;
}

/* #ifdef MP-WEIXIN */
/* 小程序端协议文案为《用户隐私保护指引》（长于原协议名），允许换行避免窄屏/英文裁切 */
.register-page__agree {
  flex-wrap: wrap;
  row-gap: 4rpx;
}
/* #endif */

.register-page__checkbox {
  width: 32rpx;
  height: 32rpx;
  border-radius: 8rpx;
  background: var(--color-card-bg);
  box-shadow: inset 0 0 0 1px var(--color-border-input);
  display: flex;
  justify-content: center;
  align-items: center;
  box-sizing: border-box;
  flex-shrink: 0;
}

.register-page__checkbox--checked {
  background: var(--color-brand);
  box-shadow: inset 0 0 0 1px var(--color-brand);
}

/* 选中态对勾（CSS 绘制） */
.register-page__checkmark {
  width: 10rpx;
  height: 16rpx;
  border-right: 1.5px solid var(--color-text-inverse);
  border-bottom: 1.5px solid var(--color-text-inverse);
  transform: rotate(45deg) translate(-1px, -1px);
}

.register-page__agree-text {
  color: var(--color-text-secondary);
  font-size: 24rpx;
  line-height: 32rpx;
  font-weight: 400;
}

/* 《隐私政策》可点击链接：与同行文本样式一致，点击触发跳转 */
.register-page__agree-link {
  color: var(--color-text-secondary);
  font-size: 24rpx;
  line-height: 32rpx;
  font-weight: 400;
}

/* ===== 注册按钮 ===== */
.register-page__submit {
  height: 96rpx;
  padding: 24rpx 0;
  box-sizing: border-box;
  background: var(--color-brand-bg);
  border-radius: 48rpx;
  display: flex;
  justify-content: center;
  align-items: center;
}

.register-page__submit-text {
  color: var(--color-text-primary);
  font-size: 32rpx;
  line-height: 48rpx;
  font-weight: $font-weight-strong;
}

/* ===== 底部登录链接 ===== */
.register-page__footer {
  margin-top: 48rpx;
  display: flex;
  justify-content: center;
}

.register-page__footer-text {
  color: var(--color-text-secondary);
  font-size: 32rpx;
  line-height: 48rpx;
  font-weight: 400;
}

.register-page__footer-link {
  color: var(--color-brand);
  font-size: 32rpx;
  line-height: 48rpx;
  font-weight: $font-weight-strong;
}

/* ===== 平板/折叠屏断点（≥768px）=====
 * 在宽屏设备上 rpx 会过度放大，需将关键尺寸锁定为 px
 * 规则：将本页面主要容器的宽度、卡片宽度、按钮尺寸锁定为设计稿原 px 值
 */
@media screen and (min-width: 768px) {
  /* 画布 padding */
  .register-page__canvas {
    padding: 105px 24px 36px;
  }

  /* 白色卡片容器 */
  .register-page__card {
    width: 342px;
    padding: 24px;
    border-radius: 24px;
    gap: 24px;
  }

  /* 标题区 */
  .register-page__header {
    gap: 8px;
  }

  .register-page__title {
    font-size: 32px;
    line-height: 36px;
  }

  .register-page__subtitle {
    font-size: 16px;
    line-height: 24px;
  }

  /* 表单 */
  .register-page__form {
    gap: 16px;
  }

  .register-page__field {
    gap: 8px;
  }

  .register-page__label {
    font-size: 14px;
    line-height: 20px;
  }

  /* 输入框 */
  .register-page__input {
    height: 49px;
    padding: 14px 12px 12px;
    border-radius: 12px;
    font-size: 16px;
    line-height: 21px;
  }

  .register-page__placeholder {
    font-size: 16px;
  }

  /* 密码行 */
  .register-page__input--password {
    padding-right: 12px;
  }

  .register-page__eye {
    padding: 0 12px;
  }

  .register-page__error-text {
    font-size: 12px;
    line-height: 16px;
  }

  .register-page__limit-text {
    font-size: 12px;
    line-height: 16px;
    margin-top: 4px;
  }

  /* 验证码行 */
  .register-page__code-row {
    gap: 8px;
  }

  .register-page__code-input {
    height: 49px;
    padding: 14px 12px 12px;
    border-radius: 12px;
    font-size: 16px;
    line-height: 21px;
  }

  .register-page__code-btn {
    width: 96px;
    height: 49px;
    padding: 13.5px 12px 14.5px;
    border-radius: 12px;
  }

  .register-page__code-btn-text {
    font-size: 14px;
    line-height: 20px;
  }

  /* 协议勾选 */
  .register-page__agree {
    gap: 8px;
    padding-bottom: 8px;
  }

  .register-page__checkbox {
    width: 16px;
    height: 16px;
    border-radius: 4px;
  }

  /* 对勾 */
  .register-page__checkmark {
    width: 5px;
    height: 8px;
  }

  .register-page__agree-text {
    font-size: 12px;
    line-height: 16px;
  }

  .register-page__agree-link {
    font-size: 12px;
    line-height: 16px;
  }

  /* 注册按钮 */
  .register-page__submit {
    height: 48px;
    padding: 12px 0;
    border-radius: 24px;
  }

  .register-page__submit-text {
    font-size: 16px;
    line-height: 24px;
  }

  /* 底部登录链接 */
  .register-page__footer {
    margin-top: 24px;
  }

  .register-page__footer-text {
    font-size: 16px;
    line-height: 24px;
  }

  .register-page__footer-link {
    font-size: 16px;
    line-height: 24px;
  }
}

/* ===== H5 端：子页无返回箭头，顶部留白收紧（其他端仍为返回按钮避让留白）===== */
/* #ifdef H5 */
.register-page__canvas {
  padding-top: 64rpx;
}
@media screen and (min-width: 768px) {
  .register-page__canvas {
    padding-top: 32px;
  }
}
/* #endif */
</style>
