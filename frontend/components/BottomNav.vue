<template>
  <view class="bottom-nav">
    <view
      class="bottom-nav__item guide-target-home-tab"
      :class="{ 'bottom-nav__item--active': active === 'home' }"
      @click="handleClick('home')"
    >
      <image 
        class="bottom-nav__icon bottom-nav__icon--home" 
        :src="active === 'home' ? homeActive : homeInactive"
        mode="aspectFit"
      />
      <text class="bottom-nav__text" :class="{ 'bottom-nav__text--active': active === 'home' }">{{ $t('nav.home') }}</text>
    </view>

    <view 
      class="bottom-nav__item" 
      :class="{ 'bottom-nav__item--active': active === 'record' }"
      @click="handleClick('record')"
    >
      <image 
        class="bottom-nav__icon bottom-nav__icon--record" 
        :src="active === 'record' ? recordActive : recordInactive"
        mode="aspectFit"
      />
      <text class="bottom-nav__text" :class="{ 'bottom-nav__text--active': active === 'record' }">{{ $t('nav.record') }}</text>
    </view>

    <view
      class="bottom-nav__item guide-target-settings-tab"
      :class="{ 'bottom-nav__item--active': active === 'settings' }"
      @click="handleClick('settings')"
    >
      <image
        class="bottom-nav__icon bottom-nav__icon--settings"
        :src="active === 'settings' ? settingsActive : settingsInactive"
        mode="aspectFit"
      />
      <text class="bottom-nav__text" :class="{ 'bottom-nav__text--active': active === 'settings' }">{{ $t('nav.settings') }}</text>
    </view>
  </view>
</template>

<script setup>
import homeActiveIcon from '../assets/images/dh_shouye_1.png'
import homeInactiveIcon from '../assets/images/dh_shouye_0.png'
import recordActiveIcon from '../assets/images/dh_jilu_1.png'
import recordInactiveIcon from '../assets/images/dh_jilu_0.png'
import settingsActiveIcon from '../assets/images/dh_shezhi_1.png'
import settingsInactiveIcon from '../assets/images/dh_shezhi_0.png'
import { useGuideTarget } from '../composables/useGuideTarget'
import { useThemeIcon } from '../composables/useThemeIcon'

// 图标按当前主题换色（green 用原图，其余主题用 static/theme-icons 产物）
const homeActive = useThemeIcon('dh_shouye_1.png', homeActiveIcon)
const homeInactive = useThemeIcon('dh_shouye_0.png', homeInactiveIcon)
const recordActive = useThemeIcon('dh_jilu_1.png', recordActiveIcon)
const recordInactive = useThemeIcon('dh_jilu_0.png', recordInactiveIcon)
const settingsActive = useThemeIcon('dh_shezhi_1.png', settingsActiveIcon)
const settingsInactive = useThemeIcon('dh_shezhi_0.png', settingsInactiveIcon)

useGuideTarget('home-tab', '.guide-target-home-tab')
useGuideTarget('settings-tab', '.guide-target-settings-tab')

const props = defineProps({
  active: {
    type: String,
    default: 'home',
    validator: (value) => ['home', 'record', 'settings'].includes(value)
  }
})

// 模内紧耦：导航逻辑封装在组件内部，页面无需重复实现
function handleClick(type) {
  // 点击当前已激活的导航项时不重复跳转，避免页面重载
  if (type === props.active) return
  if (type === 'home') {
    uni.reLaunch({ url: '/pages/index/index' })
  } else if (type === 'record') {
    uni.reLaunch({ url: '/pages/index/record' })
  } else if (type === 'settings') {
    uni.reLaunch({ url: '/pages/index/settings' })
  }
}
</script>

<style lang="scss" scoped>
/* ===== 单位转换说明（px → rpx）=====
 * 设计稿基准 375px 宽，1px = 2rpx（uni-app 标准 750rpx = 屏宽）
 * 已转换属性：width/height/padding/margin/gap/font-size/line-height/top/bottom 等
 * 保留 px 的情况：1px 物理边框、box-shadow 偏移与模糊半径、9999px 胶囊圆角、百分比、translate 百分比、z-index
 */
.bottom-nav {
  /* position: fixed 相对视口定位，不随页面内容滚动，始终固定在可视区域底部 */
  position: fixed;
  left: 50%;
  bottom: 30rpx;
  transform: translateX(-50%);
  /* 宽度随内容收缩（不固定宽度），避免三项之间出现大段空白 */
  max-width: 702rpx;
  height: 104rpx;
  padding: 12rpx 14rpx;
  box-sizing: border-box;
  border-radius: 9999px;
  background: var(--color-card-bg);
  box-shadow: var(--shadow-popup);
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10rpx;
  z-index: 100;
}

.bottom-nav__item {
  /* 最小宽度兜底，避免可用宽度不足时文字被压缩成竖排 */
  min-width: 168rpx;
  height: 80rpx;
  padding: 0 24rpx;
  box-sizing: border-box;
  border-radius: 9999px;
  display: flex;
  flex-direction: row;
  align-items: center;
  justify-content: center;
  gap: 10rpx;
}

.bottom-nav__item--active {
  background: var(--color-brand-bg);
}

.bottom-nav__icon {
  display: block;
}

.bottom-nav__icon--home {
  width: 32rpx;
  height: 36rpx;
}

.bottom-nav__icon--record {
  width: 36rpx;
  height: 40rpx;
}

.bottom-nav__icon--settings {
  width: 42rpx;
  height: 48rpx;
}

.bottom-nav__text {
  color: var(--color-text-secondary);
  font-size: 28rpx;
  line-height: 40rpx;
  font-weight: 400;
  /* 禁止换行，保证图标右侧单行显示 */
  white-space: nowrap;
}

.bottom-nav__text--active {
  color: var(--color-brand);
}

/* ===== 平板/折叠屏断点（≥768px）=====
 * 在宽屏设备上 rpx 会过度放大，需将关键尺寸锁定为原 px 值
 */
@media screen and (min-width: 768px) {
  .bottom-nav {
    bottom: 15px;
    max-width: 351px;
    height: 52px;
    padding: 6px 7px;
    gap: 5px;
  }
  .bottom-nav__item {
    min-width: 84px;
    height: 40px;
    padding: 0 12px;
    gap: 5px;
  }
  .bottom-nav__icon--home {
    width: 16px;
    height: 18px;
  }
  .bottom-nav__icon--record {
    width: 18px;
    height: 20px;
  }
  .bottom-nav__icon--settings {
    width: 21px;
    height: 24px;
  }
  .bottom-nav__text {
    font-size: 14px;
    line-height: 20px;
  }
}
</style>
