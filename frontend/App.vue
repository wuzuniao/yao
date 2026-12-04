<script>
	import { useUserStore } from './store/modules/user'
	import { useAppPush } from './composables/useAppPush'
	import { useTokenRefresh } from './composables/useTokenRefresh'
	import { useThemeStore } from './store/modules/theme'
	// #ifdef APP-HARMONY
	import { setScreenOrientation } from '@/uni_modules/wz-screen-orientation'
	// #endif

	// #ifdef APP-HARMONY
	// 鸿蒙端折叠屏方向适配：三折叠三屏态物理窗口约 1107×776vp（Mate XT/XTs），
	// 双屏 712×776vp、单屏 350×776vp。auto_rotation 只跟随传感器，
	// 三屏竖持时应用仍为竖屏、内容会被系统旋转 90°；
	// 用窗口长边判断形态：长边 ≥800vp 视为三屏并限定横屏（三屏竖向/横向态长边均 1107，
	// 单双屏长边均 776），单屏/双屏恢复自动旋转，跟随用户持机方向。
	let lastHarmonyOrientationMode = ''
	function syncHarmonyFoldOrientation(windowWidth, windowHeight) {
		const isTriFold = Math.max(windowWidth, windowHeight) >= 800
		const mode = isTriFold ? 'landscape' : 'auto'
		if (mode === lastHarmonyOrientationMode) return
		lastHarmonyOrientationMode = mode
		setScreenOrientation(mode)
	}
	// #endif

	// #ifdef APP-PLUS
	// Android 端折叠屏方向适配（与鸿蒙端效果对齐）：
	// 三折叠展开窗口约 1107×776vp（短边 ≥700 且长边 ≥1000）；双折叠 712×776、
	// 单屏 350×776 均不满足。仅对手机形态生效，避免平板/2in1 被强制横屏。
	// 三屏用 plus.screen.lockOrientation('landscape') 转为横屏；
	// 单屏/双屏 unlockOrientation() 恢复系统自动方向。
	// 注意：经典 uni-app 的 App 构建不识别 APP-ANDROID（那是 uni-app x 的宏），
	// 只能用 APP-PLUS，并在运行时用 platform 判断隔离 iOS。
	let lastAndroidOrientationMode = ''
	function isAndroidTriFold(windowWidth, windowHeight) {
		try {
			const deviceInfo = typeof uni.getDeviceInfo === 'function'
				? uni.getDeviceInfo()
				: uni.getSystemInfoSync()
			if (deviceInfo.deviceType && deviceInfo.deviceType !== 'phone') return false
		} catch (e) {
			// 设备类型获取失败时按手机处理，继续用窗口尺寸判断
		}
		const shortSide = Math.min(windowWidth, windowHeight)
		const longSide = Math.max(windowWidth, windowHeight)
		return shortSide >= 700 && longSide >= 1000
	}
	function syncAndroidFoldOrientation(windowWidth, windowHeight) {
		// APP-PLUS 构建同时覆盖 Android 与 iOS，折叠屏方向锁定仅在 Android 执行
		try {
			if (uni.getSystemInfoSync().platform !== 'android') return
		} catch (e) {
			return
		}
		const isTriFold = isAndroidTriFold(windowWidth, windowHeight)
		const mode = isTriFold ? 'landscape' : 'auto'
		if (mode === lastAndroidOrientationMode) return
		lastAndroidOrientationMode = mode
		try {
			if (isTriFold) {
				plus.screen.lockOrientation('landscape')
			} else {
				plus.screen.unlockOrientation()
			}
		} catch (e) {
			// plus 未就绪时保持系统默认方向
		}
	}
	// #endif

	// #ifdef APP-HARMONY || APP-PLUS
	function syncCurrentWindowOrientation() {
		try {
			const windowInfo = typeof uni.getWindowInfo === 'function'
				? uni.getWindowInfo()
				: uni.getSystemInfoSync()
			// #ifdef APP-HARMONY
			syncHarmonyFoldOrientation(windowInfo.windowWidth, windowInfo.windowHeight)
			// #endif
			// #ifdef APP-PLUS
			syncAndroidFoldOrientation(windowInfo.windowWidth, windowInfo.windowHeight)
			// #endif
		} catch (e) {
			// 获取窗口尺寸失败时保持系统默认方向
		}
	}
	function handleWindowResize(windowWidth, windowHeight) {
		// #ifdef APP-HARMONY
		syncHarmonyFoldOrientation(windowWidth, windowHeight)
		// #endif
		// #ifdef APP-PLUS
		syncAndroidFoldOrientation(windowWidth, windowHeight)
		// #endif
	}
	// #endif
	export default {
		// 在 setup 中暴露主题 store，使根节点可绑定 :data-theme 实现全站换肤
		setup() {
			const themeStore = useThemeStore()
			return { themeStore }
		},
		onLaunch: function() {
			// App 端：注册通知栏点击跳转监听并初始化友盟推送 SDK
			// 隐私合规：原生隐私弹窗（app-plus.privacy=template）会在用户同意前
			// 自动拦截三方 SDK 的设备信息采集；此处进一步将 SDK 初始化推迟到
			// 用户点击「同意」之后，避免在隐私同意前采集设备标识（Device Token）。
			// #ifdef APP
			const appPush = useAppPush()
			if (typeof uni.onAgreePrivacy === 'function') {
				// 监听隐私同意事件，同意后再初始化推送（未同意则不上报设备信息）
				uni.onAgreePrivacy(() => {
					appPush.registerPushClick()
				})
			} else {
				appPush.registerPushClick()
			}
			// #endif

			// #ifdef APP-HARMONY || APP-PLUS
			// 启动时按当前折叠形态校正方向，并监听折叠展开/合拢的窗口尺寸变化
			syncCurrentWindowOrientation()
			uni.onWindowResize((res) => {
				handleWindowResize(res.size.windowWidth, res.size.windowHeight)
			})
			// #endif
		},
		onShow: function() {
			// #ifdef APP-HARMONY || APP-PLUS
			// 首次进入/回前台时窗口已就绪，重新校正折叠形态对应方向
			syncCurrentWindowOrientation()
			// #endif
			// 应用回到前台时，若账号处于待删除状态，验证账号是否已被后端删除
			const userStore = useUserStore()
			if (userStore.userInfo && userStore.userInfo.status === 0) {
				userStore.verifyUserExists()
			}
			// 已登录态临近过期时静默续期（多端一致，不跳页）
			useTokenRefresh().tryRefresh()
		},
		onHide: function() {}
	}
</script>

<template>
	<!-- 应用根容器：挂载 data-theme 使 global.scss 的配色方案覆盖全站 CSS 变量
	     （小程序端 page 自身亦匹配 page[data-theme]，App 端由本根 view 命中 [data-theme]） -->
	<view class="app-root" :data-theme="themeStore.current">
		<!-- #ifdef APP-HARMONY -->
		<!-- 鸿蒙宽屏内容限宽容器：三屏等超宽形态下限制内容宽度并居中，
		     根容器保持全宽且承载主题背景，使限宽边界与页面背景同色、无阴影切割 -->
		<view class="app-root__inner">
			<router-view />
		</view>
		<!-- #endif -->
		<!-- #ifndef APP-HARMONY -->
		<router-view />
		<!-- #endif -->
	</view>
</template>

<style lang="scss">
/* ===== 单位转换说明（px → rpx）=====
 * 设计稿基准 375px 宽，1px = 2rpx（uni-app 标准 750rpx = 屏宽）
 * App.vue 自身无 rpx 尺寸样式，仅含鸿蒙端宽屏（≥480px）的根字号与根容器锁定；
 * 全局设计令牌在 global.scss 中定义，具体尺寸的宽屏断点锁定由各页面/组件级样式处理。
 */
/* 全局设计令牌唯一引入点。用 @use（Sass 现代语法；@import 已弃用，Dart Sass 3.0
   将移除且构建期打印 [import] 弃用警告）。@use 只能出现在样式规则之前，故置于 .app-root 前 */
@use './assets/styles/global.scss';

.app-root {
	min-height: 100vh;
	width: 100%;
	/* 承载主题背景：自身带 data-theme，故 var(--page-bg-color) 解析为当前方案色，
	   避免 App/H5 端 page 根（默认绿主题令牌）透出绿底与墨黑主题内容冲突 */
	background-color: var(--page-bg-color);
}

/* #ifdef APP-PLUS || APP-HARMONY */
/* App 端（Android / iOS / 鸿蒙）折叠屏、平板宽屏适配（H5 / 微信小程序保持原状）
 * 注意：经典 uni-app 的 App 构建不识别 APP-ANDROID（那是 uni-app x 的宏），
 * 必须用 APP-PLUS，该产物由 Android 与 iOS 共用。
 * 1) 根字号锁定：App 端 rpx 默认随屏宽等比换算（折叠屏展开约 700+vp 时元素放大约 2 倍）。
 *    宽屏下固定为 375px 设计稿基准：375 / 23.4375 = 16px，字号与控件不再放大；
 *    Android 另有 pages.json 的 rpxCalcMaxDeviceWidth 兜底运行时换算。
 * 2) 内容限宽：单屏（约 350vp）天然不超过 600px，铺满自身宽度；
 *    双屏（712vp）收窄到 600px 居中（左右各留约 56px 空白），不铺满全宽；
 *    三屏（约 1107vp）同样以 600px 上限居中，不随窗口变宽继续铺满。
 *    限宽不放进媒体查询：三屏无论窗口当前方向如何都稳定生效。
 * 3) 限宽边界：页面根与两侧 .app-root 背景同为 --page-bg-color，且不添加任何阴影，避免视觉切割。
 * 断点 480px 与 pages.json 的 rpxCalcMaxDeviceWidth 保持一致。 */
@media screen and (min-width: 480px) {
	html {
		/* 覆盖运行时按屏宽写入的内联根字号（作者样式 !important 优先于内联普通声明） */
		font-size: 16px !important;
	}
}
/* 页面根统一限宽：16 个页面根 view 均绑定 :data-theme（见 main.js themeMixin），
 * 排除 app-root 根容器后直接约束页面根宽度，不依赖页面容器是否脱离 .app-root__inner，
 * 双屏（712px）/三屏（约 1107px）稳定收窄到 600px 并居中；单屏（约 350px）天然低于该值不受影响。
 * 页面根背景色与两侧 .app-root 背景同为 --page-bg-color，且无阴影，边界不会视觉切割。 */
[data-theme]:not(.app-root) {
	width: 100%;
	max-width: 600px;
	margin: 0 auto;
}
/* 兜底：页面根未绑定 data-theme 时，由根容器内层限宽 */
.app-root__inner {
	position: relative;
	width: 100%;
	max-width: 600px;
	margin: 0 auto;
}
/* #endif */
</style>
