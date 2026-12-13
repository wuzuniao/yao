<template>
  <view class="plan-form">
    <!-- 表单标题（新建模式显示，编辑模式由卡片外壳衔接不显示） -->
    <text v-if="showHeading" class="plan-form__heading">{{ $t('plan.newFormHeading') }}</text>

    <!-- 计划名称（独立纯色段卡） -->
    <view class="plan-form__section">
      <text class="plan-form__label">{{ $t('plan.name') }}</text>
      <input
        class="plan-form__input"
        v-model="form.name"
        :placeholder="$t('plan.namePlaceholder')"
        placeholder-class="plan-form__placeholder"
        :placeholder-style="phStyle('name')"
        :maxlength="nameLimit.max"
        @input="e => form.name = nameLimit.handleInput(e)"
        @focus="onFocus('name')"
        @blur="onBlur"
      />
      <text v-if="nameLimit.limitReached" class="plan-form__limit-text">{{ nameLimit.limitHint }}</text>
    </view>

    <!-- 备注说明（独立纯色段卡） -->
    <view class="plan-form__section">
      <text class="plan-form__label">{{ $t('plan.remark') }}</text>
      <textarea
        class="plan-form__textarea"
        v-model="form.remark"
        :placeholder="$t('plan.remarkPlaceholder')"
        placeholder-class="plan-form__placeholder"
        :placeholder-style="phStyle('remark')"
        :maxlength="remarkLimit.max"
        @input="e => form.remark = remarkLimit.handleInput(e)"
        @focus="onFocus('remark')"
        @blur="onBlur"
      />
      <text v-if="remarkLimit.limitReached" class="plan-form__limit-text">{{ remarkLimit.limitHint }}</text>
    </view>

    <!-- 频率（独立纯色段卡；三选一：每天 / 指定日期 / 按打卡间隔；后两者选中后才展开子配置） -->
    <view class="plan-form__section">
      <text class="plan-form__label">{{ $t('plan.frequency') }}</text>
      <!-- 按钮按文字自适应宽度，排不下时换行（不用等宽类，避免长文案被压缩截断） -->
      <view class="plan-form__opt-row">
        <view
          v-for="m in [{ value: 0, key: 'plan.frequencyDaily' }, { value: 1, key: 'plan.frequencyDates' }, { value: 2, key: 'plan.frequencyInterval' }]"
          :key="m.value"
          class="plan-form__opt"
          :class="{ 'plan-form__opt--active': form.repeatType === m.value }"
          @click="form.repeatType = m.value"
        >
          <text class="plan-form__opt-text">{{ $t(m.key) }}</text>
        </view>
      </view>

      <!-- 指定日期子配置：日期清单增删（首末日期自动作为计划起止日期） -->
      <view v-if="form.repeatType === 1" class="plan-form__subfield">
        <view class="plan-form__date-list-head">
          <text class="plan-form__label-sub">{{ $t('plan.repeatDatesTitle') }}</text>
          <picker mode="date" :value="newRepeatDate" :start="form.startDate" @change="handleAddRepeatDate">
            <view class="plan-form__add-btn">
              <text class="plan-form__add-btn-plus">+</text>
              <text class="plan-form__add-btn-text">{{ $t('plan.addRepeatDate') }}</text>
            </view>
          </picker>
        </view>
        <view v-if="form.repeatDates.length > 0" class="plan-form__repeat-dates">
          <view v-for="d in form.repeatDates" :key="d" class="plan-form__opt plan-form__opt--sm plan-form__date-chip">
            <text class="plan-form__repeat-date-text">{{ d }}</text>
            <text class="plan-form__repeat-date-remove" @click.stop="removeRepeatDate(d)">×</text>
          </view>
        </view>
        <text v-else class="plan-form__followup-desc">{{ $t('plan.repeatDatesEmpty') }}</text>
        <text class="plan-form__followup-desc">{{ $t('plan.repeatDatesHint') }}</text>
      </view>

      <!-- 按上次打卡间隔子配置：常用档位（90天/365天/2年）+ 自定义天数 -->
      <view v-if="form.repeatType === 2" class="plan-form__subfield">
        <view class="plan-form__opt-row">
          <view
            v-for="p in intervalPresets"
            :key="p.days"
            class="plan-form__opt plan-form__opt--sm"
            :class="{ 'plan-form__opt--active': Number(form.repeatIntervalDays) === p.days }"
            @click="form.repeatIntervalDays = p.days"
          ><text class="plan-form__opt-text">{{ $t(p.labelKey) }}</text></view>
        </view>
        <input
          class="plan-form__input plan-form__input--interval"
          type="number"
          v-model="form.repeatIntervalDays"
          :placeholder="$t('plan.repeatIntervalPlaceholder')"
          placeholder-class="plan-form__placeholder"
        />
        <text class="plan-form__followup-desc">{{ $t('plan.repeatIntervalHint') }}</text>
      </view>
    </view>

    <!-- 起始日期（独立纯色段卡，仅每天模式显示；指定日期由日期清单推导，按打卡间隔默认长期不结束） -->
    <view v-if="form.repeatType === 0" class="plan-form__section">
      <text class="plan-form__label">{{ $t('plan.dateRange') }}</text>
      <view class="plan-form__date-range">
        <picker mode="date" :value="form.startDate" @change="handleStartDateChange" class="plan-form__date-picker">
          <view class="plan-form__picker-display">
            <text
              class="plan-form__picker-text"
              :class="{ 'plan-form__picker-text--placeholder': !form.startDate }"
            >{{ form.startDate || $t('plan.startDate') }}</text>
          </view>
        </picker>
        <template v-if="form.endMode === 0">
          <text class="plan-form__date-separator">{{ $t('plan.dateTo') }}</text>
          <picker mode="date" :value="form.endDate" @change="handleEndDateChange" class="plan-form__date-picker">
            <view class="plan-form__picker-display">
              <text
                class="plan-form__picker-text"
                :class="{ 'plan-form__picker-text--placeholder': !form.endDate }"
              >{{ form.endDate || $t('plan.endDate') }}</text>
            </view>
          </picker>
        </template>
      </view>
      <!-- 时长快捷选项（从开始日期起含头共 N 天，仅按日期结束模式显示） -->
      <view v-if="form.endMode === 0" class="plan-form__opt-row">
        <view
          class="plan-form__opt plan-form__opt--sm"
          :class="{ 'plan-form__opt--active': isDurationChipActive(90) }"
          @click="applyDurationQuick(90)"
        ><text class="plan-form__opt-text">{{ $t('plan.durationQuick90') }}</text></view>
        <view
          class="plan-form__opt plan-form__opt--sm"
          :class="{ 'plan-form__opt--active': isDurationChipActive(365) }"
          @click="applyDurationQuick(365)"
        ><text class="plan-form__opt-text">{{ $t('plan.durationQuick365') }}</text></view>
      </view>
    </view>

    <!-- 结束方式（独立纯色段卡，仅每天模式显示；2-长期默认 / 0-按日期；
         指定日期强制末日结束、按打卡间隔默认长期不结束，均不显示） -->
    <view v-if="form.repeatType === 0" class="plan-form__section">
      <text class="plan-form__label">{{ $t('plan.endMode') }}</text>
      <view class="plan-form__opt-row plan-form__opt-row--equal">
        <view
          v-for="m in [{ value: 2, key: 'plan.endModeForever' }, { value: 0, key: 'plan.endModeDate' }]"
          :key="m.value"
          class="plan-form__opt"
          :class="{ 'plan-form__opt--active': form.endMode === m.value }"
          @click="form.endMode = m.value"
        >
          <text class="plan-form__opt-text">{{ $t(m.key) }}</text>
        </view>
      </view>
    </view>

    <!-- 提醒时间（独立纯色段卡，多时间控件，每个时间点独立的提醒次数/间隔配置） -->
    <view class="plan-form__section">
      <view class="plan-form__time-label-row">
        <text class="plan-form__label">{{ $t('plan.time') }}</text>
        <view class="plan-form__add-btn" @click="handleAddTime">
          <text class="plan-form__add-btn-plus">+</text>
          <text class="plan-form__add-btn-text">{{ $t('plan.addTime') }}</text>
        </view>
      </view>
      <view
        v-for="(tItem, idx) in form.times"
        :key="idx"
        class="plan-form__time-block"
      >
        <view class="plan-form__time-row">
          <picker mode="time" :value="tItem.time" @change="handleTimeChange($event, idx)" class="plan-form__time-picker">
            <view class="plan-form__time-picker-display">
              <text
                class="plan-form__time-picker-text"
                :class="{ 'plan-form__time-picker-text--placeholder': !tItem.time }"
              >{{ tItem.time || $t('plan.selectTime') }}</text>
            </view>
          </picker>
          <view class="plan-form__time-delete" @click="handleDeleteTime(idx)">
            <image class="plan-form__time-delete-icon" :src="shanchuIcon" mode="aspectFit" />
          </view>
        </view>
        <!-- 提醒次数（前置次级标签「提醒次数」+ 1/2/3 按钮，3=默认三段式）+ 自定义间隔（count=2 时显示） -->
        <view class="plan-form__followup-row">
          <view class="plan-form__followup-left">
            <text class="plan-form__label-sub">{{ $t('plan.reminderCount') }}</text>
            <view class="plan-form__followup-chips">
              <view
                v-for="n in 3"
                :key="n"
                class="plan-form__opt plan-form__opt--sm"
                :class="{ 'plan-form__opt--active': tItem.followupCount === n }"
                @click="setFollowupCount(idx, n)"
              ><text class="plan-form__opt-text">{{ n }}</text></view>
            </view>
          </view>
          <picker
            v-if="tItem.followupCount === 2"
            mode="selector"
            :range="intervalOptions(tItem)"
            :value="intervalIndex(tItem)"
            @change="handleIntervalChange($event, idx)"
            class="plan-form__interval-picker"
          >
            <view class="plan-form__interval-display">
              <text class="plan-form__interval-text">{{ $t('plan.interval') }} {{ tItem.followupIntervalMin }}min</text>
            </view>
          </picker>
        </view>
        <text class="plan-form__followup-desc">{{ followupDesc(tItem) }}</text>
      </view>
    </view>

    <!-- 优先级按钮（0-3，数字越小优先级越高，默认3；括号说明不加粗） -->
    <view class="plan-form__section">
      <view class="plan-form__label-row">
        <text class="plan-form__label">{{ $t('plan.priority') }}</text>
        <text class="plan-form__label-hint">{{ $t('plan.priorityHint') }}</text>
      </view>
      <view class="plan-form__opt-row plan-form__opt-row--equal">
        <view
          v-for="n in 4"
          :key="n - 1"
          class="plan-form__opt"
          :class="{ 'plan-form__opt--active': form.priority === n - 1 }"
          @click="form.priority = n - 1"
        >
          <text class="plan-form__opt-text">{{ n - 1 }}</text>
        </view>
      </view>
    </view>

    <!-- 通知方式（独立纯色段卡，从数据库动态加载，多选按钮） -->
    <view class="plan-form__section">
      <text class="plan-form__label">{{ $t('plan.channel') }}</text>
      <view class="plan-form__opt-row" v-if="availableChannels.length > 0">
        <view
          v-for="ch in sortedChannels"
          :key="ch.id"
          class="plan-form__opt"
          :class="{ 'plan-form__opt--active': selectedChannelIds.includes(ch.id) }"
          @click="toggleChannel(ch.id)"
        >
          <text class="plan-form__opt-text">{{ ch.channel_type }}</text>
        </view>
      </view>
      <view v-else class="plan-form__notify-empty">
        <text class="plan-form__notify-empty-text">{{ $t('plan.channelEmpty') }}</text>
      </view>
    </view>

    <!-- 任务状态（按钮：进行中/暂停/已结束，对应 1/2/0） -->
    <view class="plan-form__section">
      <text class="plan-form__label">{{ $t('plan.status') }}</text>
      <view class="plan-form__opt-row plan-form__opt-row--equal">
        <view
          v-for="m in [{ value: 1, key: 'plan.statusActive' }, { value: 2, key: 'plan.statusPaused' }, { value: 0, key: 'plan.statusEnded' }]"
          :key="m.value"
          class="plan-form__opt"
          :class="{ 'plan-form__opt--active': form.status === m.value }"
          @click="form.status = m.value"
        >
          <text class="plan-form__opt-text">{{ $t(m.key) }}</text>
        </view>
      </view>
    </view>

    <!-- 保存/更新按钮 -->
    <view class="plan-form__save" @click="handleSubmit">
      <text class="plan-form__save-text">{{ isEdit ? $t('plan.update') : $t('plan.save') }}</text>
    </view>
  </view>
</template>

<script setup>
/**
 * 计划表单组件（PlanForm.vue）
 * --------------------------------------------------------------------------
 * 新建计划与编辑计划共用的统一表单（两表单字段完全一致，差异仅在容器外壳与提交行为）：
 *  - 新建模式：父级传 plan=null + show-heading，外层为独立表单卡片（含标题）
 *  - 编辑模式：父级传 plan 对象，外层为计划卡片下方延伸的编辑区（无标题）
 *  - 父级通过 :key 重建实例实现表单重置（新建 key 固定，编辑 key=plan.id），
 *    组件 setup 时根据 plan 一次性填充字段，避免状态残留
 *  - 提交：校验通过后 emit('submit', payload)，由父级决定调用 createPlan/updatePlan
 *
 * 表单字段（合并块内顺序：频率 → 起始日期 → 结束日期）：
 *  - 计划名称、备注说明
 *  - 频率（0-每天【默认】/1-指定日期/2-按上次打卡间隔；后两者选中后才展开子配置）
 *    - 指定日期：日期清单增删，首末日期自动作为计划起止日期，最后一日次日计划结束
 *    - 按打卡间隔：常用档位 90天/365天/2年 + 自定义天数，首次提醒=开始日期+间隔，
 *      逾期未打卡每天提醒，打卡成功后从打卡日重新起算；隐藏起止日期，默认长期不结束
 *  - 起始日期（仅每天模式显示；新建默认当天；end_mode=0 显示起止双控件 + 90天/365天快捷）
 *  - 结束日期（仅每天模式显示：2-长期【置首且新建默认选中】/0-按日期）
 *  - 提醒时间（每个时间点独立配置提醒次数 1/2/3 与自定义等间隔 5-60 分钟；
 *    新增时间行默认预填当前时间；次数按钮前置次级「提醒次数」标签 label-sub 不加粗小一号）
 *  - 优先级（0-3，括号说明不加粗）、通知方式、任务状态
 *  - 布局与样式：分段纯色卡片结构——每个字段一张 plan-form__section 品牌极浅绿纯底卡
 *    （无描边、大圆角、宽松内距），单选/多选一律按钮化（plan-form__opt 胶囊按钮，
 *    选中态品牌亮绿纯色填充 + 品牌深色文字，green 主题即 #9fe870），输入框/选择面
 *    纯色无边框，全局不使用描边控件；添加按钮与保存按钮同款主品牌绿底反色文字
 *  - 字段标题加粗加大（plan-form__label 32rpx/600）使表单段明显区分；
 *    次级标题 label-sub（28rpx/400）
 *  - H5 端鼠标悬停输入框时 placeholder 变淡（CSS :hover，与聚焦变淡一致）
 *
 * 后端契约（对应 backend/app/schemas/plan.py）：
 *  - repeat_type=1 时 start_date/end_date 由服务端按日期清单首末值重算，客户端传清单即可
 *  - repeat_type=2 时 repeat_interval_days 必填，next_remind_date 由服务端维护
 *  - end_mode=2 时 end_date 传 null，由后端 effective_end_date 落 9999-12-31 哨兵
 *  - followup_count=3（默认三段式）时 followup_interval_min 统一归位 10
 *  - 编辑回显：end_mode=2 的计划 end_date 为哨兵值，不回填结束日期控件
 */
import { reactive, ref, computed, watch } from 'vue'
import { usePlaceholder } from '../composables/usePlaceholder'
import { useInputLimit } from '../composables/useInputLimit'
import { useLanguageStore } from '../store/modules/language'
import { t } from '../locale'
import shanchuIcon from '../assets/images/shanchu.png'

const props = defineProps({
  /** 编辑时传入计划对象（null=新建模式）；父级通过 :key 重建实例实现重置 */
  plan: { type: Object, default: null },
  /** 可用通知渠道列表（父页面加载，站内信默认勾选逻辑在组件内处理） */
  availableChannels: { type: Array, default: () => [] },
  /** 是否显示表单标题（新建模式 true，编辑模式 false） */
  showHeading: { type: Boolean, default: false }
})

const emit = defineEmits(['submit', 'status-change'])

// 是否编辑模式
const isEdit = computed(() => !!props.plan)

// 提醒次数描述文案（随语言切换）
const languageStore = useLanguageStore()
function followupDesc(tItem) {
  void languageStore.current
  if (tItem.followupCount === 1) return t('plan.reminderCountDesc1')
  if (tItem.followupCount === 2) return t('plan.reminderCountDesc2', { n: tItem.followupIntervalMin })
  return t('plan.reminderCountDesc3')
}

// ===== 表单状态（setup 时按 plan 一次性填充；父级 :key 重建实例实现重置） =====

// 获取当前系统时间（HH:MM 格式，用于时间控件默认值）
function getCurrentTime() {
  const now = new Date()
  const h = String(now.getHours()).padStart(2, '0')
  const m = String(now.getMinutes()).padStart(2, '0')
  return `${h}:${m}`
}

// 获取当天日期字符串（YYYY-MM-DD，用于新建计划开始日期默认值）
function getTodayStr() {
  const d = new Date()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${d.getFullYear()}-${m}-${day}`
}

// 按打卡间隔：开始时间固定为创建计划当天
// （新建=当天；编辑取计划创建日期，缺省回落计划已存开始日期）
function getIntervalStartDate() {
  if (!props.plan) return getTodayStr()
  const createdAt = props.plan.created_at
  if (createdAt) return String(createdAt).slice(0, 10)
  return props.plan.start_date || getTodayStr()
}

// 将后端返回的时间点数组转为表单结构（兼容旧数据：缺省 followup_count 视为 3）
// 无时间点时预填当前时间（与原新建/编辑展开行为一致）
function initTimes(plan) {
  const list = plan?.notification_times
  if (!list || list.length === 0) {
    return [{ time: getCurrentTime(), followupCount: 3, followupIntervalMin: 10 }]
  }
  return list.map(nt => ({
    time: nt.notification_time || nt.time || '',
    followupCount: nt.followup_count ?? 3,
    followupIntervalMin: nt.followup_interval_min ?? 10
  }))
}

// 将后端返回的指定日期清单转为表单结构（升序去重）
function initRepeatDates(plan) {
  const list = plan?.repeat_dates
  return Array.isArray(list) ? [...new Set(list)].sort() : []
}

// 指定日期选择器的当前值（新建默认当天；编辑默认计划开始日期）
const newRepeatDate = ref(props.plan?.start_date || getTodayStr())

// 按打卡间隔的常用档位（天）：90天 / 365天 / 2年
const intervalPresets = [
  { days: 90, labelKey: 'plan.interval90' },
  { days: 365, labelKey: 'plan.interval365' },
  { days: 730, labelKey: 'plan.interval2Years' }
]

const form = reactive({
  name: props.plan?.name || '',
  remark: props.plan?.remark || '',
  // 新建默认开始日期为当天；编辑回显计划实际开始日期
  startDate: props.plan?.start_date || getTodayStr(),
  // 编辑回显：end_mode=2 的计划 end_date 为 9999-12-31 哨兵，不回填控件
  endDate: (props.plan && (props.plan.end_mode ?? 0) === 0) ? (props.plan.end_date || '') : '',
  // 新建默认「长期不结束」（首选项）；编辑回显计划实际结束方式
  endMode: props.plan ? (props.plan.end_mode ?? 0) : 2,
  // 频率类型：0-每天（默认）/1-指定日期/2-按上次打卡间隔
  repeatType: props.plan ? (props.plan.repeat_type ?? 0) : 0,
  repeatIntervalDays: props.plan?.repeat_interval_days ?? 90,
  repeatDates: initRepeatDates(props.plan),
  times: initTimes(props.plan),
  priority: props.plan?.priority ?? 3,
  status: props.plan?.status ?? 1
})

// 任务状态变化即时通知父级（编辑模式下卡片色条实时跟随表单中的状态单选）
watch(() => form.status, (v) => {
  emit('status-change', v)
})

// 已选通知渠道ID列表
const selectedChannelIds = ref([])
// 渠道默认勾选初始化标志（仅首次拿到渠道列表时初始化，后续列表刷新不打断用户手动勾选）
let channelsInited = false

// 通知方式选项排序：站内信固定第一位，其余渠道保持后端返回顺序
const sortedChannels = computed(() => {
  const list = props.availableChannels || []
  return [
    ...list.filter(c => c.channel_type === '站内信'),
    ...list.filter(c => c.channel_type !== '站内信')
  ]
})

// 渠道默认勾选：新建=勾选站内信；编辑=保留计划关联的有效渠道 + 站内信
watch(() => props.availableChannels, (list) => {
  if (channelsInited || !list || list.length === 0) return
  channelsInited = true
  if (props.plan) {
    const validIds = new Set(list.map(c => c.id))
    selectedChannelIds.value = (props.plan.channel_ids || []).filter(id => validIds.has(id))
  } else {
    selectedChannelIds.value = []
  }
  const znxChannel = list.find(c => c.channel_type === '站内信')
  if (znxChannel && !selectedChannelIds.value.includes(znxChannel.id)) {
    selectedChannelIds.value.push(znxChannel.id)
  }
}, { immediate: true })

// 输入框 placeholder 聚焦交互复用 composables/usePlaceholder.js
const { onFocus, onBlur, phStyle } = usePlaceholder()

// 输入框字符限制（与后端字段限制严格匹配：计划名称100字符，备注255字符）
const nameLimit = useInputLimit(100)
const remarkLimit = useInputLimit(255)

// ===== 日期/结束方式 =====

function handleStartDateChange(e) {
  form.startDate = e.detail.value
}

function handleEndDateChange(e) {
  form.endDate = e.detail.value
}

// 快捷时长：从开始日期起含头共 N 天（end = start + N - 1 天）
function applyDurationQuick(days) {
  if (!form.startDate) {
    uni.showToast({ title: t('plan.needStart'), icon: 'none' })
    return
  }
  // 'YYYY-MM-DD' + T00:00:00 确保按本地时区解析（裸日期字符串会按 UTC 解析导致时区偏差）
  const d = new Date(form.startDate + 'T00:00:00')
  d.setDate(d.getDate() + days - 1)
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  form.endDate = `${d.getFullYear()}-${m}-${day}`
}

// 快捷 chip 是否激活（结束日期恰为开始日期 + N - 1 天）
function isDurationChipActive(days) {
  if (!form.startDate || !form.endDate) return false
  const s = new Date(form.startDate + 'T00:00:00')
  const e = new Date(form.endDate + 'T00:00:00')
  const diff = Math.round((e - s) / 86400000)
  return diff === days - 1
}

// ===== 指定日期（repeat_type=1） =====

// 指定日期清单上限（与后端 MAX_REPEAT_DATES_PER_PLAN 保持一致）
const MAX_REPEAT_DATES = 100

// 新增指定日期（去重后保持升序；选择器停留本次所选取值）
function handleAddRepeatDate(e) {
  const d = e.detail.value
  if (form.repeatDates.includes(d)) {
    newRepeatDate.value = d
    return
  }
  if (form.repeatDates.length >= MAX_REPEAT_DATES) {
    uni.showToast({ title: t('plan.repeatDatesLimit', { n: MAX_REPEAT_DATES }), icon: 'none' })
    return
  }
  form.repeatDates.push(d)
  form.repeatDates.sort()
  newRepeatDate.value = d
}

// 移除指定日期
function removeRepeatDate(d) {
  const i = form.repeatDates.indexOf(d)
  if (i >= 0) form.repeatDates.splice(i, 1)
}

// ===== 提醒时间（含每时间点的提醒次数/间隔） =====

function handleTimeChange(e, idx) {
  form.times[idx].time = e.detail.value
}

function handleAddTime() {
  // 新增时间行默认预填当前时间（与初始行一致，避免空行占位需二次选择）
  form.times.push({ time: getCurrentTime(), followupCount: 3, followupIntervalMin: 10 })
}

function handleDeleteTime(idx) {
  if (form.times.length <= 1) {
    uni.showToast({ title: t('plan.keepOneTime'), icon: 'none' })
    return
  }
  form.times.splice(idx, 1)
}

// 设置提醒次数（切换为 3 时间隔归位默认 10，与后端 Schema 归一行为一致）
function setFollowupCount(idx, n) {
  form.times[idx].followupCount = n
  if (n === 3) {
    form.times[idx].followupIntervalMin = 10
  }
}

// 间隔档位（5-60 分钟常用档；当前值不在档位中时附加，兼容存量数据回显）
const INTERVAL_STEPS = [5, 10, 15, 20, 30, 45, 60]

function intervalOptions(tItem) {
  const v = tItem.followupIntervalMin
  if (!INTERVAL_STEPS.includes(v)) {
    return [...INTERVAL_STEPS, v].sort((a, b) => a - b)
  }
  return INTERVAL_STEPS
}

function intervalIndex(tItem) {
  return intervalOptions(tItem).indexOf(tItem.followupIntervalMin)
}

function handleIntervalChange(e, idx) {
  form.times[idx].followupIntervalMin = intervalOptions(form.times[idx])[Number(e.detail.value)]
}

// ===== 通知方式 =====

function toggleChannel(channelId) {
  const i = selectedChannelIds.value.indexOf(channelId)
  if (i >= 0) {
    selectedChannelIds.value.splice(i, 1)
  } else {
    selectedChannelIds.value.push(channelId)
  }
}

// ===== 提交（校验 + 组装 payload，提交行为由父级执行） =====

function handleSubmit() {
  if (!form.name.trim()) {
    uni.showToast({ title: t('plan.needName'), icon: 'none' })
    return
  }
  const isDates = form.repeatType === 1
  if (isDates) {
    if (form.repeatDates.length === 0) {
      uni.showToast({ title: t('plan.needRepeatDate'), icon: 'none' })
      return
    }
  } else if (form.repeatType === 0) {
    // 每天模式才显示起止日期与结束方式；按打卡间隔隐藏并默认长期不结束
    if (!form.startDate) {
      uni.showToast({ title: t('plan.needStart'), icon: 'none' })
      return
    }
    if (form.endMode === 0) {
      if (!form.endDate) {
        uni.showToast({ title: t('plan.needEnd'), icon: 'none' })
        return
      }
      if (form.endDate < form.startDate) {
        uni.showToast({ title: t('plan.endBeforeStart'), icon: 'none' })
        return
      }
    }
  }
  if (form.repeatType === 2) {
    const n = Number(form.repeatIntervalDays)
    if (!n || n < 1 || n > 3650 || !Number.isInteger(n)) {
      uni.showToast({ title: t('plan.needRepeatInterval'), icon: 'none' })
      return
    }
  }
  const validTimes = form.times.filter(it => it.time)
  if (validTimes.length === 0) {
    uni.showToast({ title: t('plan.needTime'), icon: 'none' })
    return
  }
  // 重复时间校验：相同提醒时间会产生两个独立时间点（防重键含 plan_time_id），
  // 调度器会各发一条导致重复提醒，记录页区间也会重叠——保存前拦截
  const timeSet = new Set(validTimes.map(it => it.time))
  if (timeSet.size !== validTimes.length) {
    uni.showToast({ title: t('plan.duplicateTime'), icon: 'none' })
    return
  }
  if (selectedChannelIds.value.length === 0) {
    uni.showToast({ title: t('plan.needChannel'), icon: 'none' })
    return
  }

  emit('submit', {
    name: form.name,
    remark: form.remark,
    // 指定日期：首末日期即起止日期；按打卡间隔：开始时间固定为创建计划当天
    start_date: isDates
      ? form.repeatDates[0]
      : (form.repeatType === 2 ? getIntervalStartDate() : form.startDate),
    // 指定日期取末日；每天按日期结束时取所选结束日期；其余传 null 由后端落哨兵值
    end_date: isDates
      ? form.repeatDates[form.repeatDates.length - 1]
      : (form.repeatType === 0 && form.endMode === 0 ? form.endDate : null),
    repeat_weekdays: 127,
    repeat_type: form.repeatType,
    repeat_interval_days: form.repeatType === 2 ? Number(form.repeatIntervalDays) : null,
    repeat_dates: isDates ? [...form.repeatDates] : null,
    // 指定日期强制末日结束；按打卡间隔默认长期不结束；每天按所选结束方式
    end_mode: isDates ? 0 : (form.repeatType === 2 ? 2 : form.endMode),
    notification_times: validTimes.map(it => ({
      time: it.time,
      followup_count: it.followupCount,
      // 默认三段式（count=3）间隔不生效，统一传 10 保持数据干净（与后端归一一致）
      followup_interval_min: it.followupCount === 3 ? 10 : it.followupIntervalMin
    })),
    channel_ids: [...selectedChannelIds.value],
    status: form.status,
    priority: form.priority
  })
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
 * 样式结构：分段纯色卡片（plan-form__section 浅色纯底、无描边）+ 按钮化选项
 * （plan-form__opt 胶囊按钮，选中态品牌色纯色填充），输入框/选择面纯色无边框
 * ========================================================================== */
.plan-form {
  display: flex;
  flex-direction: column;
  gap: 24rpx;
}

.plan-form__heading {
  color: var(--color-text-primary);
  font-size: 36rpx;
  line-height: 48rpx;
  font-weight: $font-weight-strong;
  padding-bottom: 16rpx;
  text-align: center;
}

/* 分段纯色卡片：每个字段一张品牌极浅绿纯底卡（无描边、大圆角、宽松内距），拉开表单节奏 */
.plan-form__section {
  display: flex;
  flex-direction: column;
  gap: 20rpx;
  padding: 32rpx;
  box-sizing: border-box;
  border-radius: 24rpx;
  background: var(--color-brand-bg-light);
}

/* 字段标题：加粗加大（32rpx/600），使各表单段明显区分 */
.plan-form__label {
  color: var(--color-text-secondary);
  font-size: 32rpx;
  line-height: 48rpx;
  font-weight: $font-weight-strong;
}

/* 标题行：主标题 + 不加粗的括号说明（如优先级「（数字越小越优先）」） */
.plan-form__label-row {
  display: flex;
  flex-direction: row;
  align-items: baseline;
  gap: 8rpx;
}

.plan-form__label-hint {
  color: var(--color-text-secondary);
  font-size: 28rpx;
  line-height: 40rpx;
  font-weight: 400;
}

/* 次级标题：比主标题小一号且不加粗（28rpx/400），用于隶属主字段的子项标题
 * （提醒次数、指定日期清单标题） */
.plan-form__label-sub {
  color: var(--color-text-secondary);
  font-size: 28rpx;
  line-height: 40rpx;
  font-weight: 400;
}

/* 次级字段容器：隶属主字段的子项（指定日期清单、间隔档位，处于段卡内部） */
.plan-form__subfield {
  display: flex;
  flex-direction: column;
  gap: 16rpx;
  padding-top: 8rpx;
}

/* H5 端鼠标悬停输入框时 placeholder 变淡（与聚焦变淡行为一致；
 * 小程序/App 端无鼠标悬停场景，聚焦变淡仍由 :placeholder-style（usePlaceholder）承担） */
/* #ifdef H5 */
.plan-form__input:hover .plan-form__placeholder,
.plan-form__textarea:hover .plan-form__placeholder {
  color: var(--color-text-quaternary);
}
/* #endif */

.plan-form__placeholder {
  color: var(--color-text-tertiary);
  font-size: 32rpx;
}

/* 输入框：纯色底无边框，在浅色段卡上形成清晰层次 */
.plan-form__input {
  height: 88rpx;
  padding: 0 24rpx;
  box-sizing: border-box;
  background: var(--color-card-bg);
  border-radius: 16rpx;
  color: var(--color-text-primary);
  font-size: 32rpx;
  line-height: 88rpx;
}

/* 字符限制提示文字 */
.plan-form__limit-text {
  color: var(--color-warning);
  font-size: 24rpx;
  line-height: 32rpx;
  margin-top: 8rpx;
}

.plan-form__textarea {
  width: 100%;
  /* 高度 88px = 3行 × 24px line-height + 上下 padding 各 8px，使备注说明默认显示3行 */
  height: 176rpx;
  padding: 16rpx 24rpx;
  box-sizing: border-box;
  background: var(--color-card-bg);
  border-radius: 16rpx;
  color: var(--color-text-primary);
  font-size: 32rpx;
  line-height: 48rpx;
}

/* ===== 选项按钮体系：胶囊按钮取代小圆点 radio / 复选框 ===== */
/* 按钮行：自适应宽度换行布局（间隔档位、时长快捷、通知方式等） */
.plan-form__opt-row {
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 16rpx;
  flex-wrap: wrap;
}

/* 等宽按钮行：子项平分剩余宽度（频率/结束方式/优先级/任务状态单选组） */
.plan-form__opt-row--equal .plan-form__opt {
  flex: 1;
}

.plan-form__opt {
  height: 76rpx;
  padding: 0 28rpx;
  box-sizing: border-box;
  border-radius: 9999px;
  background: var(--color-card-bg);
  display: flex;
  flex-direction: row;
  justify-content: center;
  align-items: center;
}

/* 选中态：品牌亮绿纯色填充 + 品牌深绿加粗文字（green 主题即 #9fe870，随主题联动） */
.plan-form__opt--active {
  background: var(--color-brand-bg);
}

.plan-form__opt-text {
  color: var(--color-text-primary);
  font-size: 28rpx;
  line-height: 40rpx;
  font-weight: 400;
}

.plan-form__opt--active .plan-form__opt-text {
  color: var(--color-brand-dark);
  font-weight: $font-weight-strong;
}

/* 紧凑按钮：间隔档位/提醒次数/时长快捷/日期清单等快捷 chips */
.plan-form__opt--sm {
  height: 60rpx;
  padding: 0 24rpx;
}

.plan-form__opt--sm .plan-form__opt-text {
  font-size: 26rpx;
  line-height: 36rpx;
}

/* 添加按钮（添加时间 / 添加指定日期）：与保存按钮同款主品牌绿纯底 + 反色文字 */
.plan-form__add-btn {
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 8rpx;
  height: 64rpx;
  padding: 0 28rpx;
  box-sizing: border-box;
  border-radius: 9999px;
  background: var(--color-brand);
  flex-shrink: 0;
}

/* 加号符号（文字字符实现，替代 PNG 图标，随文字反白） */
.plan-form__add-btn-plus {
  color: var(--color-text-inverse);
  font-size: 32rpx;
  line-height: 36rpx;
  font-weight: $font-weight-strong;
}

.plan-form__add-btn-text {
  color: var(--color-text-inverse);
  font-size: 26rpx;
  line-height: 36rpx;
  font-weight: $font-weight-strong;
}

/* ===== 日期选择（起始/结束日期） ===== */
.plan-form__date-range {
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 16rpx;
}

/* picker 元素本身设置 flex:1，使两个日期控件平分剩余宽度，共同占满表单单行100% */
.plan-form__date-picker {
  flex: 1;
}

.plan-form__date-separator {
  color: var(--color-text-secondary);
  font-size: 28rpx;
  line-height: 40rpx;
  font-weight: 400;
  flex-shrink: 0;
}

.plan-form__picker-display {
  flex: 1;
  height: 88rpx;
  padding: 0 24rpx;
  box-sizing: border-box;
  background: var(--color-card-bg);
  border-radius: 16rpx;
  display: flex;
  align-items: center;
}

.plan-form__picker-text {
  color: var(--color-text-primary);
  font-size: 32rpx;
  line-height: 42rpx;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.plan-form__picker-text--placeholder {
  color: var(--color-text-tertiary);
}

/* 指定日期子配置：标题行（说明 + 添加按钮）与日期按钮 chips */
.plan-form__date-list-head {
  display: flex;
  flex-direction: row;
  justify-content: space-between;
  align-items: center;
  gap: 16rpx;
}

.plan-form__repeat-dates {
  display: flex;
  flex-direction: row;
  flex-wrap: wrap;
  gap: 12rpx;
}

/* 日期清单 chip：复用按钮体系，内部文本 + 删除符 */
.plan-form__date-chip {
  gap: 8rpx;
}

.plan-form__repeat-date-text {
  color: var(--color-text-primary);
  font-size: 26rpx;
  line-height: 36rpx;
  font-weight: 400;
}

.plan-form__repeat-date-remove {
  color: var(--color-text-tertiary);
  font-size: 28rpx;
  line-height: 36rpx;
}

/* 按打卡间隔自定义输入框：与档位按钮行留出间距 */
.plan-form__input--interval {
  margin-top: 4rpx;
}

/* ===== 提醒时间 ===== */
.plan-form__time-label-row {
  display: flex;
  flex-direction: row;
  justify-content: space-between;
  align-items: center;
}

/* 单个时间点纯色小卡（白底，与浅色段卡形成层次） */
.plan-form__time-block {
  display: flex;
  flex-direction: column;
  gap: 16rpx;
  padding: 24rpx;
  box-sizing: border-box;
  border-radius: 20rpx;
  background: var(--color-card-bg);
}

.plan-form__time-row {
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 16rpx;
  height: 80rpx;
}

/* picker 标签本身设置 width: 50%，确保时间控件宽度为卡片内容区宽度的50% */
.plan-form__time-picker {
  width: 50%;
}

.plan-form__time-picker-display {
  width: 100%;
  height: 80rpx;
  padding: 0 24rpx;
  box-sizing: border-box;
  background: var(--color-brand-bg-light);
  border-radius: 16rpx;
  display: flex;
  align-items: center;
}

.plan-form__time-picker-text {
  color: var(--color-text-primary);
  font-size: 32rpx;
  line-height: 42rpx;
}

.plan-form__time-picker-text--placeholder {
  color: var(--color-text-tertiary);
}

.plan-form__time-delete {
  width: 64rpx;
  height: 80rpx;
  display: flex;
  flex-direction: row;
  justify-content: center;
  align-items: center;
  flex-shrink: 0;
}

.plan-form__time-delete-icon {
  width: 32rpx;
  height: 36rpx;
  display: block;
}

/* 提醒次数按钮组（1/2/3）+ 自定义间隔 picker */
.plan-form__followup-row {
  display: flex;
  flex-direction: row;
  align-items: center;
  justify-content: space-between;
  gap: 16rpx;
  flex-wrap: wrap;
}

/* 提醒次数左组：次级「提醒次数」标签 + 次数按钮 */
.plan-form__followup-left {
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 12rpx;
  flex-wrap: wrap;
}

.plan-form__followup-chips {
  display: flex;
  flex-direction: row;
  gap: 12rpx;
}

.plan-form__interval-picker {
  flex-shrink: 0;
}

.plan-form__interval-display {
  height: 60rpx;
  padding: 0 24rpx;
  box-sizing: border-box;
  border-radius: 9999px;
  background: var(--color-brand-bg-light);
  display: flex;
  align-items: center;
}

.plan-form__interval-text {
  color: var(--color-text-primary);
  font-size: 26rpx;
  line-height: 36rpx;
  font-weight: 400;
}

.plan-form__followup-desc {
  color: var(--color-text-tertiary);
  font-size: 24rpx;
  line-height: 32rpx;
  font-weight: 400;
}

/* ===== 通知方式空态 ===== */
.plan-form__notify-empty {
  padding-top: 4rpx;
}

.plan-form__notify-empty-text {
  color: var(--color-text-tertiary);
  font-size: 28rpx;
  line-height: 40rpx;
}

/* ===== 保存按钮 ===== */
.plan-form__save {
  margin-top: 32rpx;
  height: 96rpx;
  box-sizing: border-box;
  border-radius: 9999px;
  background: var(--color-brand);
  display: flex;
  flex-direction: row;
  justify-content: center;
  align-items: center;
  gap: 16rpx;
}

.plan-form__save-text {
  color: var(--color-text-inverse);
  font-size: 32rpx;
  line-height: 48rpx;
  font-weight: $font-weight-strong;
}

/* ===== 平板/折叠屏断点（≥768px）=====
 * 在宽屏设备上 rpx 会过度放大，需将关键尺寸锁定为 px
 */
@media screen and (min-width: 768px) {
  .plan-form {
    gap: 12px;
  }
  .plan-form__heading {
    font-size: 18px;
    line-height: 24px;
    padding-bottom: 8px;
  }
  .plan-form__section {
    gap: 10px;
    padding: 16px;
    border-radius: 12px;
  }
  .plan-form__label {
    font-size: 16px;
    line-height: 24px;
  }
  .plan-form__label-row {
    gap: 4px;
  }
  .plan-form__label-hint {
    font-size: 14px;
    line-height: 20px;
  }
  .plan-form__label-sub {
    font-size: 14px;
    line-height: 20px;
  }
  .plan-form__subfield {
    gap: 8px;
    padding-top: 4px;
  }
  .plan-form__placeholder {
    font-size: 16px;
  }
  .plan-form__input {
    height: 44px;
    padding: 0 12px;
    border-radius: 8px;
    font-size: 16px;
    line-height: 44px;
  }
  .plan-form__limit-text {
    font-size: 12px;
    line-height: 16px;
    margin-top: 4px;
  }
  .plan-form__textarea {
    height: 88px;
    padding: 8px 12px;
    border-radius: 8px;
    font-size: 16px;
    line-height: 24px;
  }
  /* 选项按钮 */
  .plan-form__opt-row {
    gap: 8px;
  }
  .plan-form__opt {
    height: 38px;
    padding: 0 14px;
  }
  .plan-form__opt-text {
    font-size: 14px;
    line-height: 20px;
  }
  .plan-form__opt--sm {
    height: 30px;
    padding: 0 12px;
  }
  .plan-form__opt--sm .plan-form__opt-text {
    font-size: 13px;
    line-height: 18px;
  }
  /* 添加按钮 */
  .plan-form__add-btn {
    gap: 4px;
    height: 32px;
    padding: 0 14px;
  }
  .plan-form__add-btn-plus {
    font-size: 16px;
    line-height: 18px;
  }
  .plan-form__add-btn-text {
    font-size: 13px;
    line-height: 18px;
  }
  /* 日期选择 */
  .plan-form__date-range {
    gap: 8px;
  }
  .plan-form__date-separator {
    font-size: 14px;
    line-height: 20px;
  }
  .plan-form__picker-display {
    height: 44px;
    padding: 0 12px;
    border-radius: 8px;
  }
  .plan-form__picker-text {
    font-size: 16px;
    line-height: 21px;
  }
  /* 指定日期子配置 */
  .plan-form__date-list-head {
    gap: 8px;
  }
  .plan-form__repeat-dates {
    gap: 6px;
  }
  .plan-form__date-chip {
    gap: 4px;
  }
  .plan-form__repeat-date-text {
    font-size: 13px;
    line-height: 18px;
  }
  .plan-form__repeat-date-remove {
    font-size: 14px;
    line-height: 18px;
  }
  .plan-form__input--interval {
    margin-top: 2px;
  }
  /* 提醒时间 */
  .plan-form__time-block {
    gap: 8px;
    padding: 12px;
    border-radius: 10px;
  }
  .plan-form__time-row {
    gap: 8px;
    height: 40px;
  }
  .plan-form__time-picker-display {
    height: 40px;
    padding: 0 12px;
    border-radius: 8px;
  }
  .plan-form__time-picker-text {
    font-size: 16px;
    line-height: 21px;
  }
  .plan-form__time-delete {
    width: 32px;
    height: 40px;
  }
  .plan-form__time-delete-icon {
    width: 16px;
    height: 18px;
  }
  .plan-form__followup-row {
    gap: 8px;
  }
  .plan-form__followup-left {
    gap: 6px;
  }
  .plan-form__followup-chips {
    gap: 6px;
  }
  .plan-form__interval-display {
    height: 30px;
    padding: 0 12px;
  }
  .plan-form__interval-text {
    font-size: 13px;
    line-height: 18px;
  }
  .plan-form__followup-desc {
    font-size: 12px;
    line-height: 16px;
  }
  /* 通知方式空态 */
  .plan-form__notify-empty {
    padding-top: 2px;
  }
  .plan-form__notify-empty-text {
    font-size: 14px;
    line-height: 20px;
  }
  /* 保存按钮 */
  .plan-form__save {
    margin-top: 16px;
    height: 48px;
    gap: 8px;
  }
  .plan-form__save-text {
    font-size: 16px;
    line-height: 24px;
  }
}
</style>
