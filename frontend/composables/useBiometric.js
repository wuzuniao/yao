// #ifdef APP
/**
 * 生物识别（指纹）登录 composable（仅 App 端，含 Android / iOS / HarmonyOS）
 * --------------------------------------------------------------------------
 * 平台宏用 APP 而非 APP-PLUS：APP-PLUS 不含鸿蒙，用它会导致鸿蒙端整个模块被剔除。
 *
 * 凭证安全分档（与 jin 项目一致，Android/鸿蒙为真加密，iOS 维持明文现状）：
 * - Android：凭证经 wz-biometric-vault 插件以 Keystore RSA 公钥加密存
 *   SharedPreferences（公钥软件加密无须授权；私钥 setUserAuthenticationRequired=true，
 *   解密须经 BiometricPrompt/FingerprintManager CryptoObject 指纹授权），明文不落任何存储。
 * - 鸿蒙：凭证经插件以 HUKS 细粒度访问控制 AES-GCM 密钥加密存沙箱文件
 *   （KEY_AUTH_PURPOSE=DECRYPT——加密无须指纹、解密须经 userAuth 指纹认证，
 *   新录指纹密钥自动失效），明文不落任何存储；需 harmony-configs 声明
 *   ohos.permission.ACCESS_BIOMETRIC。
 * - iOS：维持系统 Soter 指纹验证（authenticate）+ 凭证明文存本地沙箱
 *   （uni storage，TOKEN_KEY）——无 Keystore 等价物接入，安防强度与 jin 一致。
 *
 * 流程（对齐 jin）：
 * - 账号密码登录：auth 响应携带 biometric_token → storeBiometricToken 加密落盘
 * - 开启指纹登录（登录页提示 / 个人信息页开关）：系统指纹验证通过 →
 *   auth /biometric-issue 凭登录态重新签发 → 加密落盘 → 置位开关
 * - 关闭指纹登录：auth /biometric-revoke 撤销服务端凭证 → 清除本地凭证（开关关闭）
 * - 指纹一键登录：requestBiometricToken（指纹授权解密）→ auth /biometric-login
 *
 * 升级迁移：Android/鸿蒙旧版明文凭证（biometricToken）在首次检测到密文为空时
 * 自动加密迁移并清理明文，避免老用户升级后指纹入口消失。
 */

import {
  isVaultEncrypted,
  hasVaultToken,
  encryptAndStore,
  decryptWithBiometric,
  clearVault
} from '@/uni_modules/wz-biometric-vault'

const DEVICE_ID_KEY = 'biometricDeviceId'
/** 旧版明文凭证键：Android/鸿蒙仅用于升级迁移清理；iOS 仍作为明文存储键 */
const TOKEN_KEY = 'biometricToken'
const BIO_ENABLED_KEY = 'biometricEnabled'

/** 插件错误 message 的失效标记（指纹重录/密文损坏，凭证已清须重新账密登录），供调用方匹配判断 */
export const ERR_MSG_INVALIDATED = 'wz_biometric_vault:invalidated'
/** 插件错误 message 的空凭证标记（本地无凭证），供调用方匹配判断 */
export const ERR_MSG_EMPTY = 'wz_biometric_vault:empty'
/** 插件错误 message 的用户取消标记（系统指纹框取消/锁定） */
export const ERR_MSG_CANCEL = 'wz_biometric_vault:cancel'

/** UUID v4 格式（与 auth 后端 device_id 校验一致），用于识别并重建历史脏数据 */
const UUID_V4_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/

// 生成或读取本地设备 UUID（首次登录时生成并持久化）
function getDeviceId() {
  let id = ''
  try {
    id = uni.getStorageSync(DEVICE_ID_KEY)
  } catch (e) {
    id = ''
  }
  // 旧版本生成的 ID 可能非标准 UUID（历史拼接错误），校验失败则重新生成
  if (id && !UUID_V4_RE.test(id)) id = ''
  if (!id) {
    // 简易 UUID v4 生成（App 端 crypto.getRandomValues 可用优先）
    try {
      const cryptoObj = (typeof crypto !== 'undefined' && crypto) || (typeof globalThis !== 'undefined' && globalThis.crypto)
      if (cryptoObj && cryptoObj.getRandomValues) {
        const b = new Uint8Array(16)
        cryptoObj.getRandomValues(b)
        b[6] = (b[6] & 0x0f) | 0x40
        b[8] = (b[8] & 0x3f) | 0x80
        const h = (n) => b[n].toString(16).padStart(2, '0')
        id = `${h(0)}${h(1)}${h(2)}${h(3)}-${h(4)}${h(5)}-${h(6)}${h(7)}-${h(8)}${h(9)}-${h(10)}${h(11)}${h(12)}${h(13)}${h(14)}${h(15)}`
      } else {
        id = 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, (c) => {
          const r = (Math.random() * 16) | 0
          const v = c === 'x' ? r : (r & 0x3) | 0x8
          return v.toString(16)
        })
      }
    } catch (e) {
      id = 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, (c) => {
        const r = (Math.random() * 16) | 0
        const v = c === 'x' ? r : (r & 0x3) | 0x8
        return v.toString(16)
      })
    }
    try {
      uni.setStorageSync(DEVICE_ID_KEY, id)
    } catch (e) {
      console.warn('保存设备标识失败', e)
    }
  }
  return id
}

// 读取旧版明文凭证（Android/鸿蒙迁移清理用；iOS 明文凭证本身）
function readLegacyPlainToken() {
  try {
    return uni.getStorageSync(TOKEN_KEY) || ''
  } catch (e) {
    return ''
  }
}

export function useBiometric() {
  // 检测设备是否支持并已录入指纹
  function isAvailable() {
    return new Promise((resolve) => {
      uni.checkIsSupportSoterAuthentication({
        success: (res) => {
          const ok = (res.supportMode || []).includes('fingerPrint')
          if (!ok) return resolve(false)
          uni.checkIsSoterEnrolledInDevice({
            checkAuthMode: 'fingerPrint',
            success: (r) => resolve(!!r.isEnrolled),
            fail: () => resolve(false)
          })
        },
        fail: () => resolve(false)
      })
    })
  }

  /**
   * 发起系统级指纹验证（App 全端），用于无需取回凭证的本地验证场景
   * （个人信息页开启指纹登录开关 / 登录成功后提示开启：验证通过后才向 auth 签发凭证）
   * 指纹登录场景不走本函数：Android 由插件 CryptoObject 指纹授权解密，
   * 鸿蒙由插件 userAuth 指纹认证解密，iOS 由 requestBiometricToken 内部调用本函数。
   * challenge（Soter 挑战因子）不传：本场景仅做本地验证，硬件签名结果无人消费；
   * 传值会被 vivo 等安卓系统指纹弹窗原样显示为一串无意义数字。
   */
  function authenticate(content) {
    return new Promise((resolve, reject) => {
      uni.startSoterAuthentication({
        requestAuthModes: ['fingerPrint'],
        authContent: content,
        success: (res) => resolve(res),
        fail: (err) => reject(err)
      })
    })
  }

  // 本地开关状态
  function isEnabled() {
    try {
      return !!uni.getStorageSync(BIO_ENABLED_KEY)
    } catch (e) {
      return false
    }
  }
  function setEnabled(v) {
    try {
      uni.setStorageSync(BIO_ENABLED_KEY, !!v)
    } catch (e) {
      console.warn('保存指纹开关状态失败', e)
    }
  }

  /**
   * 本地是否存在可用指纹凭证（登录页指纹卡片/个人信息页开关的展示与开启前提）
   * - Android/鸿蒙：密文存在即视为有凭证（可解密性待指纹授权时判定，失效时引导重新登录）
   * - iOS：本地明文凭证存在（由 JS 层 uni storage 读写）
   * - 升级迁移：Android/鸿蒙旧版明文凭证存在且密文为空时，先加密迁移再清理明文
   */
  async function hasBiometricCredential() {
    if (!isVaultEncrypted()) return !!readLegacyPlainToken()
    if (hasVaultToken()) {
      // 已迁移：顺带清理可能残留的旧版明文（上次清理失败时兜底）
      try {
        uni.removeStorageSync(TOKEN_KEY)
      } catch (e) {
        // 清理失败不影响凭证存在性判断
      }
      return true
    }
    const legacy = readLegacyPlainToken()
    if (!legacy) return false
    try {
      await encryptAndStore(legacy)
      try {
        uni.removeStorageSync(TOKEN_KEY)
      } catch (e) {
        // 明文清理失败不影响迁移结果（下次启动会再次覆盖加密）
      }
      return true
    } catch (e) {
      console.warn('迁移旧版指纹凭证失败', e)
      return false
    }
  }

  /**
   * 发起指纹验证并取回登录凭证（指纹登录流程唯一入口）
   * - Android：插件 decryptWithBiometric——弹系统生物认证框（CryptoObject 绑定解密密钥），
   *   指纹通过才解密返回；reject 的 message 含 ERR_MSG_INVALIDATED 表示凭证已失效
   *   （指纹重录/密文损坏，密文已清），调用方引导重新账密登录
   * - 鸿蒙：插件 decryptWithBiometric——解密会话挑战值经 userAuth 指纹认证（系统认证框），
   *   认证通过才 finishSession 解密返回；错误前缀语义与 Android 一致
   * - iOS：先系统 Soter 指纹验证，通过后读本地明文凭证
   */
  async function requestBiometricToken(title) {
    if (!isVaultEncrypted()) {
      await authenticate(title)
      const token = readLegacyPlainToken()
      if (!token) throw new Error(ERR_MSG_EMPTY)
      return token
    }
    return decryptWithBiometric(title)
  }

  /**
   * 存储后端下发的 biometric_token（登录成功响应 / 开启开关签发后调用）
   * - Android/鸿蒙：加密存储（明文不落存储），成功后清理旧版明文残留；失败抛错由调用方提示
   * - iOS：明文存本地沙箱（与 jin 一致）
   */
  async function storeBiometricToken(token) {
    if (!token) return
    if (!isVaultEncrypted()) {
      uni.setStorageSync(TOKEN_KEY, token)
      return
    }
    // 服务端签发新凭证时已作废旧凭证：落盘前先清除旧密文与旧版明文，
    // 确保加密失败时不残留可解出已失效凭证的密文
    clearVault()
    try {
      uni.removeStorageSync(TOKEN_KEY)
    } catch (e) {
      // 旧版明文清理失败不影响加密存储主流程
    }
    await encryptAndStore(token)
  }

  /**
   * 清除本地指纹凭证（关闭指纹登录/撤销凭证时调用）
   * - Android/鸿蒙：清插件密文 + 旧版明文残留
   * - iOS：清明文凭证
   */
  function clearBiometricToken() {
    if (!isVaultEncrypted()) {
      try {
        uni.removeStorageSync(TOKEN_KEY)
      } catch (e) {
        console.warn('清除生物识别凭证失败', e)
      }
      return
    }
    clearVault()
    try {
      uni.removeStorageSync(TOKEN_KEY)
    } catch (e) {
      console.warn('清除生物识别凭证失败', e)
    }
  }

  return {
    getDeviceId,
    isAvailable,
    authenticate,
    isEnabled,
    setEnabled,
    hasBiometricCredential,
    requestBiometricToken,
    storeBiometricToken,
    clearBiometricToken
  }
}
// #endif
