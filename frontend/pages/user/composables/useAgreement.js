/**
 * useAgreement —— 服务协议 / 隐私政策查看入口（登录 / 注册页共用）
 * --------------------------------------------------------------------------
 * 置于分包 pages/user 内（仅被本分包 login/register 使用），避免产物落入主包
 * 触发微信开发者工具「主包内不应存在主包未使用的 JS 文件」代码质量告警
 * （同 pages/user/api/announcement.js 的迁移先例）。
 *
 * 各端查看方式（均不复制链接到剪贴板）：
 * - 微信小程序端：不展示《服务协议》，隐私入口改为小程序后台配置的
 *   《用户隐私保护指引》，经 wx.openPrivacyContract 直接打开（基础库 2.32.3+），
 *   失败时 toast 引导用户在右上角菜单查看
 * - App / H5 端：跳转站内协议页（agreement / privacy），点击后直接阅读全文
 *
 * 官方文档：
 * - wx.openPrivacyContract：
 *   https://developers.weixin.qq.com/miniprogram/dev/api/open-api/privacy/wx.openPrivacyContract.html
 *
 * 使用示例：
 *   import { openAgreement, openPrivacy } from './composables/useAgreement'
 *   openAgreement()  // 小程序端为空操作（模板不渲染该入口）
 *   openPrivacy()    // 小程序端打开隐私保护指引，其他端跳转站内隐私政策页
 */
import { t } from '../../../locale'

// 站内协议页路径（App / H5 端消费；小程序端不展示外部协议，故不跳转）
const AGREEMENT_PAGE = '/pages/user/agreement'
const PRIVACY_PAGE = '/pages/user/privacy'

/** 查看服务协议（小程序端模板不渲染该入口，仅 App/H5 端调用） */
export function openAgreement() {
  // #ifndef MP-WEIXIN
  navigate(AGREEMENT_PAGE)
  // #endif
}

/** 查看隐私政策：小程序端打开《用户隐私保护指引》，App/H5 端跳转站内隐私政策页 */
export function openPrivacy() {
  // #ifdef MP-WEIXIN
  if (typeof wx.openPrivacyContract === 'function') {
    wx.openPrivacyContract({
      fail: () => {
        uni.showToast({ title: t('auth.privacyContractFail'), icon: 'none' })
      }
    })
  } else {
    // 低版本基础库无此接口：toast 引导从右上角菜单查看
    uni.showToast({ title: t('auth.privacyContractFail'), icon: 'none' })
  }
  // #endif
  // #ifndef MP-WEIXIN
  navigate(PRIVACY_PAGE)
  // #endif
}

/** 站内页面跳转，失败时统一提示 */
function navigate(url) {
  uni.navigateTo({
    url,
    fail: () => {
      uni.showToast({ title: t('common.navigateFailed'), icon: 'none' })
    }
  })
}
