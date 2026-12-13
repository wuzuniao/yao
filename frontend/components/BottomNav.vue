<template>
  <view class="bottom-nav">
    <view
      class="bottom-nav__item guide-target-home-tab"
      :class="{ 'bottom-nav__item--active': active === 'home' }"
      @click="handleClick('home')"
    >
      <view class="bottom-nav__icon bottom-nav__icon--home" />
      <text class="bottom-nav__text" :class="{ 'bottom-nav__text--active': active === 'home' }">{{ $t('nav.home') }}</text>
    </view>

    <view 
      class="bottom-nav__item" 
      :class="{ 'bottom-nav__item--active': active === 'record' }"
      @click="handleClick('record')"
    >
      <view class="bottom-nav__icon bottom-nav__icon--record" />
      <text class="bottom-nav__text" :class="{ 'bottom-nav__text--active': active === 'record' }">{{ $t('nav.record') }}</text>
    </view>

    <view
      class="bottom-nav__item guide-target-settings-tab"
      :class="{ 'bottom-nav__item--active': active === 'settings' }"
      @click="handleClick('settings')"
    >
      <view class="bottom-nav__icon bottom-nav__icon--settings" />
      <text class="bottom-nav__text" :class="{ 'bottom-nav__text--active': active === 'settings' }">{{ $t('nav.settings') }}</text>
    </view>
  </view>
</template>

<script setup>
import { useGuideTarget } from '../composables/useGuideTarget'

// 图标为内联 SVG 矢量图（见样式区 mask-image），无位图资源；
// 颜色由 --color-text-secondary / --color-brand-darker 语义令牌驱动，随主题自动适配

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

/* 图标为内联 SVG 矢量图：mask 仅取形状，实际颜色由 background-color 语义令牌决定，
 * 随主题自动换色且任意分辨率清晰；base64 内的 black 仅作遮罩不参与显示 */
.bottom-nav__icon {
  display: block;
  background-color: var(--color-text-secondary);
  -webkit-mask-repeat: no-repeat;
  mask-repeat: no-repeat;
  -webkit-mask-position: center;
  mask-position: center;
  -webkit-mask-size: contain;
  mask-size: contain;
}

.bottom-nav__item--active .bottom-nav__icon {
  background-color: var(--color-brand-darker);
}

.bottom-nav__icon--home {
  width: 32rpx;
  height: 36rpx;
  -webkit-mask-image: url('data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIxNiIgaGVpZ2h0PSIxOCIgdmlld0JveD0iMCAwIDE2IDE4Ij48cGF0aCBkPSJNOCAxLjUgMSA3LjVWMTdoNU0xMCAxN2g1VjcuNUw4IDEuNSIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJibGFjayIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0ic3F1YXJlIiBzdHJva2UtbGluZWpvaW49InJvdW5kIi8+PHBhdGggZD0iTTYgMTd2LTZoNHY2IiBmaWxsPSJub25lIiBzdHJva2U9ImJsYWNrIiBzdHJva2Utd2lkdGg9IjIiIHN0cm9rZS1saW5lY2FwPSJzcXVhcmUiIHN0cm9rZS1saW5lam9pbj0icm91bmQiLz48L3N2Zz4=');
  mask-image: url('data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIxNiIgaGVpZ2h0PSIxOCIgdmlld0JveD0iMCAwIDE2IDE4Ij48cGF0aCBkPSJNOCAxLjUgMSA3LjVWMTdoNU0xMCAxN2g1VjcuNUw4IDEuNSIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJibGFjayIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0ic3F1YXJlIiBzdHJva2UtbGluZWpvaW49InJvdW5kIi8+PHBhdGggZD0iTTYgMTd2LTZoNHY2IiBmaWxsPSJub25lIiBzdHJva2U9ImJsYWNrIiBzdHJva2Utd2lkdGg9IjIiIHN0cm9rZS1saW5lY2FwPSJzcXVhcmUiIHN0cm9rZS1saW5lam9pbj0icm91bmQiLz48L3N2Zz4=');
}

.bottom-nav__icon--record {
  width: 36rpx;
  height: 40rpx;
  -webkit-mask-image: url('data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIxOCIgaGVpZ2h0PSIyMCIgdmlld0JveD0iMCAwIDE4IDIwIj48cmVjdCB4PSIxIiB5PSIyIiB3aWR0aD0iMTYiIGhlaWdodD0iMTciIHJ4PSIxIiBmaWxsPSJub25lIiBzdHJva2U9ImJsYWNrIiBzdHJva2Utd2lkdGg9IjIiLz48cGF0aCBkPSJNNCAwdjNNMTQgMHYzTTEgNi41aDE2IiBmaWxsPSJub25lIiBzdHJva2U9ImJsYWNrIiBzdHJva2Utd2lkdGg9IjIiLz48L3N2Zz4=');
  mask-image: url('data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIxOCIgaGVpZ2h0PSIyMCIgdmlld0JveD0iMCAwIDE4IDIwIj48cmVjdCB4PSIxIiB5PSIyIiB3aWR0aD0iMTYiIGhlaWdodD0iMTciIHJ4PSIxIiBmaWxsPSJub25lIiBzdHJva2U9ImJsYWNrIiBzdHJva2Utd2lkdGg9IjIiLz48cGF0aCBkPSJNNCAwdjNNMTQgMHYzTTEgNi41aDE2IiBmaWxsPSJub25lIiBzdHJva2U9ImJsYWNrIiBzdHJva2Utd2lkdGg9IjIiLz48L3N2Zz4=');
}

/* 设置 tab 文案为「我的」，图标为人形轮廓（参考 jin 项目 mine.svg） */
.bottom-nav__icon--settings {
  width: 42rpx;
  height: 42rpx;
  -webkit-mask-image: url('data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIxNiIgaGVpZ2h0PSIxNiIgdmlld0JveD0iMCAwIDE2IDE2IiBmaWxsPSJub25lIj48Y2lyY2xlIGN4PSI4IiBjeT0iNC45IiByPSIyLjg2NyIgc3Ryb2tlPSJibGFjayIgc3Ryb2tlLXdpZHRoPSIxLjMzMyIvPjxwYXRoIGQ9Ik0yLjY2NyAxNC41VjEyLjlDMi42NjcgMTAuOTcgNC4yMzcgOS40IDYuMTY3IDkuNEg5LjgzM0MxMS43NjMgOS40IDEzLjMzMyAxMC45NyAxMy4zMzMgMTIuOVYxNC41IiBzdHJva2U9ImJsYWNrIiBzdHJva2Utd2lkdGg9IjEuMzMzIiBzdHJva2UtbGluZWNhcD0icm91bmQiLz48L3N2Zz4=');
  mask-image: url('data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIxNiIgaGVpZ2h0PSIxNiIgdmlld0JveD0iMCAwIDE2IDE2IiBmaWxsPSJub25lIj48Y2lyY2xlIGN4PSI4IiBjeT0iNC45IiByPSIyLjg2NyIgc3Ryb2tlPSJibGFjayIgc3Ryb2tlLXdpZHRoPSIxLjMzMyIvPjxwYXRoIGQ9Ik0yLjY2NyAxNC41VjEyLjlDMi42NjcgMTAuOTcgNC4yMzcgOS40IDYuMTY3IDkuNEg5LjgzM0MxMS43NjMgOS40IDEzLjMzMyAxMC45NyAxMy4zMzMgMTIuOVYxNC41IiBzdHJva2U9ImJsYWNrIiBzdHJva2Utd2lkdGg9IjEuMzMzIiBzdHJva2UtbGluZWNhcD0icm91bmQiLz48L3N2Zz4=');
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
  color: var(--color-brand-darker);
  font-weight: $font-weight-strong;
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
    height: 21px;
  }
  .bottom-nav__text {
    font-size: 14px;
    line-height: 20px;
  }
}
</style>
