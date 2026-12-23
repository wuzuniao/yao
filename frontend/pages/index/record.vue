<template>
  <view :data-theme="themeKey" class="record-page">
    <NoticeButton :has-notification="hasNotification" />

    <view class="record-page__main">
      <view class="record-page__top">
        <!-- 粒度切换行：月 / 年 + 独立自定义按钮（左对齐），右侧「查记录」计划选择 -->
        <view class="record-page__tabs">
          <view class="record-page__tabs-left">
            <!-- 查记录选中计划后隐藏月/年胶囊，仅保留自定义按钮左对齐 -->
            <view v-if="!selectedPlan" class="record-page__tabs-group">
              <view
                class="record-page__tab"
                :class="{ 'record-page__tab--active': activeTab === 'month' }"
                @click="switchTab('month')"
              >
                <text
                  class="record-page__tab-text"
                  :class="{ 'record-page__tab-text--active': activeTab === 'month' }"
                >{{ $t('record.tabMonth') }}</text>
              </view>
              <view
                class="record-page__tab"
                :class="{ 'record-page__tab--active': activeTab === 'year' }"
                @click="switchTab('year')"
              >
                <text
                  class="record-page__tab-text"
                  :class="{ 'record-page__tab-text--active': activeTab === 'year' }"
                >{{ $t('record.tabYear') }}</text>
              </view>
            </view>
            <view
              class="record-page__custom-btn"
              :class="{ 'record-page__custom-btn--active': activeTab === 'custom' }"
              @click="switchTab('custom')"
            >
              <text
                class="record-page__custom-text"
                :class="{ 'record-page__custom-text--active': activeTab === 'custom' }"
              >{{ $t('record.tabCustom') }}</text>
            </view>
          </view>
          <!-- 查记录：默认显示「查记录」，点击展开当前时间范围内有打卡记录的计划（不限计划状态） -->
          <view class="record-page__filter">
            <view
              class="record-page__filter-btn"
              :class="{ 'record-page__filter-btn--active': selectedPlan !== null }"
              @click="togglePlanMenu"
            >
              <text
                class="record-page__filter-text"
                :class="{ 'record-page__filter-text--active': selectedPlan !== null }"
              >{{ currentPlanLabel }}</text>
              <view
                class="record-page__filter-caret"
                :class="{ 'record-page__filter-caret--active': selectedPlan !== null }"
              ></view>
            </view>
            <template v-if="showPlanMenu">
              <view class="record-page__filter-mask" @click="closePlanMenu"></view>
              <view class="record-page__filter-menu">
                <view class="record-page__filter-option" @click="selectPlan(null)">
                  <text
                    class="record-page__filter-option-text"
                    :class="{ 'record-page__filter-option-text--selected': selectedPlan === null }"
                  >{{ $t('record.filterDefault') }}</text>
                  <view v-if="selectedPlan === null" class="record-page__filter-option-dot"></view>
                </view>
                <scroll-view
                  scroll-y
                  class="record-page__filter-scroll"
                  :class="{ 'record-page__filter-scroll--limited': planOptions.length > 4 }"
                >
                  <view v-if="isLoadingPlans" class="record-page__filter-hint">
                    <text class="record-page__filter-hint-text">{{ $t('common.loading') }}</text>
                  </view>
                  <view v-else-if="hasPlanError" class="record-page__filter-hint" @click="loadPlanOptions">
                    <text class="record-page__filter-hint-text record-page__filter-hint-text--error">{{ $t('common.loadFailedRetry') }}</text>
                  </view>
                  <view v-else-if="planOptions.length === 0" class="record-page__filter-hint">
                    <text class="record-page__filter-hint-text">{{ $t('record.noPlanInRange') }}</text>
                  </view>
                  <template v-else>
                    <view
                      v-for="plan in planOptions"
                      :key="plan.plan_id"
                      class="record-page__filter-option"
                      @click="selectPlan(plan)"
                    >
                      <text
                        class="record-page__filter-option-text"
                        :class="{ 'record-page__filter-option-text--selected': selectedPlan && selectedPlan.plan_id === plan.plan_id }"
                      >{{ plan.plan_name }}</text>
                      <view
                        v-if="selectedPlan && selectedPlan.plan_id === plan.plan_id"
                        class="record-page__filter-option-dot"
                      ></view>
                    </view>
                  </template>
                </scroll-view>
              </view>
            </template>
          </view>
        </view>

        <!-- 统一的时间选择条：月 / 年 / 自定义均在卡片外，与年粒度同构 -->
        <view class="record-page__period">
          <!-- 月粒度：左右切换月份 + 年/月选择器 -->
          <template v-if="activeTab === 'month'">
            <view class="record-page__period-arrow-btn" @click="handlePrevMonth">
              <view class="record-page__period-arrow record-page__period-arrow--left"></view>
            </view>
            <view class="record-page__period-title-group">
              <picker mode="selector" :range="years" :value="yearIndex" @change="handleYearChange">
                <view class="record-page__period-title-picker">
                  <text class="record-page__period-title">{{ $t('record.year', { year: currentYear }) }}</text>
                </view>
              </picker>
              <picker mode="selector" :range="monthLabels" :value="monthIndex" @change="handleMonthChange">
                <view class="record-page__period-title-picker">
                  <text class="record-page__period-title">{{ monthLabels[monthIndex] }}</text>
                </view>
              </picker>
            </view>
            <view class="record-page__period-arrow-btn" @click="handleNextMonth">
              <view class="record-page__period-arrow record-page__period-arrow--right"></view>
            </view>
          </template>

          <!-- 年粒度：左右切换年份 + 年份选择器 -->
          <template v-else-if="activeTab === 'year'">
            <view class="record-page__period-arrow-btn" @click="handlePrevYear">
              <view class="record-page__period-arrow record-page__period-arrow--left"></view>
            </view>
            <picker mode="selector" :range="years" :value="yearIndex" @change="handleYearChange">
              <view class="record-page__period-title-picker">
                <text class="record-page__period-title">{{ $t('record.year', { year: currentYear }) }}</text>
              </view>
            </picker>
            <view class="record-page__period-arrow-btn" @click="handleNextYear">
              <view class="record-page__period-arrow record-page__period-arrow--right"></view>
            </view>
          </template>

          <!-- 自定义：显示当前区间，单击直接打开起止日期选择弹窗 -->
          <view v-else class="record-page__period-range" @click="openRangeDialog">
            <text class="record-page__period-range-text">{{ customRangeText }}</text>
          </view>
        </view>

        <!-- 月粒度：日历（标题时间选择已移至卡片外；查记录选中计划后被替换） -->
        <view v-if="!selectedPlan && activeTab === 'month'" class="record-page__calendar">
          <view class="record-page__calendar-weekdays">
            <text v-for="(w, i) in weekdays" :key="i" class="record-page__calendar-weekday">{{ w }}</text>
          </view>

          <view class="record-page__calendar-grid">
            <view
              v-for="(day, index) in calendarDays"
              :key="index"
              class="record-page__calendar-cell"
              @click="handleSelectDay(day)"
            >
              <template v-if="day">
                <view
                  v-if="day.isToday"
                  class="record-page__calendar-today"
                  :class="{ 'record-page__calendar-today--active': day.isSelected }"
                >
                  <text class="record-page__calendar-day-num record-page__calendar-day-num--selected">{{ day.date }}</text>
                </view>
                <view
                  v-else-if="day.isSelected"
                  class="record-page__calendar-selected"
                >
                  <text class="record-page__calendar-day-num record-page__calendar-day-num--selected">{{ day.date }}</text>
                </view>
                <text
                  v-else
                  class="record-page__calendar-day-num"
                >{{ day.date }}</text>
                <view v-if="day.checked" class="record-page__calendar-dot"></view>
              </template>
            </view>
          </view>
        </view>

        <!-- 年 / 自定义粒度，或「查记录」已选计划：计划图表 + 打卡明细 -->
        <template v-else>
          <view v-if="isLoadingStats" class="record-page__stats-loading">
            <text class="record-page__stats-tip">{{ $t('common.loading') }}</text>
          </view>
          <view v-else-if="hasStatsError" class="record-page__stats-error" @click="loadRangeStats">
            <text class="record-page__stats-error-text">{{ $t('common.loadFailedRetry') }}</text>
          </view>
          <template v-else>
            <!-- 总览卡片：所选时间段内计划数与逐计划打卡次数（查记录选中计划后隐藏） -->
            <view v-if="!selectedPlan" class="record-page__overview-card">
              <view class="record-page__card-head">
                <text class="record-page__card-title">{{ $t('record.overviewTitle') }}</text>
              </view>
              <view class="record-page__overview-summary">
                <view class="record-page__overview-metric">
                  <text class="record-page__overview-value">{{ rangeStats.plan_count }}</text>
                  <text class="record-page__overview-label">{{ $t('record.planCountLabel') }}</text>
                </view>
                <view class="record-page__overview-divider"></view>
                <view class="record-page__overview-metric">
                  <text class="record-page__overview-value">{{ rangeStats.checkin_count }}</text>
                  <text class="record-page__overview-label">{{ $t('record.checkinCountLabel') }}</text>
                </view>
              </view>
              <view v-if="rangeStats.plans.length > 0" class="record-page__overview-list">
                <view
                  v-for="(plan, index) in rangeStats.plans"
                  :key="plan.plan_id"
                  class="record-page__overview-item"
                  :class="{ 'record-page__overview-item--bordered': index < rangeStats.plans.length - 1 }"
                >
                  <view class="record-page__overview-plan">
                    <view
                      class="record-page__series-dot"
                      :class="'record-page__series--c' + ((index % chartColorCount) + 1)"
                    ></view>
                    <text class="record-page__overview-plan-name">{{ plan.plan_name }}</text>
                  </view>
                  <text class="record-page__overview-plan-count">{{ $t('record.countTimes', { count: plan.checkin_count }) }}</text>
                </view>
              </view>
              <text v-else class="record-page__stats-empty">{{ $t('record.noData') }}</text>
            </view>

            <!-- 趋势卡片：每个计划一张图表，计划内每个提醒时间点一条绿色系折线 -->
            <view v-if="rangeStats.plans.length === 0" class="record-page__trend-card">
              <view class="record-page__card-head">
                <text class="record-page__card-title">{{ selectedPlan ? selectedPlan.plan_name : $t('record.trendTitle') }}</text>
                <text class="record-page__card-note">{{ $t('record.trendNote') }}</text>
              </view>
              <view class="record-page__stats-empty">{{ $t('record.noData') }}</view>
            </view>
            <view v-for="chart in planCharts" :key="chart.plan_id" class="record-page__trend-card">
              <view class="record-page__card-head">
                <text class="record-page__card-title">{{ chart.plan_name }}</text>
                <text class="record-page__card-note">{{ $t('record.trendNote') }}</text>
              </view>
              <view class="record-page__legend">
                <view v-for="item in chart.legend" :key="item.plan_time_id" class="record-page__legend-item">
                  <view class="record-page__series-dot" :class="item.colorClass"></view>
                  <text class="record-page__legend-text">{{ item.text }}</text>
                </view>
              </view>
              <view class="record-page__chart">
                <view class="record-page__chart-y">
                  <text v-for="(label, index) in chart.yLabels" :key="'y' + index" class="record-page__chart-y-label">{{ label }}</text>
                </view>
                <view class="record-page__chart-main">
                  <view class="record-page__chart-plot">
                    <view
                      v-for="line in chartGridLines"
                      :key="'g' + line.top"
                      class="record-page__chart-grid"
                      :style="{ top: line.top }"
                    ></view>
                    <view
                      v-for="(seg, index) in chart.segments"
                      :key="'s' + index"
                      class="record-page__chart-seg"
                      :class="seg.colorClass"
                      :style="seg.style"
                    ></view>
                    <view
                      v-for="(dot, index) in chart.dots"
                      :key="'d' + index"
                      class="record-page__chart-dot"
                      :class="dot.colorClass"
                      :style="dot.style"
                    ></view>
                  </view>
                  <view class="record-page__chart-x">
                    <text
                      v-for="(label, index) in xAxisLabels"
                      :key="'x' + index"
                      class="record-page__chart-x-label"
                      :style="{ left: label.left }"
                    >{{ label.text }}</text>
                  </view>
                </view>
              </view>
            </view>
          </template>

          <!-- 「查记录」已选计划：图表后的打卡明细（按时间倒序、每天一组、触底懒加载） -->
          <view v-if="selectedPlan" class="record-page__detail-card">
            <view class="record-page__detail-head">
              <view class="record-page__list-header">
                <view class="record-page__list-icon"></view>
                <text class="record-page__list-title">{{ $t('record.detailTitle') }}</text>
              </view>
              <text v-if="planDetailTotal > 0" class="record-page__detail-total">{{ $t('record.countTimes', { count: planDetailTotal }) }}</text>
            </view>

            <!-- 首屏加载中 -->
            <view v-if="isLoadingDetails" class="record-page__list-loading">
              <text class="record-page__list-loading-text">{{ $t('common.loading') }}</text>
            </view>
            <!-- 首屏加载失败：点击重试 -->
            <view v-else-if="hasDetailsError" class="record-page__list-error" @click="loadPlanDetails(true)">
              <text class="record-page__list-error-text">{{ $t('common.loadFailedRetry') }}</text>
            </view>
            <!-- 无明细 -->
            <view v-else-if="planDetailGroups.length === 0" class="record-page__stats-empty">{{ $t('record.noData') }}</view>
            <!-- 按日分组的打卡明细 -->
            <view v-else class="record-page__detail-groups">
              <view v-for="group in planDetailGroups" :key="group.date" class="record-page__detail-group">
                <text class="record-page__detail-date">{{ group.dateText }}</text>
                <view class="record-page__detail-items">
                  <view
                    v-for="(item, index) in group.items"
                    :key="item.id"
                    class="record-page__detail-item"
                    :class="{ 'record-page__detail-item--bordered': index < group.items.length - 1 }"
                  >
                    <view class="record-page__detail-item-marker">
                      <view class="record-page__list-item-dot record-page__list-item-dot--completed"></view>
                    </view>
                    <view class="record-page__detail-item-content">
                      <text class="record-page__detail-item-time">{{ formatActualTime(item.actual_time) }}</text>
                      <text v-if="item.notification_time" class="record-page__detail-item-remind">{{ $t('record.detailRemind', { time: item.notification_time }) }}</text>
                    </view>
                  </view>
                </view>
              </view>
              <!-- 懒加载下一页状态 -->
              <view v-if="isLoadingMoreDetails" class="record-page__detail-foot">
                <text class="record-page__detail-foot-text">{{ $t('common.loading') }}</text>
              </view>
              <view v-else-if="hasMoreDetailsError" class="record-page__detail-foot" @click="loadPlanDetails(false)">
                <text class="record-page__detail-foot-text record-page__detail-foot-text--error">{{ $t('common.loadFailedRetry') }}</text>
              </view>
              <view v-else-if="!hasMoreDetails" class="record-page__detail-foot">
                <text class="record-page__detail-foot-text">{{ $t('record.noMoreDetails') }}</text>
              </view>
            </view>
          </view>
        </template>
      </view>

      <!-- 月粒度：当天打卡详情卡片（点击有打卡记录的日期时显示；查记录选中计划后隐藏） -->
      <view v-if="!selectedPlan && activeTab === 'month' && selectedDayDetail" class="record-page__list">
        <view class="record-page__list-header">
          <view class="record-page__list-icon"></view>
          <text class="record-page__list-title">{{ selectedDateText }}</text>
        </view>

        <!-- 加载中状态：异步查询数据库时显示视觉反馈 -->
        <view v-if="isLoadingDay" class="record-page__list-loading">
          <text class="record-page__list-loading-text">{{ $t('common.loading') }}</text>
        </view>
        <!-- 加载失败状态：点击重试重新发起查询 -->
        <view v-else-if="hasLoadError" class="record-page__list-error" @click="retryLoadDay">
          <text class="record-page__list-error-text">{{ $t('common.loadFailedRetry') }}</text>
        </view>
        <!-- 有数据：列出当天所有打卡记录 -->
        <view v-else-if="dayRecords.length > 0" class="record-page__list-items">
          <view
            v-for="(item, index) in dayRecords"
            :key="index"
            class="record-page__list-item"
            :class="{ 'record-page__list-item--bordered': index < dayRecords.length - 1 }"
          >
            <view class="record-page__list-item-marker">
              <view
                class="record-page__list-item-dot"
                :class="{ 'record-page__list-item-dot--completed': item.checked }"
              ></view>
            </view>
            <view class="record-page__list-item-content">
              <view class="record-page__list-item-time-row">
                <text class="record-page__list-item-time">{{ item.notification_time }}</text>
                <text v-if="item.is_cross_day" class="record-page__list-item-cross-tag">{{ $t('record.crossDayTag') }}</text>
                <text v-if="item.checked && item.first_actual_time" class="record-page__list-item-actual-time">→ {{ formatActualTime(item.first_actual_time) }}</text>
                <text v-if="item.checked && item.last_actual_time && item.last_actual_time !== item.first_actual_time" class="record-page__list-item-actual-time">→ {{ formatActualTime(item.last_actual_time) }}</text>
                <text v-if="item.checkin_count > 2" class="record-page__list-item-count">{{ $t('record.countTimes', { count: item.checkin_count }) }}</text>
              </view>
              <text class="record-page__list-item-name">{{ item.plan_name }}</text>
              <text v-if="item.plan_remark" class="record-page__list-item-remark">{{ item.plan_remark }}</text>
            </view>
            <image
              v-if="item.checked"
              class="record-page__list-item-check"
              :src="jiluWc"
              mode="aspectFit"
            />
          </view>
        </view>
      </view>
    </view>

    <BottomNav active="record" />

    <!-- 自定义区间选择弹窗（默认最近三个月，确认后重载报表） -->
    <view v-if="showRangeDialog" class="record-page__range-mask" @click="closeRangeDialog">
      <view class="record-page__range-dialog" @click.stop>
        <text class="record-page__range-title">{{ $t('record.rangeTitle') }}</text>
        <view class="record-page__range-row">
          <text class="record-page__range-label">{{ $t('record.rangeStart') }}</text>
          <picker
            mode="date"
            :value="rangeDraftStart"
            :start="rangeMinDate"
            :end="todayValue"
            @change="handleRangeStartChange"
          >
            <view class="record-page__range-picker">
              <text class="record-page__range-value">{{ rangeDraftStart }}</text>
            </view>
          </picker>
        </view>
        <view class="record-page__range-row">
          <text class="record-page__range-label">{{ $t('record.rangeEnd') }}</text>
          <picker
            mode="date"
            :value="rangeDraftEnd"
            :start="rangeMinDate"
            :end="todayValue"
            @change="handleRangeEndChange"
          >
            <view class="record-page__range-picker">
              <text class="record-page__range-value">{{ rangeDraftEnd }}</text>
            </view>
          </picker>
        </view>
        <view class="record-page__range-actions">
          <view class="record-page__range-btn record-page__range-btn--cancel" @click="closeRangeDialog">
            <text class="record-page__range-btn-text">{{ $t('common.cancel') }}</text>
          </view>
          <view class="record-page__range-btn record-page__range-btn--ok" @click="confirmRange">
            <text class="record-page__range-btn-text record-page__range-btn-text--ok">{{ $t('common.confirm') }}</text>
          </view>
        </view>
      </view>
    </view>
  </view>
</template>

<script setup>
/**
 * 打卡记录页（record.vue）
 * --------------------------------------------------------------------------
 * 功能：按粒度展示打卡记录（月历明细 / 年报 / 自定义区间报表）
 *  - 顶部通知按钮（NoticeButton）
 *  - 粒度切换行：月 / 年 Tab + 独立「自定义」按钮（左对齐）+ 右侧「查记录」计划选择按钮
 *    （默认显示「查记录」，点击展开当前时间范围内有打卡记录的计划，不限计划状态）
 *  - 查记录（选中计划后）：下方内容替换为当前计划图表 + 打卡明细
 *    - 计划图表：所选时间段内该计划每个提醒时间点一条绿色系折线
 *    - 打卡明细：每次实际打卡一条，按打卡时间倒序（离当前时间越近越靠前），
 *      每天一组、组间留白；触底分页懒加载（onReachBottom）
 *  - 月粒度：
 *    - 年份选择器（picker，默认当前年份）
 *    - 月份选择器（picker，默认当前月份）
 *    - 动态生成当月日期（含月初前空格占位）
 *    - 已打卡日期下方显示小绿点
 *    - 点击日期选中，点击有打卡记录的日期显示详情卡片
 *  - 年 / 自定义粒度（数据来自 GET /api/v1/checkins/range）：
 *    - 年粒度支持年份 picker 与左右箭头切换，自定义区间默认最近三个月
 *    - 总览卡片：所选时间段内的打卡计划数与逐计划打卡次数
 *    - 趋势卡片：每个计划一张图表，横轴日期、纵轴当日打卡时间（HH:MM），
 *      计划内每个提醒时间点一条绿色系折线
 *  - 当日明细：列出当天所有有效计划（在打卡日期范围内）的提醒时间及打卡状态
 *    - 页面加载时（onShow）自动查询并展示当天打卡详情（仅当已登录且查看当前月份时）
 *    - 其他日期需用户点击日期单元格才触发查询
 *    - 加载中显示"加载中..."，加载失败显示"加载失败，点击重试"
 *    - 无计划时不显示明细卡片
 *    - 已打卡：绿点 + 提醒时间 + 首次/末次打卡时间（→ HH:MM，绿色小字）+ 次数>2时显示"共N次" + 计划名称/备注 + jilu_wc.png 图标
 *    - 未打卡：灰点 + 提醒时间 + 计划名称/备注（无图标）
 *    - 跨天补打行（is_cross_day）：前一日末次提醒在查看日凌晨的补打记录，置顶展示并带"昨日补打"标签
 *  - 底部固定导航栏（BottomNav），当前激活项为"记录"
 */
import { ref, computed, nextTick, getCurrentInstance } from 'vue'
import { onShow, onReachBottom } from '@dcloudio/uni-app'
import NoticeButton from '../../components/NoticeButton.vue'
import BottomNav from '../../components/BottomNav.vue'
import { useUserStore } from '../../store/modules/user'
import { useLanguageStore } from '../../store/modules/language'
import {
  listMonthCheckins,
  listDayCheckins,
  getRangeStats,
  listRangePlans,
  listPlanRecords
} from '../../api/modules/checkin'
import jiluWcIcon from '../../assets/images/jilu_wc.png'
import { useThemeIcon } from '../../composables/useThemeIcon'
import { useShare } from '../../composables/useShare'
import { t, tm } from '../../locale'

// jilu_wc 图标按当前主题换色（green 用原图，其余主题用 static/theme-icons 产物）
const jiluWc = useThemeIcon('jilu_wc.png', jiluWcIcon)

useShare({ title: t('share.record') })

// 星期标题（来自语言包，随语言切换）
const languageStore = useLanguageStore()
// 读取 languageStore.current 建立响应式依赖，确保切换语言时 tm 取词即时更新
const weekdays = computed(() => {
  void languageStore.current
  return tm('record.weekdays')
})
// 月份展示标签（来自语言包，随语言切换：中文「1月」…/ 英文「Jan」…）
const monthLabels = computed(() => {
  void languageStore.current
  return tm('record.monthLabels')
})

const userStore = useUserStore()

// 当前显示的年份和月份（默认当前）
const now = new Date()
const currentYear = ref(now.getFullYear())
const currentMonth = ref(now.getMonth() + 1)

// 年份选择器数据（2020-2040，共21年）
const years = ref([...Array(21)].map((_, i) => 2020 + i))
const yearIndex = computed(() => years.value.indexOf(currentYear.value))

// 月份选择器数据（1-12，用于索引与查询）
const months = ref([...Array(12)].map((_, i) => i + 1))
const monthIndex = computed(() => months.value.indexOf(currentMonth.value))

// ===== 粒度切换（月 / 年 / 自定义） =====
// 当前粒度：month=月历明细，year=年报，custom=自定义区间
const activeTab = ref('month')
// 折线颜色档位数量（与 global.scss 的 --color-chart-1..8 对应）
const chartColorCount = 8

// ===== 右上角「查记录」计划选择（默认查记录视图） =====
// 选中的计划对象 { plan_id, plan_name }；null=未选，显示默认「查记录」视图
const selectedPlan = ref(null)
// 计划下拉菜单展开状态
const showPlanMenu = ref(false)
// 当前时间范围内有打卡记录的可选计划（不限计划状态）
const planOptions = ref([])
const isLoadingPlans = ref(false)
const hasPlanError = ref(false)
// 计划列表请求序号：快速切换时段时丢弃过期响应
let planOptionsSeq = 0
// 下拉按钮文案：默认「查记录」，选中计划后显示计划名称
const currentPlanLabel = computed(() => {
  void languageStore.current
  return selectedPlan.value ? selectedPlan.value.plan_name : t('record.filterDefault')
})

// 自定义区间（默认最近三个月；结束日期不超过今天）
const todayValue = formatDateValue(new Date())
const customEnd = ref(todayValue)
const customStart = ref(addMonths(todayValue, -3))

// 自定义区间选择弹窗（草稿值，确定后才写回 customStart/customEnd）
const showRangeDialog = ref(false)
const rangeDraftStart = ref(customStart.value)
const rangeDraftEnd = ref(customEnd.value)
const rangeMinDate = '2000-01-01'

// 年/自定义粒度的区间报表数据与加载状态
const rangeStats = ref(createEmptyRangeStats())
const isLoadingStats = ref(false)
const hasStatsError = ref(false)
// 请求序号：快速切换粒度/区间时丢弃过期响应
let statsRequestSeq = 0

// 图表绘图区实测尺寸（px，纯 CSS 折线定位基准）
const chartWidth = ref(0)
const chartHeight = ref(0)
const instance = getCurrentInstance()

// 当月有打卡记录的日期列表（从数据库加载）
const checkedDays = ref([])
// 当前选中的日期（day of month）
const selectedDay = ref(null)
// 当天打卡详情记录列表
const dayRecords = ref([])
// 是否正在加载当日打卡详情（加载中显示"加载中..."反馈）
const isLoadingDay = ref(false)
// 当日打卡详情加载是否失败（失败时显示"加载失败，点击重试"）
const hasLoadError = ref(false)

// ===== 查记录：计划打卡明细（懒加载分页，按时间倒序、每天一组） =====
const planDetails = ref([])
const planDetailTotal = ref(0)
// 已加载到的页码（0=尚未加载）
const planDetailPage = ref(0)
const hasMoreDetails = ref(false)
const isLoadingDetails = ref(false)
const isLoadingMoreDetails = ref(false)
const hasDetailsError = ref(false)
// 懒加载下一页失败状态（底部显示点击重试）
const hasMoreDetailsError = ref(false)
// 明细请求序号：切换计划/时段时丢弃过期响应
let detailsRequestSeq = 0
const DETAIL_PAGE_SIZE = 20

// 是否显示详情卡片（选中日期后显示；无计划时隐藏整张卡片）
const selectedDayDetail = computed(() => {
  if (selectedDay.value === null) return false
  // 加载中或加载失败时显示卡片（展示加载/错误状态）
  if (isLoadingDay.value || hasLoadError.value) return true
  // 加载完成且无数据（无计划）时隐藏卡片
  return dayRecords.value.length > 0
})

// 选中日期的标题文本
const selectedDateText = computed(() => {
  if (selectedDay.value === null) return ''
  void languageStore.current // 建立语言依赖，切换语言时即时更新
  return t('record.selectedDate', {
    month: currentMonth.value,
    monthName: monthLabels.value[currentMonth.value - 1],
    day: selectedDay.value,
    year: currentYear.value
  })
})

// 动态生成日历日期（含月初前空格占位）
const calendarDays = computed(() => {
  const firstDayOfWeek = new Date(currentYear.value, currentMonth.value - 1, 1).getDay()  // 0=周日
  const daysInMonth = new Date(currentYear.value, currentMonth.value, 0).getDate()
  const today = new Date()
  const isCurrentMonthToday =
    today.getFullYear() === currentYear.value && today.getMonth() + 1 === currentMonth.value
  const todayDate = today.getDate()

  const days = []
  // 月初前的空格占位
  for (let i = 0; i < firstDayOfWeek; i++) {
    days.push(null)
  }
  // 当月日期
  for (let d = 1; d <= daysInMonth; d++) {
    days.push({
      date: d,
      isToday: isCurrentMonthToday && d === todayDate,
      isSelected: d === selectedDay.value,
      checked: checkedDays.value.includes(d),
    })
  }
  return days
})

// ===== 区间报表（年 / 自定义 / 查记录月区间图表共用） =====

// 当前粒度对应的查询区间（查记录模式下月粒度也参与计划图表与明细查询）
const activeRange = computed(() => {
  if (activeTab.value === 'month') {
    const start = `${currentYear.value}-${String(currentMonth.value).padStart(2, '0')}-01`
    const end = formatDateValue(new Date(currentYear.value, currentMonth.value, 0))
    return { start, end }
  }
  if (activeTab.value === 'year') {
    return { start: `${currentYear.value}-01-01`, end: `${currentYear.value}-12-31` }
  }
  return { start: customStart.value, end: customEnd.value }
})

// 区间天数（含首尾；用于横轴按日期等间距布点）
const rangeDays = computed(() => daysBetween(activeRange.value.start, activeRange.value.end) + 1)

// 自定义区间文案（时间选择条与弹窗共用）
const customRangeText = computed(() => {
  void languageStore.current
  return t('record.rangeText', { start: customStart.value, end: customEnd.value })
})

// 单个计划图表的纵轴时间范围：按该计划全部折线数据点的当日分钟数自适应（上下留白，最小跨度 2 小时）
function computeYDomain(seriesList) {
  const minutes = []
  for (const series of seriesList) {
    for (const point of series.points) {
      minutes.push(point.minutes)
    }
  }
  if (minutes.length === 0) return { min: 0, max: 120 }
  let min = Math.min(...minutes)
  let max = Math.max(...minutes)
  const padding = Math.max(30, Math.round((max - min) * 0.15))
  min = Math.max(0, Math.floor((min - padding) / 15) * 15)
  max = Math.min(1440, Math.ceil((max + padding) / 15) * 15)
  if (max - min < 120) {
    const center = Math.round((min + max) / 2 / 15) * 15
    min = Math.max(0, center - 60)
    max = Math.min(1440, min + 120)
    if (max - min < 120) min = Math.max(0, max - 120)
  }
  return { min, max }
}

// 纵轴刻度文案（上→下 5 档，HH:MM）
function computeYAxisLabels(domain) {
  const labels = []
  for (let i = 0; i < 5; i++) {
    labels.push(formatMinutes(Math.round(domain.max - ((domain.max - domain.min) * i) / 4)))
  }
  return labels
}

// 横轴日期标签（最多 7 个，按日期等间距采样）
const xAxisLabels = computed(() => {
  const days = rangeDays.value
  if (days <= 0) return []
  const labels = []
  const maxLabels = 7
  for (let i = 0; i < maxLabels; i++) {
    const index = days === 1 ? 0 : Math.round((i * (days - 1)) / (maxLabels - 1))
    if (labels.some((item) => item.index === index)) continue
    labels.push({
      index,
      left: `${(((index + 0.5) / days) * 100).toFixed(2)}%`,
      text: formatMonthDay(addDaysToDateStr(activeRange.value.start, index))
    })
  }
  return labels
})

// 图表横向网格线（5 条，含上下边框）
const chartGridLines = [{ top: '0%' }, { top: '25%' }, { top: '50%' }, { top: '75%' }, { top: '100%' }]

// 每个计划一张趋势图：图例/纵轴/折线段/数据点（计划内每个提醒时间点一条折线）
// 折线段：相邻数据点用旋转线段连接（纯 CSS，规避小程序 canvas 原生层滚动漂移）
const planCharts = computed(() => {
  const width = chartWidth.value
  const height = chartHeight.value
  const days = rangeDays.value
  const rangeStart = activeRange.value.start
  return rangeStats.value.plans.map((plan) => {
    const seriesList = plan.series || []
    const domain = computeYDomain(seriesList)
    const span = Math.max(1, domain.max - domain.min)
    const totalPoints = seriesList.reduce((sum, series) => sum + series.points.length, 0)
    // 点过多时仅保留折线；单点序列仍补圆点，避免该时间点在图中完全不可见
    const showAllDots = totalPoints <= 240
    const legend = []
    const segments = []
    const dots = []
    seriesList.forEach((series, seriesIndex) => {
      const colorClass = `record-page__series--c${(seriesIndex % chartColorCount) + 1}`
      legend.push({
        plan_time_id: series.plan_time_id,
        colorClass,
        text: series.notification_time
      })
      if (width <= 0 || height <= 0 || days <= 0) return
      const points = series.points.map((point) => ({
        x: ((daysBetween(rangeStart, point.date) + 0.5) / days) * width,
        y: (1 - (point.minutes - domain.min) / span) * height
      }))
      for (let i = 0; i < points.length - 1; i++) {
        const dx = points[i + 1].x - points[i].x
        const dy = points[i + 1].y - points[i].y
        const length = Math.sqrt(dx * dx + dy * dy)
        const angle = (Math.atan2(dy, dx) * 180) / Math.PI
        segments.push({
          colorClass,
          style: `left:${points[i].x.toFixed(1)}px;top:${(points[i].y - 1.5).toFixed(1)}px;width:${length.toFixed(1)}px;transform:rotate(${angle.toFixed(2)}deg);`
        })
      }
      if (!showAllDots && points.length > 1) return
      for (const point of points) {
        dots.push({
          colorClass,
          style: `left:${(point.x - 4).toFixed(1)}px;top:${(point.y - 4).toFixed(1)}px;`
        })
      }
    })
    return {
      plan_id: plan.plan_id,
      plan_name: plan.plan_name,
      legend,
      yLabels: computeYAxisLabels(domain),
      segments,
      dots
    }
  })
})

// 查记录打卡明细按日分组（明细本身按时间倒序，相邻同日期合为一组）
const planDetailGroups = computed(() => {
  void languageStore.current
  const groups = []
  for (const item of planDetails.value) {
    const dateKey = item.actual_time ? item.actual_time.slice(0, 10) : ''
    let group = groups.length > 0 ? groups[groups.length - 1] : null
    if (!group || group.date !== dateKey) {
      group = { date: dateKey, dateText: formatDetailDate(dateKey), items: [] }
      groups.push(group)
    }
    group.items.push(item)
  }
  return groups
})

// ===== 数据加载 =====

// 加载当月打卡记录（获取有打卡的日期列表）
async function loadMonthCheckins() {
  if (!userStore.userInfo) {
    checkedDays.value = []
    return
  }
  try {
    const res = await listMonthCheckins(currentYear.value, currentMonth.value)
    if (res.code === 0 && res.data) {
      checkedDays.value = res.data.checked_days || []
    }
  } catch (e) {
    console.warn('加载月度打卡记录失败', e)
    checkedDays.value = []
  }
}

// 加载某天的打卡详情（含加载状态与错误处理，异步不阻塞界面）
async function loadDayCheckins(day) {
  if (!userStore.userInfo) return
  const dateStr = `${currentYear.value}-${String(currentMonth.value).padStart(2, '0')}-${String(day).padStart(2, '0')}`
  isLoadingDay.value = true
  hasLoadError.value = false
  try {
    const res = await listDayCheckins(dateStr)
    if (res.code === 0 && res.data) {
      dayRecords.value = res.data
    } else {
      dayRecords.value = []
    }
  } catch (e) {
    // 数据库连接或查询异常：记录日志并标记失败状态，界面显示重试入口
    console.warn('加载当日打卡详情失败', e)
    dayRecords.value = []
    hasLoadError.value = true
  } finally {
    isLoadingDay.value = false
  }
}

// 重试加载当日打卡详情（加载失败时用户点击重试触发）
function retryLoadDay() {
  if (selectedDay.value !== null) {
    loadDayCheckins(selectedDay.value)
  }
}

// ===== 区间报表加载（年 / 自定义） =====

// 空报表结构（加载失败/未登录时占位）
function createEmptyRangeStats() {
  return { start_date: '', end_date: '', plan_count: 0, checkin_count: 0, plans: [] }
}

// 加载当前粒度的区间报表（年 / 自定义，或查记录选中计划后的计划图表）
async function loadRangeStats() {
  if (activeTab.value === 'month' && !selectedPlan.value) return
  if (!userStore.userInfo) {
    rangeStats.value = createEmptyRangeStats()
    isLoadingStats.value = false
    hasStatsError.value = false
    chartWidth.value = 0
    chartHeight.value = 0
    return
  }
  const { start, end } = activeRange.value
  const seq = ++statsRequestSeq
  isLoadingStats.value = true
  hasStatsError.value = false
  chartWidth.value = 0
  chartHeight.value = 0
  try {
    const res = await getRangeStats(start, end, selectedPlan.value ? selectedPlan.value.plan_id : null)
    if (seq !== statsRequestSeq) return
    if (res.code === 0 && res.data) {
      rangeStats.value = res.data
    } else {
      throw new Error('统计数据异常')
    }
  } catch (e) {
    if (seq !== statsRequestSeq) return
    console.warn('加载区间打卡统计失败', e)
    rangeStats.value = createEmptyRangeStats()
    hasStatsError.value = true
  } finally {
    if (seq === statsRequestSeq) {
      isLoadingStats.value = false
      // 等视图渲染完成后再测量图表容器（否则宽高均为 0）；
      // 小程序 setData 提交存在延迟，补一次延迟测量兜底
      await nextTick()
      setTimeout(measureChart, 80)
      setTimeout(measureChart, 320)
    }
  }
}

// 测量趋势图绘图区尺寸（H5 用 DOM，小程序/App 用 createSelectorQuery）
function measureChart() {
  // #ifdef H5
  const el = document.querySelector('.record-page__chart-plot')
  if (el && el.clientWidth > 0 && el.clientHeight > 0) {
    chartWidth.value = el.clientWidth
    chartHeight.value = el.clientHeight
  }
  // #endif
  // #ifndef H5
  uni.createSelectorQuery()
    .in(instance.proxy)
    .select('.record-page__chart-plot')
    .boundingClientRect((rect) => {
      if (rect && rect.width > 0 && rect.height > 0) {
        chartWidth.value = rect.width
        chartHeight.value = rect.height
      }
    })
    .exec()
  // #endif
}

// ===== 工具函数 =====

// 日期对象 → YYYY-MM-DD（本地时间，避免 toISOString 的时区偏移）
function formatDateValue(dateObj) {
  const year = dateObj.getFullYear()
  const month = String(dateObj.getMonth() + 1).padStart(2, '0')
  const day = String(dateObj.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

// 日期字符串加减月份（日超出月末时收敛到月末）
function addMonths(dateStr, months) {
  const [year, month, day] = dateStr.split('-').map(Number)
  const target = new Date(year, month - 1 + months, 1)
  const lastDay = new Date(target.getFullYear(), target.getMonth() + 1, 0).getDate()
  target.setDate(Math.min(day, lastDay))
  return formatDateValue(target)
}

// 日期字符串加减天数
function addDaysToDateStr(dateStr, days) {
  const [year, month, day] = dateStr.split('-').map(Number)
  return formatDateValue(new Date(year, month - 1, day + days))
}

// 日期字符串 → UTC 毫秒（用于纯天数差计算，避免夏令时影响）
function dateStrToUtc(dateStr) {
  const [year, month, day] = dateStr.split('-').map(Number)
  return Date.UTC(year, month - 1, day)
}

// 两个日期字符串相差天数（end - start）
function daysBetween(startStr, endStr) {
  return Math.round((dateStrToUtc(endStr) - dateStrToUtc(startStr)) / 86400000)
}

// 当日分钟数 → HH:MM
function formatMinutes(minutes) {
  const hour = Math.floor(minutes / 60)
  const minute = minutes % 60
  return `${String(hour).padStart(2, '0')}:${String(minute).padStart(2, '0')}`
}

// 日期字符串 → M/D
function formatMonthDay(dateStr) {
  const [, month, day] = dateStr.split('-').map(Number)
  return `${month}/${day}`
}

// 格式化实际打卡时间（ISO 字符串 → HH:MM）
// 后端返回上海时间字符串（如 "2026-07-02T14:30:00"），直接提取 HH:MM 部分
// 避免使用 new Date() 产生时区转换
function formatActualTime(isoStr) {
  if (!isoStr) return ''
  const match = isoStr.match(/T(\d{2}:\d{2})/)
  return match ? match[1] : ''
}

// 明细分组日期文案：YYYY-MM-DD → 本地化日期（如 2026年12月23日 / Dec 23, 2026）
function formatDetailDate(dateKey) {
  const [year, month, day] = dateKey.split('-').map(Number)
  if (!year || !month || !day) return dateKey
  return t('record.detailDate', {
    year,
    month,
    day,
    monthName: monthLabels.value[month - 1]
  })
}

// ===== 事件处理 =====

// 切换粒度（月 / 年 / 自定义）
function switchTab(tab) {
  if (activeTab.value === tab) return
  activeTab.value = tab
  if (selectedPlan.value) {
    loadPlanView()
    return
  }
  if (tab === 'month') {
    loadMonthCheckins()
    // 保留上次选中的日期；首次进入当月视图时自动选中今天（与 onShow 行为一致）
    if (userStore.userInfo && selectedDay.value === null) {
      const today = new Date()
      if (currentYear.value === today.getFullYear() && currentMonth.value === today.getMonth() + 1) {
        selectedDay.value = today.getDate()
        loadDayCheckins(today.getDate())
      }
    }
  } else {
    loadRangeStats()
  }
}

// 展开 / 收起计划选择菜单（展开时按当前时间范围刷新可选计划）
function togglePlanMenu() {
  if (showPlanMenu.value) {
    showPlanMenu.value = false
    return
  }
  showPlanMenu.value = true
  loadPlanOptions()
}

// 关闭计划选择菜单（点击遮罩）
function closePlanMenu() {
  showPlanMenu.value = false
}

// 加载当前时间范围内有打卡记录的可选计划（不限计划状态）
async function loadPlanOptions() {
  if (!userStore.userInfo) {
    planOptions.value = []
    hasPlanError.value = false
    isLoadingPlans.value = false
    return
  }
  const seq = ++planOptionsSeq
  isLoadingPlans.value = true
  hasPlanError.value = false
  planOptions.value = []
  const { start, end } = activeRange.value
  try {
    const res = await listRangePlans(start, end)
    if (seq !== planOptionsSeq) return
    if (res.code === 0 && res.data) {
      planOptions.value = res.data.plans || []
    } else {
      planOptions.value = []
      hasPlanError.value = true
    }
  } catch (e) {
    if (seq !== planOptionsSeq) return
    console.warn('加载可选计划失败', e)
    planOptions.value = []
    hasPlanError.value = true
  } finally {
    if (seq === planOptionsSeq) {
      isLoadingPlans.value = false
    }
  }
}

// 选择计划（null 时恢复默认「查记录」视图）
function selectPlan(plan) {
  showPlanMenu.value = false
  const nextPlanId = plan ? plan.plan_id : null
  const currentPlanId = selectedPlan.value ? selectedPlan.value.plan_id : null
  if (nextPlanId === currentPlanId) return
  selectedPlan.value = plan
  if (plan) {
    loadPlanView()
  } else {
    detailsRequestSeq += 1
    clearPlanDetails()
    isLoadingDetails.value = false
    isLoadingMoreDetails.value = false
    restoreDefaultView()
  }
}

// 加载计划视图：当前计划的区间图表 + 首屏打卡明细
function loadPlanView() {
  loadRangeStats()
  loadPlanDetails(true)
}

// 恢复默认「查记录」视图数据（月粒度重载月历与当日详情）
function restoreDefaultView() {
  if (activeTab.value === 'month') {
    loadMonthCheckins()
    if (userStore.userInfo && selectedDay.value !== null) {
      loadDayCheckins(selectedDay.value)
    }
  } else {
    loadRangeStats()
  }
}

// 清空明细列表与分页状态
function clearPlanDetails() {
  planDetails.value = []
  planDetailTotal.value = 0
  planDetailPage.value = 0
  hasMoreDetails.value = false
  hasDetailsError.value = false
  hasMoreDetailsError.value = false
}

// 加载计划打卡明细（reset=true 重新加载第一页，false 懒加载下一页）
async function loadPlanDetails(reset = false) {
  const plan = selectedPlan.value
  if (!plan || !userStore.userInfo) return
  if (!reset && (isLoadingDetails.value || isLoadingMoreDetails.value || !hasMoreDetails.value)) return
  const page = reset ? 1 : planDetailPage.value + 1
  const { start, end } = activeRange.value
  const seq = reset ? ++detailsRequestSeq : detailsRequestSeq
  if (reset) {
    clearPlanDetails()
    isLoadingDetails.value = true
    isLoadingMoreDetails.value = false
  } else {
    isLoadingMoreDetails.value = true
    hasMoreDetailsError.value = false
  }
  try {
    const res = await listPlanRecords(plan.plan_id, start, end, page, DETAIL_PAGE_SIZE)
    if (seq !== detailsRequestSeq) return
    if (res.code === 0 && res.data) {
      const items = res.data.items || []
      planDetails.value = reset ? items : planDetails.value.concat(items)
      planDetailTotal.value = res.data.total || 0
      hasMoreDetails.value = !!res.data.has_more
      planDetailPage.value = page
    } else if (reset) {
      hasDetailsError.value = true
    } else {
      hasMoreDetailsError.value = true
    }
  } catch (e) {
    if (seq !== detailsRequestSeq) return
    console.warn('加载计划打卡明细失败', e)
    if (reset) {
      hasDetailsError.value = true
    } else {
      hasMoreDetailsError.value = true
    }
  } finally {
    if (seq === detailsRequestSeq) {
      isLoadingDetails.value = false
      isLoadingMoreDetails.value = false
    }
  }
}

// 年份选择
function handleYearChange(e) {
  const idx = e.detail.value
  currentYear.value = years.value[idx]
  // 年份变化后原选中的日期/明细已不属于当前月历，清空避免展示旧数据
  selectedDay.value = null
  dayRecords.value = []
  if (selectedPlan.value) {
    loadPlanView()
    return
  }
  if (activeTab.value === 'year') {
    loadRangeStats()
    return
  }
  loadMonthCheckins()
}

// 上一年（年粒度）
function handlePrevYear() {
  if (currentYear.value <= years.value[0]) return
  currentYear.value -= 1
  selectedDay.value = null
  dayRecords.value = []
  if (selectedPlan.value) {
    loadPlanView()
  } else {
    loadRangeStats()
  }
}

// 下一年（年粒度）
function handleNextYear() {
  if (currentYear.value >= years.value[years.value.length - 1]) return
  currentYear.value += 1
  selectedDay.value = null
  dayRecords.value = []
  if (selectedPlan.value) {
    loadPlanView()
  } else {
    loadRangeStats()
  }
}

// 打开自定义区间弹窗（草稿从当前区间带入）
function openRangeDialog() {
  rangeDraftStart.value = customStart.value
  rangeDraftEnd.value = customEnd.value
  showRangeDialog.value = true
}

// 关闭自定义区间弹窗（不保存草稿）
function closeRangeDialog() {
  showRangeDialog.value = false
}

// 开始日期选择（不得晚于结束日期）
function handleRangeStartChange(e) {
  const value = e.detail.value
  if (value > rangeDraftEnd.value) {
    uni.showToast({ title: t('record.rangeInvalid'), icon: 'none' })
    return
  }
  rangeDraftStart.value = value
}

// 结束日期选择（不得早于开始日期）
function handleRangeEndChange(e) {
  const value = e.detail.value
  if (value < rangeDraftStart.value) {
    uni.showToast({ title: t('record.rangeInvalidEnd'), icon: 'none' })
    return
  }
  rangeDraftEnd.value = value
}

// 确认自定义区间并重载报表
function confirmRange() {
  if (rangeDraftStart.value > rangeDraftEnd.value) {
    uni.showToast({ title: t('record.rangeInvalid'), icon: 'none' })
    return
  }
  customStart.value = rangeDraftStart.value
  customEnd.value = rangeDraftEnd.value
  showRangeDialog.value = false
  if (selectedPlan.value) {
    loadPlanView()
  } else {
    loadRangeStats()
  }
}

// 月份选择
function handleMonthChange(e) {
  const idx = e.detail.value
  currentMonth.value = months.value[idx]
  selectedDay.value = null
  dayRecords.value = []
  if (selectedPlan.value) {
    loadPlanView()
  } else {
    loadMonthCheckins()
  }
}

// 上一月
function handlePrevMonth() {
  if (currentMonth.value === 1) {
    currentMonth.value = 12
    currentYear.value -= 1
  } else {
    currentMonth.value -= 1
  }
  selectedDay.value = null
  dayRecords.value = []
  if (selectedPlan.value) {
    loadPlanView()
  } else {
    loadMonthCheckins()
  }
}

// 下一月
function handleNextMonth() {
  if (currentMonth.value === 12) {
    currentMonth.value = 1
    currentYear.value += 1
  } else {
    currentMonth.value += 1
  }
  selectedDay.value = null
  dayRecords.value = []
  if (selectedPlan.value) {
    loadPlanView()
  } else {
    loadMonthCheckins()
  }
}

// 点击日期：选中并加载当天详情
function handleSelectDay(day) {
  if (!day) return
  selectedDay.value = day.date
  loadDayCheckins(day.date)
}

// ===== 生命周期 =====

onShow(() => {
  // 查记录选中计划：刷新计划图表与首屏明细
  if (selectedPlan.value) {
    loadPlanView()
    return
  }
  // 年 / 自定义粒度：刷新区间报表
  if (activeTab.value !== 'month') {
    loadRangeStats()
    return
  }
  loadMonthCheckins()
  // 页面加载时自动查询并展示当天打卡详情（仅当已登录且查看当前月份时）
  // 其他日期需用户点击日期单元格才触发查询
  if (userStore.userInfo) {
    const today = new Date()
    if (currentYear.value === today.getFullYear() && currentMonth.value === today.getMonth() + 1) {
      selectedDay.value = today.getDate()
      loadDayCheckins(today.getDate())
    }
  }
})

// 触底懒加载计划打卡明细下一页
onReachBottom(() => {
  if (!selectedPlan.value) return
  loadPlanDetails(false)
})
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
.record-page {
  min-height: 100vh;
  background-color: var(--page-bg-color);
  position: relative;
  box-sizing: border-box;
  /* padding-bottom 172rpx：BottomNav 高104rpx + bottom30rpx = 134rpx，留38rpx余量确保内容不被遮挡 */
  padding-bottom: 172rpx;
}

.record-page__main {
  /* padding-top 100px：通知按钮 top45px + 高40px = 底部85px，留 15px 间隙避免与内容重叠 */
  padding: 210rpx 48rpx 0;
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  /* 与年粒度报表卡片间距保持一致，月粒度日历与当日明细卡片同样使用 24rpx */
  gap: 24rpx;
}

/* 粒度切换行与当前粒度内容（日历 / 报表卡片）同组，组内间距小于组间 */
.record-page__top {
  display: flex;
  flex-direction: column;
  gap: 24rpx;
}

/* ===== 粒度切换行（月 / 年 + 自定义 + 查记录计划选择） ===== */
.record-page__tabs {
  display: flex;
  align-items: center;
  justify-content: space-between;
  /* 左侧自定义按钮与右侧计划选择按钮一行放不下时自动换行 */
  flex-wrap: wrap;
  gap: 16rpx;
}

/* 左对齐簇：月/年切换组 + 独立自定义按钮 */
.record-page__tabs-left {
  display: flex;
  align-items: center;
  gap: 16rpx;
  min-width: 0;
}

.record-page__tabs-group {
  display: flex;
  align-items: center;
  padding: 6rpx;
  border-radius: 9999px;
  background: var(--color-card-bg);
  box-shadow: var(--shadow-card);
}

.record-page__tab {
  padding: 14rpx 40rpx;
  border-radius: 9999px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.record-page__tab--active {
  background: var(--color-brand-bg);
}

.record-page__tab-text {
  color: var(--color-text-secondary);
  font-size: 28rpx;
  line-height: 40rpx;
  font-weight: 400;
}

.record-page__tab-text--active {
  color: var(--color-brand-darker);
  font-weight: $font-weight-strong;
}

.record-page__custom-btn {
  padding: 14rpx 36rpx;
  border-radius: 9999px;
  background: var(--color-card-bg);
  box-shadow: var(--shadow-card);
  display: flex;
  align-items: center;
  justify-content: center;
}

.record-page__custom-btn--active {
  background: var(--color-brand-bg);
}

.record-page__custom-text {
  color: var(--color-text-secondary);
  font-size: 28rpx;
  line-height: 40rpx;
  font-weight: 500;
}

.record-page__custom-text--active {
  color: var(--color-brand-darker);
  font-weight: $font-weight-strong;
}

/* ===== 查记录计划选择（右对齐按钮 + 下拉菜单） ===== */
.record-page__filter {
  position: relative;
  flex-shrink: 0;
}

.record-page__filter-btn {
  padding: 14rpx 16rpx;
  border-radius: 9999px;
  background: var(--color-card-bg);
  box-shadow: var(--shadow-card);
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6rpx;
}

.record-page__filter-btn--active {
  background: var(--color-brand-bg);
}

.record-page__filter-text {
  color: var(--color-text-secondary);
  font-size: 26rpx;
  line-height: 40rpx;
  font-weight: 500;
  /* 选中计划后按钮显示计划名，过长时截断省略 */
  max-width: 260rpx;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.record-page__filter-text--active {
  color: var(--color-brand-darker);
  font-weight: $font-weight-strong;
}

.record-page__filter-caret {
  width: 0;
  height: 0;
  border-left: 8rpx solid transparent;
  border-right: 8rpx solid transparent;
  border-top: 10rpx solid var(--color-text-secondary);
}

.record-page__filter-caret--active {
  border-top-color: var(--color-brand-darker);
}

/* 透明全屏遮罩：点击任意空白处收起菜单（层级高于底部导航栏） */
.record-page__filter-mask {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: transparent;
  z-index: 200;
}

.record-page__filter-menu {
  position: absolute;
  top: calc(100% + 8rpx);
  right: 0;
  z-index: 201;
  min-width: 200rpx;
  padding: 8rpx;
  box-sizing: border-box;
  border-radius: 16rpx;
  background: var(--color-card-bg);
  box-shadow: var(--shadow-card);
  display: flex;
  flex-direction: column;
}

.record-page__filter-scroll {
  max-height: 480rpx;
}

/* 计划超过 4 个时固定高度，保证小程序端 scroll-view 可纵向滚动 */
.record-page__filter-scroll--limited {
  height: 480rpx;
}

.record-page__filter-option {
  padding: 16rpx 24rpx;
  border-radius: 12rpx;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16rpx;
}

.record-page__filter-option-text {
  color: var(--color-text-secondary);
  font-size: 26rpx;
  line-height: 36rpx;
  font-weight: 400;
  /* 计划名过长时截断省略 */
  max-width: 340rpx;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.record-page__filter-hint {
  padding: 16rpx 24rpx;
}

.record-page__filter-hint-text {
  color: var(--color-text-faded);
  font-size: 24rpx;
  line-height: 36rpx;
  font-weight: 400;
}

.record-page__filter-hint-text--error {
  color: var(--color-error-text);
}

.record-page__filter-option-text--selected {
  color: var(--color-brand-darker);
  font-weight: $font-weight-strong;
}

.record-page__filter-option-dot {
  width: 12rpx;
  height: 12rpx;
  border-radius: 9999px;
  background: var(--color-brand);
  flex-shrink: 0;
}

/* ===== 年 / 自定义粒度：区间选择条 ===== */
.record-page__period {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8rpx;
  min-height: 72rpx;
}

.record-page__period-arrow-btn {
  width: 72rpx;
  height: 72rpx;
  display: flex;
  align-items: center;
  justify-content: center;
}

.record-page__period-arrow {
  width: 0;
  height: 0;
  border-top: 10rpx solid transparent;
  border-bottom: 10rpx solid transparent;
}

.record-page__period-arrow--left {
  border-right: 14rpx solid var(--color-text-primary);
}

.record-page__period-arrow--right {
  border-left: 14rpx solid var(--color-text-primary);
}

/* 年月选择器标题组（月粒度） */
.record-page__period-title-group {
  display: flex;
  align-items: center;
  gap: 8rpx;
}

.record-page__period-title-picker {
  padding: 0 12rpx;
  display: flex;
  align-items: center;
}

.record-page__period-title {
  color: var(--color-text-primary);
  font-size: 44rpx;
  line-height: 64rpx;
  font-weight: $font-weight-strong;
}

.record-page__period-range {
  padding: 12rpx 32rpx;
  border-radius: 9999px;
  background: var(--color-card-bg);
  box-shadow: var(--shadow-card);
  display: flex;
  align-items: center;
  justify-content: center;
}

.record-page__period-range-text {
  color: var(--color-text-primary);
  font-size: 30rpx;
  line-height: 44rpx;
  font-weight: $font-weight-strong;
}

/* ===== 区间报表卡片（总览 / 趋势共用外观） ===== */
.record-page__overview-card,
.record-page__trend-card {
  width: 100%;
  padding: 40rpx 48rpx 48rpx;
  box-sizing: border-box;
  border-radius: 24rpx;
  background: var(--color-card-bg);
  display: flex;
  flex-direction: column;
  gap: 24rpx;
}

.record-page__card-head {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: 8rpx 16rpx;
}

.record-page__card-title {
  color: var(--color-text-primary);
  font-size: 34rpx;
  line-height: 48rpx;
  font-weight: $font-weight-strong;
}

.record-page__card-note {
  color: var(--color-text-faded);
  font-size: 24rpx;
  line-height: 40rpx;
  font-weight: 400;
}

.record-page__stats-loading,
.record-page__stats-error {
  width: 100%;
  padding: 64rpx 0;
  border-radius: 24rpx;
  background: var(--color-card-bg);
  display: flex;
  align-items: center;
  justify-content: center;
}

.record-page__stats-tip {
  color: var(--color-text-faded);
  font-size: 28rpx;
  line-height: 40rpx;
}

.record-page__stats-error-text {
  color: var(--color-error-text);
  font-size: 28rpx;
  line-height: 40rpx;
}

.record-page__stats-empty {
  padding: 32rpx 0;
  color: var(--color-text-faded);
  font-size: 28rpx;
  line-height: 40rpx;
  text-align: center;
}

/* ===== 总览卡片 ===== */
.record-page__overview-summary {
  display: flex;
  align-items: center;
  padding: 24rpx 0;
  border-bottom: 1px solid var(--color-border);
}

.record-page__overview-metric {
  flex: 1;
  display: flex;
  align-items: baseline;
  justify-content: center;
  gap: 12rpx;
}

.record-page__overview-value {
  color: var(--color-text-primary);
  font-size: 56rpx;
  line-height: 72rpx;
  font-weight: $font-weight-strong;
}

.record-page__overview-label {
  color: var(--color-text-secondary);
  font-size: 26rpx;
  line-height: 40rpx;
}

.record-page__overview-divider {
  width: 1px;
  height: 56rpx;
  background: var(--color-border);
}

.record-page__overview-list {
  display: flex;
  flex-direction: column;
  gap: 8rpx;
}

.record-page__overview-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16rpx;
  padding: 16rpx 0;
}

.record-page__overview-item--bordered {
  border-bottom: 1px solid var(--color-border);
}

.record-page__overview-plan {
  flex: 1;
  min-width: 0;
  display: flex;
  align-items: center;
  gap: 16rpx;
}

.record-page__series-dot {
  width: 16rpx;
  height: 16rpx;
  border-radius: 9999px;
  flex-shrink: 0;
}

.record-page__overview-plan-name {
  flex: 1;
  min-width: 0;
  color: var(--color-text-primary);
  font-size: 30rpx;
  line-height: 44rpx;
  font-weight: 500;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.record-page__overview-plan-count {
  color: var(--color-text-secondary);
  font-size: 26rpx;
  line-height: 40rpx;
  flex-shrink: 0;
}

/* ===== 趋势卡片 ===== */
.record-page__legend {
  display: flex;
  flex-wrap: wrap;
  gap: 12rpx 24rpx;
}

.record-page__legend-item {
  display: flex;
  align-items: center;
  gap: 8rpx;
}

.record-page__legend-text {
  color: var(--color-text-secondary);
  font-size: 24rpx;
  line-height: 36rpx;
}

.record-page__chart {
  display: flex;
  align-items: flex-start;
  padding-top: 8rpx;
}

.record-page__chart-y {
  width: 88rpx;
  height: 320rpx;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  flex-shrink: 0;
}

.record-page__chart-y-label {
  color: var(--color-text-faded);
  font-size: 20rpx;
  line-height: 24rpx;
  text-align: right;
}

.record-page__chart-main {
  flex: 1;
  min-width: 0;
}

.record-page__chart-plot {
  position: relative;
  width: 100%;
  height: 320rpx;
}

.record-page__chart-grid {
  position: absolute;
  left: 0;
  right: 0;
  height: 0;
  border-top: 1px solid var(--color-border);
}

.record-page__chart-seg {
  position: absolute;
  height: 3px;
  border-radius: 9999px;
  transform-origin: left center;
}

.record-page__chart-dot {
  position: absolute;
  width: 8px;
  height: 8px;
  border-radius: 9999px;
  border: 2px solid var(--color-card-bg);
  box-sizing: border-box;
}

.record-page__chart-x {
  position: relative;
  height: 40rpx;
  margin-top: 8rpx;
}

.record-page__chart-x-label {
  position: absolute;
  top: 0;
  transform: translateX(-50%);
  color: var(--color-text-faded);
  font-size: 20rpx;
  line-height: 32rpx;
  white-space: nowrap;
}

/* 折线序列配色（绿色系 8 档，对应 global.scss 的 --color-chart-1..8） */
.record-page__series--c1 { background-color: var(--color-chart-1); }
.record-page__series--c2 { background-color: var(--color-chart-2); }
.record-page__series--c3 { background-color: var(--color-chart-3); }
.record-page__series--c4 { background-color: var(--color-chart-4); }
.record-page__series--c5 { background-color: var(--color-chart-5); }
.record-page__series--c6 { background-color: var(--color-chart-6); }
.record-page__series--c7 { background-color: var(--color-chart-7); }
.record-page__series--c8 { background-color: var(--color-chart-8); }

/* ===== 自定义区间选择弹窗 ===== */
/* 遮罩层级 998：须低于 H5 端 uni-app picker 弹出容器（z-index 999），
   否则日期选择面板被压在遮罩下层无法点选 */
.record-page__range-mask {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: var(--color-mask-40);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 998;
}

.record-page__range-dialog {
  width: 600rpx;
  padding: 40rpx;
  box-sizing: border-box;
  border-radius: 32rpx;
  background: var(--color-card-bg);
  display: flex;
  flex-direction: column;
  gap: 24rpx;
}

.record-page__range-title {
  color: var(--color-text-primary);
  font-size: 34rpx;
  line-height: 48rpx;
  font-weight: $font-weight-strong;
}

.record-page__range-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24rpx;
}

.record-page__range-label {
  color: var(--color-text-secondary);
  font-size: 28rpx;
  line-height: 40rpx;
}

.record-page__range-picker {
  padding: 16rpx 24rpx;
  border-radius: 16rpx;
  background: var(--color-card-bg-alt);
}

.record-page__range-value {
  color: var(--color-text-primary);
  font-size: 28rpx;
  line-height: 40rpx;
  font-weight: 500;
}

.record-page__range-actions {
  display: flex;
  gap: 24rpx;
  margin-top: 8rpx;
}

.record-page__range-btn {
  flex: 1;
  height: 88rpx;
  border-radius: 9999px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.record-page__range-btn--cancel {
  background: var(--color-btn-cancel-bg);
}

.record-page__range-btn--ok {
  background: var(--color-brand);
}

.record-page__range-btn-text {
  color: var(--color-text-primary);
  font-size: 30rpx;
  line-height: 44rpx;
  font-weight: $font-weight-strong;
}

.record-page__range-btn-text--ok {
  color: var(--color-text-inverse);
  font-weight: $font-weight-strong;
}

.record-page__calendar {
  width: 100%;
  padding: 48rpx;
  box-sizing: border-box;
  border-radius: 24rpx;
  background: var(--color-card-bg);
  display: flex;
  flex-direction: column;
  gap: 16rpx;
}

.record-page__calendar-weekdays {
  /* CSS Grid 7列等宽，列宽自适应卡片宽度，杜绝固定宽度导致的换行错位 */
  display: grid;
  grid-template-columns: repeat(7, 1fr);
}

.record-page__calendar-weekday {
  text-align: center;
  color: var(--color-text-secondary);
  font-size: 24rpx;
  line-height: 32rpx;
  font-weight: 400;
}

.record-page__calendar-grid {
  /* CSS Grid 7列等宽，与星期标题列宽严格对齐，任何机型都不会错位 */
  display: grid;
  grid-template-columns: repeat(7, 1fr);
}

.record-page__calendar-cell {
  height: 104rpx;
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  position: relative;
}

.record-page__calendar-day-num {
  color: var(--color-text-primary);
  font-size: 32rpx;
  line-height: 48rpx;
  font-weight: 500;
  text-align: center;
}

.record-page__calendar-day-num--selected {
  color: var(--color-brand-darker);
}

.record-page__calendar-today {
  width: 72rpx;
  height: 72rpx;
  border-radius: 9999px;
  /* 绿色内边框始终区分"今天"；浅绿色背景仅在 today 被选中时通过 --active 修饰符叠加 */
  box-shadow: inset 0 0 0 2px var(--color-brand);
  display: flex;
  align-items: center;
  justify-content: center;
}

/* 修饰符：今天被选中时叠加浅绿色背景，与其他日期选中态视觉一致 */
.record-page__calendar-today--active {
  background: var(--color-selected-bg);
}

.record-page__calendar-selected {
  width: 72rpx;
  height: 72rpx;
  border-radius: 9999px;
  background: var(--color-selected-bg);
  display: flex;
  align-items: center;
  justify-content: center;
}

.record-page__calendar-dot {
  position: absolute;
  bottom: 16rpx;
  width: 8rpx;
  height: 8rpx;
  border-radius: 9999px;
  background: var(--color-success);
}

/* ===== 当天打卡详情卡片 ===== */
.record-page__list {
  width: 100%;
  padding: 48rpx;
  box-sizing: border-box;
  border-radius: 24rpx;
  background: var(--color-card-bg);
  display: flex;
  flex-direction: column;
  gap: 32rpx;
}

.record-page__list-header {
  display: flex;
  align-items: center;
  gap: 16rpx;
  height: 48rpx;
}

/* 图标为内联 SVG 矢量日历明细（jilu_xq.png 矢量重绘，形状逐像素对齐原图）：
 * mask 仅取形状，实际颜色由 background-color 语义令牌决定，
 * 随主题自动换色且任意分辨率清晰 */
.record-page__list-icon {
  width: 36rpx;
  height: 40rpx;
  display: block;
  background-color: var(--color-brand);
  -webkit-mask-repeat: no-repeat;
  mask-repeat: no-repeat;
  -webkit-mask-position: center;
  mask-position: center;
  -webkit-mask-size: contain;
  mask-size: contain;
  -webkit-mask-image: url('data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIxOCIgaGVpZ2h0PSIyMCIgdmlld0JveD0iMCAwIDE4IDIwIj48cGF0aCBmaWxsPSJibGFjayIgZD0iTTMgMGgydjNIM3pNMTMgMGgydjNoLTJ6TTAgMmgxOHYySDB6TTAgNGgydjE1SDB6TTE2IDRoMnYxNWgtMnpNMCAxOGgxOHYySDB6TTAgNmgxOHYySDB6TTQgMTBoMTB2Mkg0ek00IDE0aDd2Mkg0eiIvPjwvc3ZnPg==');
  mask-image: url('data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIxOCIgaGVpZ2h0PSIyMCIgdmlld0JveD0iMCAwIDE4IDIwIj48cGF0aCBmaWxsPSJibGFjayIgZD0iTTMgMGgydjNIM3pNMTMgMGgydjNoLTJ6TTAgMmgxOHYySDB6TTAgNGgydjE1SDB6TTE2IDRoMnYxNWgtMnpNMCAxOGgxOHYySDB6TTAgNmgxOHYySDB6TTQgMTBoMTB2Mkg0ek00IDE0aDd2Mkg0eiIvPjwvc3ZnPg==');
}

.record-page__list-title {
  color: var(--color-text-primary);
  font-size: 36rpx;
  line-height: 48rpx;
  font-weight: $font-weight-strong;
}

.record-page__list-items {
  display: flex;
  flex-direction: column;
  gap: 24rpx;
}

.record-page__list-item {
  display: flex;
  align-items: flex-start;
  gap: 24rpx;
  min-height: 104rpx;
}

.record-page__list-item--bordered {
  padding-bottom: 24rpx;
  border-bottom: 1px solid var(--color-border);
}

.record-page__list-item-marker {
  width: 16rpx;
  height: 32rpx;
  padding-top: 16rpx;
  box-sizing: border-box;
  display: flex;
  align-items: center;
  justify-content: center;
}

.record-page__list-item-dot {
  width: 16rpx;
  height: 16rpx;
  border-radius: 9999px;
  background: var(--color-dot-inactive);
}

.record-page__list-item-dot--completed {
  background: var(--color-success);
}

.record-page__list-item-content {
  flex: 1;
  /* min-width:0 允许 flex 子项收缩，使文本截断生效 */
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 8rpx;
}

.record-page__list-item-time-row {
  display: flex;
  align-items: baseline;
  gap: 16rpx;
}

.record-page__list-item-time {
  color: var(--color-text-primary);
  font-size: 32rpx;
  line-height: 48rpx;
  font-weight: 500;
}

/* 跨天补打标签（前一日末次提醒在查看日凌晨的补打记录行） */
.record-page__list-item-cross-tag {
  padding: 2rpx 12rpx;
  border-radius: 9999px;
  background: var(--color-selected-bg);
  color: var(--color-brand-darker);
  font-size: 20rpx;
  line-height: 28rpx;
  font-weight: 400;
  flex-shrink: 0;
}

.record-page__list-item-actual-time {
  color: var(--color-success);
  font-size: 28rpx;
  line-height: 40rpx;
  font-weight: 400;
}

.record-page__list-item-count {
  color: var(--color-text-faded);
  font-size: 28rpx;
  line-height: 40rpx;
  font-weight: 400;
}

.record-page__list-item-name {
  color: var(--color-text-primary);
  font-size: 32rpx;
  line-height: 48rpx;
  font-weight: $font-weight-strong;
  /* 动态截断：占满可用宽度后省略号截断 */
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.record-page__list-item-remark {
  color: var(--color-text-secondary);
  font-size: 28rpx;
  line-height: 40rpx;
  font-weight: 400;
  /* 动态截断：占满可用宽度后省略号截断 */
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.record-page__list-item-check {
  width: 40rpx;
  height: 40rpx;
  display: block;
  margin-top: 4rpx;
}

.record-page__list-loading {
  padding: 32rpx 0;
  display: flex;
  align-items: center;
  justify-content: center;
}

.record-page__list-loading-text {
  color: var(--color-text-faded);
  font-size: 28rpx;
  line-height: 40rpx;
  font-weight: 400;
}

.record-page__list-error {
  padding: 32rpx 0;
  display: flex;
  align-items: center;
  justify-content: center;
}

.record-page__list-error-text {
  color: var(--color-error-text);
  font-size: 28rpx;
  line-height: 40rpx;
  font-weight: 400;
}

/* ===== 查记录：计划打卡明细卡片（图表之后，按日分组、触底懒加载） ===== */
.record-page__detail-card {
  width: 100%;
  padding: 48rpx;
  box-sizing: border-box;
  border-radius: 24rpx;
  background: var(--color-card-bg);
  display: flex;
  flex-direction: column;
  gap: 32rpx;
}

.record-page__detail-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16rpx;
}

.record-page__detail-total {
  color: var(--color-text-faded);
  font-size: 24rpx;
  line-height: 36rpx;
  font-weight: 400;
  flex-shrink: 0;
}

.record-page__detail-groups {
  display: flex;
  flex-direction: column;
  /* 组间间隔：每天一组，组与组之间留白区分 */
  gap: 36rpx;
}

.record-page__detail-group {
  display: flex;
  flex-direction: column;
  gap: 16rpx;
}

.record-page__detail-date {
  color: var(--color-text-secondary);
  font-size: 26rpx;
  line-height: 36rpx;
  font-weight: $font-weight-strong;
}

.record-page__detail-items {
  padding: 8rpx 24rpx;
  border-radius: 16rpx;
  background: var(--color-card-bg-alt);
  display: flex;
  flex-direction: column;
}

.record-page__detail-item {
  display: flex;
  align-items: center;
  gap: 16rpx;
  padding: 20rpx 0;
}

.record-page__detail-item--bordered {
  border-bottom: 1px solid var(--color-border);
}

.record-page__detail-item-marker {
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.record-page__detail-item-content {
  flex: 1;
  min-width: 0;
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 16rpx;
}

.record-page__detail-item-time {
  color: var(--color-text-primary);
  font-size: 32rpx;
  line-height: 48rpx;
  font-weight: $font-weight-strong;
}

.record-page__detail-item-remind {
  color: var(--color-text-faded);
  font-size: 24rpx;
  line-height: 36rpx;
  font-weight: 400;
  flex-shrink: 0;
}

.record-page__detail-foot {
  padding: 8rpx 0 0;
  display: flex;
  align-items: center;
  justify-content: center;
}

.record-page__detail-foot-text {
  color: var(--color-text-faded);
  font-size: 24rpx;
  line-height: 36rpx;
  font-weight: 400;
}

.record-page__detail-foot-text--error {
  color: var(--color-error-text);
}

/* ===== 平板/折叠屏断点（≥768px）=====
 * 在宽屏设备上 rpx 会过度放大，需将关键尺寸锁定为 px
 * 规则：将本页面主要容器的宽度、卡片宽度、按钮尺寸锁定为设计稿原 px 值
 */
@media screen and (min-width: 768px) {
  /* 主容器内边距与间距 */
  .record-page {
    padding-bottom: 86px;
  }
  .record-page__main {
    padding: 105px 24px 0;
    gap: 12px;
  }
  /* 粒度切换行与区间报表 */
  .record-page__top {
    gap: 12px;
  }
  .record-page__tabs {
    gap: 8px;
  }
  .record-page__tabs-group {
    padding: 3px;
  }
  .record-page__tabs-left {
    gap: 8px;
  }
  .record-page__tab {
    padding: 7px 20px;
  }
  .record-page__tab-text,
  .record-page__custom-text,
  .record-page__filter-text {
    font-size: 14px;
    line-height: 20px;
  }
  .record-page__custom-btn {
    padding: 7px 18px;
  }
  .record-page__filter-text {
    max-width: 130px;
  }
  .record-page__filter-btn {
    padding: 7px 12px;
    gap: 4px;
  }
  .record-page__filter-caret {
    border-left-width: 4px;
    border-right-width: 4px;
    border-top-width: 5px;
  }
  .record-page__filter-menu {
    min-width: 100px;
    padding: 4px;
    border-radius: 8px;
  }
  .record-page__filter-scroll {
    max-height: 240px;
  }
  .record-page__filter-scroll--limited {
    height: 240px;
  }
  .record-page__filter-option {
    padding: 8px 12px;
    border-radius: 6px;
    gap: 8px;
  }
  .record-page__filter-option-text {
    font-size: 13px;
    line-height: 18px;
    max-width: 170px;
  }
  .record-page__filter-hint {
    padding: 8px 12px;
  }
  .record-page__filter-hint-text {
    font-size: 12px;
    line-height: 18px;
  }
  .record-page__filter-option-dot {
    width: 6px;
    height: 6px;
  }
  .record-page__period {
    min-height: 36px;
    gap: 4px;
  }
  .record-page__period-arrow-btn {
    width: 36px;
    height: 36px;
  }
  .record-page__period-arrow {
    border-top-width: 5px;
    border-bottom-width: 5px;
  }
  .record-page__period-arrow--left {
    border-right-width: 7px;
  }
  .record-page__period-arrow--right {
    border-left-width: 7px;
  }
  .record-page__period-title-group {
    gap: 4px;
  }
  .record-page__period-title-picker {
    padding: 0 6px;
  }
  .record-page__period-title {
    font-size: 22px;
    line-height: 32px;
  }
  .record-page__period-range {
    padding: 6px 16px;
  }
  .record-page__period-range-text {
    font-size: 15px;
    line-height: 22px;
  }
  .record-page__overview-card,
  .record-page__trend-card {
    padding: 20px 24px 24px;
    border-radius: 12px;
    gap: 12px;
  }
  .record-page__card-head {
    gap: 8px;
  }
  .record-page__card-title {
    font-size: 17px;
    line-height: 24px;
  }
  .record-page__card-note {
    font-size: 12px;
    line-height: 20px;
  }
  .record-page__stats-loading,
  .record-page__stats-error {
    padding: 32px 0;
    border-radius: 12px;
  }
  .record-page__stats-tip,
  .record-page__stats-error-text,
  .record-page__stats-empty {
    font-size: 14px;
    line-height: 20px;
  }
  .record-page__stats-empty {
    padding: 16px 0;
  }
  .record-page__overview-summary {
    padding: 12px 0;
  }
  .record-page__overview-metric {
    gap: 6px;
  }
  .record-page__overview-value {
    font-size: 28px;
    line-height: 36px;
  }
  .record-page__overview-label {
    font-size: 13px;
    line-height: 20px;
  }
  .record-page__overview-divider {
    height: 28px;
  }
  .record-page__overview-list {
    gap: 4px;
  }
  .record-page__overview-item {
    gap: 8px;
    padding: 8px 0;
  }
  .record-page__overview-plan {
    gap: 8px;
  }
  .record-page__series-dot {
    width: 8px;
    height: 8px;
  }
  .record-page__overview-plan-name {
    font-size: 15px;
    line-height: 22px;
  }
  .record-page__overview-plan-count {
    font-size: 13px;
    line-height: 20px;
  }
  .record-page__legend {
    gap: 6px 12px;
  }
  .record-page__legend-item {
    gap: 4px;
  }
  .record-page__legend-text {
    font-size: 12px;
    line-height: 18px;
  }
  .record-page__chart {
    padding-top: 4px;
  }
  .record-page__chart-y {
    width: 44px;
    height: 160px;
  }
  .record-page__chart-y-label {
    font-size: 10px;
    line-height: 12px;
  }
  .record-page__chart-plot {
    height: 160px;
  }
  .record-page__chart-x {
    height: 20px;
    margin-top: 4px;
  }
  .record-page__chart-x-label {
    font-size: 10px;
    line-height: 16px;
  }
  .record-page__range-dialog {
    width: 300px;
    padding: 20px;
    border-radius: 16px;
    gap: 12px;
  }
  .record-page__range-title {
    font-size: 17px;
    line-height: 24px;
  }
  .record-page__range-row {
    gap: 12px;
  }
  .record-page__range-label,
  .record-page__range-value {
    font-size: 14px;
    line-height: 20px;
  }
  .record-page__range-picker {
    padding: 8px 12px;
    border-radius: 8px;
  }
  .record-page__range-actions {
    gap: 12px;
    margin-top: 4px;
  }
  .record-page__range-btn {
    height: 44px;
  }
  .record-page__range-btn-text {
    font-size: 15px;
    line-height: 22px;
  }
  /* 日历卡片 */
  .record-page__calendar {
    padding: 24px;
    border-radius: 12px;
    gap: 8px;
  }
  .record-page__calendar-weekday {
    font-size: 12px;
    line-height: 16px;
  }
  .record-page__calendar-cell {
    height: 52px;
  }
  .record-page__calendar-day-num {
    font-size: 16px;
    line-height: 24px;
  }
  .record-page__calendar-today {
    width: 36px;
    height: 36px;
  }
  .record-page__calendar-selected {
    width: 36px;
    height: 36px;
  }
  .record-page__calendar-dot {
    bottom: 8px;
    width: 4px;
    height: 4px;
  }
  /* 当天打卡详情卡片 */
  .record-page__list {
    padding: 24px;
    border-radius: 12px;
    gap: 16px;
  }
  .record-page__list-header {
    gap: 8px;
    height: 24px;
  }
  .record-page__list-icon {
    width: 18px;
    height: 20px;
  }
  .record-page__list-title {
    font-size: 18px;
    line-height: 24px;
  }
  .record-page__list-items {
    gap: 12px;
  }
  .record-page__list-item {
    gap: 12px;
    min-height: 52px;
  }
  .record-page__list-item--bordered {
    padding-bottom: 12px;
  }
  .record-page__list-item-marker {
    width: 8px;
    height: 16px;
    padding-top: 8px;
  }
  .record-page__list-item-dot {
    width: 8px;
    height: 8px;
  }
  .record-page__list-item-content {
    gap: 4px;
  }
  .record-page__list-item-time-row {
    gap: 8px;
  }
  .record-page__list-item-time {
    font-size: 16px;
    line-height: 24px;
  }
  .record-page__list-item-cross-tag {
    padding: 1px 6px;
    font-size: 10px;
    line-height: 14px;
  }
  .record-page__list-item-actual-time {
    font-size: 14px;
    line-height: 20px;
  }
  .record-page__list-item-count {
    font-size: 14px;
    line-height: 20px;
  }
  .record-page__list-item-name {
    font-size: 16px;
    line-height: 24px;
  }
  .record-page__list-item-remark {
    font-size: 14px;
    line-height: 20px;
  }
  .record-page__list-item-check {
    width: 20px;
    height: 20px;
    margin-top: 2px;
  }
  .record-page__list-loading {
    padding: 16px 0;
  }
  .record-page__list-loading-text {
    font-size: 14px;
    line-height: 20px;
  }
  .record-page__list-error {
    padding: 16px 0;
  }
  .record-page__list-error-text {
    font-size: 14px;
    line-height: 20px;
  }
  /* 查记录：计划打卡明细卡片 */
  .record-page__detail-card {
    padding: 24px;
    border-radius: 12px;
    gap: 16px;
  }
  .record-page__detail-head {
    gap: 8px;
  }
  .record-page__detail-total {
    font-size: 12px;
    line-height: 18px;
  }
  .record-page__detail-groups {
    gap: 18px;
  }
  .record-page__detail-group {
    gap: 8px;
  }
  .record-page__detail-date {
    font-size: 13px;
    line-height: 18px;
  }
  .record-page__detail-items {
    padding: 4px 12px;
    border-radius: 8px;
  }
  .record-page__detail-item {
    gap: 8px;
    padding: 10px 0;
  }
  .record-page__detail-item-content {
    gap: 8px;
  }
  .record-page__detail-item-time {
    font-size: 16px;
    line-height: 24px;
  }
  .record-page__detail-item-remind {
    font-size: 12px;
    line-height: 18px;
  }
  .record-page__detail-foot {
    padding: 4px 0 0;
  }
  .record-page__detail-foot-text {
    font-size: 12px;
    line-height: 18px;
  }
}
</style>
