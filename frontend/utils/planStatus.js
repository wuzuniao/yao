/**
 * 计划打卡状态计算（首页主卡片与设置页共用）
 * --------------------------------------------------------------------------
 * 与后端 CheckinService.compute_day_windows / _last_reminder_ext_end_minutes 口径保持一致。
 * 全部为纯函数，不依赖页面状态，便于多个页面复用。
 */

// 末次提醒匹配区间跨日延伸的宽限分钟数（与后端一致）
const CROSS_DAY_GRACE_MINUTES = 30

// 日期字符串加减天数（'YYYY-MM-DD' ± n 天）
export function addDays(dateStr, days) {
  const d = new Date(dateStr + 'T00:00:00')
  d.setDate(d.getDate() + days)
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${d.getFullYear()}-${m}-${day}`
}

// 今日日期字符串（YYYY-MM-DD）
export function todayDateStr() {
  const d = new Date()
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

// 计划在某日是否为有效提醒日（日期范围内 + 频率类型命中）
// - repeat_type=0 每天：兼容历史数据仍按 repeat_weekdays 位掩码判定（新计划恒 127）
// - repeat_type=1 指定日期：日期清单命中
// - repeat_type=2 按上次打卡间隔：next_remind_date <= 当日（到期未打卡每天提醒）
export function isPlanOnDate(plan, dateStr) {
  if (plan.start_date > dateStr || plan.end_date < dateStr) return false
  const repeatType = plan.repeat_type ?? 0
  if (repeatType === 1) {
    return Array.isArray(plan.repeat_dates) && plan.repeat_dates.includes(dateStr)
  }
  if (repeatType === 2) {
    return Boolean(plan.next_remind_date) && dateStr >= plan.next_remind_date
  }
  const weekdays = plan.repeat_weekdays ?? 127
  const d = new Date(dateStr + 'T00:00:00')
  // JS getDay(): 0=周日…6=周六 → 位掩码 bit=(getDay()+6)%7（周一=0…周日=6）
  return Boolean(weekdays & (1 << ((d.getDay() + 6) % 7)))
}

// 某提醒时间点末次催办相对提醒时间的偏移分钟（count=3→+60；2→+间隔；1→0）
function lastFollowupOffsetMinutes(t) {
  const count = t.followupCount ?? 3
  if (count === 3) return 60
  if (count === 2) return t.followupIntervalMin ?? 10
  return 0
}

// 末次提醒匹配区间跨日延伸终点（相对当日 0 点分钟数，恒 >= 1440）
// 终点 = min(跨日中点, 末次催办 + 30 分钟宽限)；次日非提醒日时直接取催办+宽限
export function lastReminderExtEndMinutes(plan, dateStr, times) {
  if (times.length === 0) return 1440
  const last = times[times.length - 1]
  const followupEnd = last.minutes + lastFollowupOffsetMinutes(last) + CROSS_DAY_GRACE_MINUTES
  if (isPlanOnDate(plan, addDays(dateStr, 1))) {
    const nextFirst = times[0].minutes + 1440
    const crossMid = Math.floor((last.minutes + nextFirst) / 2)
    return Math.max(1440, Math.min(crossMid, followupEnd))
  }
  return Math.max(1440, followupEnd)
}

// 某计划某日的完整匹配窗口
// - intervals：各提醒时间的匹配区间（末次 end 可 >1440 跨日延伸至次日）
// - prevExtEnd：前一日末次提醒补打窗口在本日的结束分钟（0=前一日无延伸）
export function computeDayWindows(plan, dateStr, times) {
  let prevExtEnd = 0
  if (times.length > 0 && isPlanOnDate(plan, addDays(dateStr, -1))) {
    prevExtEnd = Math.max(0, lastReminderExtEndMinutes(plan, addDays(dateStr, -1), times) - 1440)
  }
  const intervals = []
  const n = times.length
  for (let i = 0; i < n; i++) {
    const m = times[i].minutes
    const start = i === 0 ? prevExtEnd : Math.floor((times[i - 1].minutes + m) / 2)
    const end = i < n - 1
      ? Math.floor((m + times[i + 1].minutes) / 2)
      : lastReminderExtEndMinutes(plan, dateStr, times)
    intervals.push({ start, end })
  }
  return { intervals, prevExtEnd }
}

// 计算某计划当前时刻的打卡目标（含跨日补打窗口）
// 返回 { timeId, idx, intervalStart, intervalEnd, crossDay } 或 null（当前无可打卡目标）
// - 今日提醒日：先判前日末次提醒跨日补打段（凌晨 < prevExtEnd 时归属前日末次提醒），
//   再按今日区间归属（末次区间跨日延伸段已过则无目标）
// - 今日非提醒日：仅前日末次提醒的跨日补打窗口内可打卡
// - checkedMinutes：该计划今日打卡记录；按打卡间隔计划打卡后 next_remind_date 前移，
//   当日不再命中提醒日，用打卡记录兜底保持「已打卡」展示
export function computePlanTarget(plan, times, nowMinutes, checkedMinutes = []) {
  if (times.length === 0) return null
  const today = todayDateStr()
  const todayOn = isPlanOnDate(plan, today)
  const yesterdayOn = isPlanOnDate(plan, addDays(today, -1))
  const lastIdx = times.length - 1
  if (todayOn) {
    const win = computeDayWindows(plan, today, times)
    if (yesterdayOn && win.prevExtEnd > 0 && nowMinutes < win.prevExtEnd) {
      return { timeId: times[lastIdx].id, idx: lastIdx, intervalStart: 0, intervalEnd: win.prevExtEnd, crossDay: true }
    }
    for (let i = 0; i < win.intervals.length; i++) {
      if (nowMinutes >= win.intervals[i].start && nowMinutes < win.intervals[i].end) {
        return {
          timeId: times[i].id, idx: i,
          intervalStart: win.intervals[i].start, intervalEnd: win.intervals[i].end,
          crossDay: false
        }
      }
    }
    return null
  }
  if (yesterdayOn) {
    const prevExtToday = lastReminderExtEndMinutes(plan, addDays(today, -1), times) - 1440
    if (prevExtToday > 0 && nowMinutes < prevExtToday) {
      return { timeId: times[lastIdx].id, idx: lastIdx, intervalStart: 0, intervalEnd: prevExtToday, crossDay: true }
    }
  }
  // 按打卡间隔计划当日已打卡：next_remind_date 已前移，用打卡记录兜底为「已打卡」
  if ((plan.repeat_type ?? 0) === 2 && (checkedMinutes || []).length > 0) {
    return { timeId: times[lastIdx].id, idx: lastIdx, intervalStart: 0, intervalEnd: 1440, crossDay: false }
  }
  return null
}

// 将 ISO 时间字符串（如 "2026-07-02T14:30:00"）转换为当日分钟数（14*60+30=870）
export function parseIsoToMinutes(isoStr) {
  if (!isoStr) return 0
  const timePart = isoStr.split('T')[1] || ''
  const parts = timePart.split(':').map(Number)
  return (parts[0] || 0) * 60 + (parts[1] || 0)
}

// 计划的提醒时间列表（按时间升序，含提醒次数/间隔配置）
export function toSortedTimes(plan) {
  if (!plan) return []
  return (plan.notification_times || []).map(t => {
    const [h, m] = t.notification_time.split(':').map(Number)
    return {
      id: t.id,
      time: t.notification_time,
      minutes: h * 60 + m,
      followupCount: t.followup_count ?? 3,
      followupIntervalMin: t.followup_interval_min ?? 10
    }
  }).sort((a, b) => a.minutes - b.minutes)
}

// 今日某提醒时间点是否已打卡
// 同日记录按 plan_time_id 归属到对应时间点（晚补打也能归到漏掉的时间点）；
// 凌晨（minutes < prevExtEnd）的跨日补打记录属于前一日末次提醒，不计入今日时间点
export function isSlotChecked(times, windows, checked, idx) {
  const timeId = times[idx]?.id
  if (timeId === undefined) return false
  return (checked || []).some(r => {
    if (windows.prevExtEnd > 0 && r.minutes < windows.prevExtEnd) return false
    return r.timeId === timeId
  })
}

// 打卡状态：'disabled' | 'waiting' | 'active' | 'done'
// 判定优先级（从高到低）：
// 1. disabled: 今日无可打卡目标（非提醒日且不在前日跨日补打窗口/无提醒时间/跨日延伸段已过）
// 2. forceActive: 用户长按3秒强制重置 → active（允许从 done/waiting 重新打卡）
// 3. active（补打优先）: 今日更早的提醒时间点已过点且未打卡 → 早过点的那次仍算未完成，按待打卡处理
// 4. done: 当前匹配区间（含跨日补打窗口）已匹配到打卡记录
// 5. waiting: 未到第一个提醒时间的"开始打卡时间"（t_1 - 120）；跨日补打目标不受此限制
// 6. active: 已到开始打卡时间且当前匹配区间未打卡
export function computeCheckinStatus(plan, times, nowMinutes, checked, forceActive = false) {
  if (!plan || times.length === 0) return { status: 'disabled' }
  const target = computePlanTarget(plan, times, nowMinutes, checked)
  if (!target) return { status: 'disabled' }
  if (forceActive) return { status: 'active', timeId: target.timeId }

  const today = todayDateStr()
  if (!target.crossDay && isPlanOnDate(plan, today)) {
    const windows = computeDayWindows(plan, today, times)
    for (let i = 0; i < windows.intervals.length; i++) {
      const iv = windows.intervals[i]
      if (nowMinutes < iv.end) break // 尚未过点，交给后面的当前区间判定
      if (!isSlotChecked(times, windows, checked, i)) {
        return { status: 'active', timeId: times[i].id }
      }
    }
  }

  const isChecked = (checked || []).some(
    r => r.minutes >= target.intervalStart && r.minutes < target.intervalEnd
  )
  if (isChecked) return { status: 'done', timeId: target.timeId }
  if (target.crossDay) return { status: 'active', timeId: target.timeId }
  if (nowMinutes < times[0].minutes - 120) return { status: 'waiting' }
  return { status: 'active', timeId: target.timeId }
}

// 倒计时文案（剩余分钟数 → 本地化时长文本）
function countdownText(minutes, t) {
  const h = Math.floor(minutes / 60)
  const m = minutes % 60
  if (h === 0) return t('home.statusCountdownMin', { m })
  if (m === 0) return t('home.statusCountdownHour', { h })
  return t('home.statusCountdownHourMin', { h, m })
}

// 状态徽章内容：{ kind: 'active' | 'pending' | 'tomorrow' | 'ended' | 'countdown', minutes? }
// - active：今日无打卡安排（非提醒日且无跨日窗口）或计划无提醒时间 → 「进行中」
// - pending：有已到点未打卡的提醒（含漏掉的早间提醒）
// - countdown：下一次提醒还未到点（附带剩余分钟数）
// - tomorrow / ended：今日全部时间点已完成
export function computeBadge(plan, times, nowMinutes, checked) {
  if (!plan || times.length === 0) return { kind: 'active' }
  const isChecked = (start, end) => (checked || []).some(r => r.minutes >= start && r.minutes < end)
  const today = todayDateStr()
  const isLastDay = Boolean(plan.end_date) && plan.end_date <= today

  if (isPlanOnDate(plan, today)) {
    const windows = computeDayWindows(plan, today, times)
    // 前日末次提醒的跨日补打窗口内且尚未打卡：本次打卡已到点
    if (windows.prevExtEnd > 0 && nowMinutes < windows.prevExtEnd && !isChecked(0, windows.prevExtEnd)) {
      return { kind: 'pending' }
    }
    // 各时间点是否已打卡按 plan_time_id 归属判定（晚补打也能清掉对应时间点）
    const pendingIndex = windows.intervals.findIndex((iv, i) => !isSlotChecked(times, windows, checked, i))
    if (pendingIndex === -1) {
      return { kind: isLastDay ? 'ended' : 'tomorrow' }
    }
    const targetMinutes = times[pendingIndex].minutes
    return targetMinutes > nowMinutes
      ? { kind: 'countdown', minutes: targetMinutes - nowMinutes }
      : { kind: 'pending' }
  }

  // 今日非提醒日：仅前日跨日补打窗口或滚动间隔计划当日已打卡仍属今日打卡安排
  const target = computePlanTarget(plan, times, nowMinutes, checked)
  if (!target) return { kind: 'active' }
  if (!isChecked(target.intervalStart, target.intervalEnd)) return { kind: 'pending' }
  return { kind: isLastDay ? 'ended' : 'tomorrow' }
}

// 徽章文案
export function badgeText(badge, t) {
  switch (badge.kind) {
    case 'pending': return t('home.statusPending')
    case 'tomorrow': return t('home.statusTomorrow')
    case 'ended': return t('home.statusEnded')
    case 'countdown': return countdownText(badge.minutes, t)
    default: return t('home.statusActive')
  }
}
