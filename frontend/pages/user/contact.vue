<template>
  <view :data-theme="themeKey" class="contact-page">
    <!-- 顶部返回按钮（次级页面统一返回组件） -->
    <BackButton />

    <view class="contact-page__canvas">
      <!-- 页面标题区（复用 PageHeader 组件，结构与 plan/notification 等页面保持一致） -->
      <PageHeader :title="$t('contact.title')" :desc="$t('contact.desc')" />

      <!-- 白色卡片：联系方式列表 -->
      <view class="contact-page__card">
        <view class="contact-page__list">
          <!-- 客服邮箱 -->
          <view class="contact-page__item">
            <view class="contact-page__item-info">
              <text class="contact-page__item-label">{{ $t('contact.email') }}</text>
              <text class="contact-page__item-value">xpg@wuzuniao.com</text>
            </view>
          </view>

          <!-- 微信公众号 -->
          <view class="contact-page__item">
            <view class="contact-page__item-info">
              <text class="contact-page__item-label">{{ $t('contact.wechatOfficial') }}</text>
              <text class="contact-page__item-value">{{ $t('contact.wechatName') }}</text>
              <view class="contact-page__qr-wrap">
                <view class="contact-page__qr-bg">
                  <image class="contact-page__qr-img" :src="wxQrSrc" mode="aspectFit" />
                </view>
              </view>
            </view>
          </view>

          <!-- QQ群 -->
          <view class="contact-page__item">
            <view class="contact-page__item-info">
              <text class="contact-page__item-label">{{ $t('contact.qqGroup') }}</text>
              <text class="contact-page__item-value">278634838</text>
              <view class="contact-page__qr-wrap">
                <view class="contact-page__qr-bg">
                  <image class="contact-page__qr-img" :src="qqQrSrc" mode="aspectFit" />
                </view>
              </view>
            </view>
          </view>
        </view>
      </view>
    </view>
  </view>
</template>

<script setup>
/**
 * 联系我们页（contact.vue）
 * --------------------------------------------------------------------------
 * 功能：展示官方联系方式
 *  - 客服邮箱：xpg@wuzuniao.com
 *  - 微信公众号：无足鸟ICT（含二维码图片）
 *  - QQ群：278634838（含二维码图片）
 * 纯展示页面，无交互逻辑
 */
import { computed } from 'vue'
import BackButton from '../../components/BackButton.vue'
import PageHeader from '../../components/PageHeader.vue'
import { useThemeStore } from '../../store/modules/theme'
import wxIcon from '../../assets/images/ewm_wx.png'
import wxIconDark from '../../assets/images/ewm_wx_s.png'
import qqIcon from '../../assets/images/ewm_qq.png'
import qqIconDark from '../../assets/images/ewm_qq_s.png'
import { useShare } from '../../composables/useShare'
import { t } from '../../locale'

// 二维码底色随主题明暗切换：卡片为深色的主题（lavender/crimson/gold）用 _s 白底黑码，
// 在深色卡片上以亮块浮起保证可扫；其余主题（含 ink，卡片纯白且操作图标为墨黑主色）
// 用黑底白码，与浅色卡片形成强对比。响应式跟随 themeStore，切主题即时换图
const DARK_THEMES = ['lavender', 'crimson', 'gold']
const themeStore = useThemeStore()
const isDarkTheme = computed(() => DARK_THEMES.includes(themeStore.current))
const wxQrSrc = computed(() => (isDarkTheme.value ? wxIconDark : wxIcon))
const qqQrSrc = computed(() => (isDarkTheme.value ? qqIconDark : qqIcon))

useShare({ title: t('share.contact') })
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
.contact-page {
  min-height: 100vh;
  background-color: var(--page-bg-color);
  position: relative;
  box-sizing: border-box;
}

/* ===== 主内容画布（对应设计稿 Main Content Canvas）===== */
.contact-page__canvas {
  /* padding-top 100px：通知按钮 top45px + 高40px = 底部85px，留 15px 间隙避免与内容重叠 */
  padding: 210rpx 48rpx 64rpx;
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  gap: 64rpx;
  min-height: 100vh;
}

/* ===== 白色卡片（对应设计稿 Article）===== */
.contact-page__card {
  padding: 48rpx;
  box-sizing: border-box;
  background: var(--color-card-bg);
  border-radius: 48rpx;
  display: flex;
  flex-direction: column;
  justify-content: center;
}

/* ===== 联系方式列表（对应设计稿 Contact Details List）===== */
.contact-page__list {
  display: flex;
  flex-direction: column;
  gap: 48rpx;
}

/* ===== 单个联系项 ===== */
.contact-page__item {
  display: flex;
  flex-direction: row;
}

.contact-page__item-info {
  display: flex;
  flex-direction: column;
  gap: 16rpx;
}

.contact-page__item-label {
  color: var(--color-label-muted);
  font-size: 28rpx;
  line-height: 40rpx;
  font-weight: 400;
}

.contact-page__item-value {
  color: var(--color-text-primary);
  font-size: 32rpx;
  line-height: 48rpx;
  font-weight: 400;
}

/* ===== 二维码区 ===== */
.contact-page__qr-wrap {
  padding-top: 24rpx;
}

/* 尺寸保持图片自身大小（150x150，px 固定不随屏幕缩放）；
 * 小程序 image 组件不设尺寸会回落 320x240 默认值，故须显式声明与原图一致的 150px */
.contact-page__qr-bg {
  width: 150px;
  height: 150px;
  background: var(--color-separator);
  border-radius: 8px;
  display: flex;
  flex-direction: row;
  justify-content: center;
  align-items: center;
}

.contact-page__qr-img {
  width: 150px;
  height: 150px;
}

/* ===== 平板/折叠屏断点（≥768px）=====
 * 在宽屏设备上 rpx 会过度放大，需将关键尺寸锁定为 px
 */
@media screen and (min-width: 768px) {
  .contact-page__canvas {
    padding: 105px 24px 32px;
    gap: 32px;
  }
  .contact-page__card {
    padding: 24px;
    border-radius: 24px;
  }
  .contact-page__list {
    gap: 24px;
  }
  .contact-page__item-info {
    gap: 8px;
  }
  .contact-page__item-label {
    font-size: 14px;
    line-height: 20px;
  }
  .contact-page__item-value {
    font-size: 16px;
    line-height: 24px;
  }
  .contact-page__qr-wrap {
    padding-top: 12px;
  }
}

/* ===== H5 端：子页无返回箭头，顶部留白收紧（其他端仍为返回按钮避让留白）===== */
/* #ifdef H5 */
.contact-page__canvas {
  padding-top: 64rpx;
}
@media screen and (min-width: 768px) {
  .contact-page__canvas {
    padding-top: 32px;
  }
}
/* #endif */
</style>
