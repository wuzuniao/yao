from datetime import datetime, date, time as dt_time, timedelta
from typing import Any

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ..models.checkin_record import CheckinRecord
from ..models.plan import CheckinPlan, PlanNotificationTime
from ..utils.logger import logger
from ..utils.timezone import now_shanghai, today_shanghai

# 末次催办触发后的跨日补打宽限分钟数：
# 末次提醒的匹配区间跨日延伸至「末次催办触发点 + 该宽限」，期间打卡仍归属该次提醒
CROSS_DAY_GRACE_MINUTES: int = 30


class CheckinService:
    """
    打卡记录业务逻辑服务
    --------------------------------------------------------------------------
    - 打卡：写入 checkin_records 表（允许重复打卡）；校验提醒日（含跨日补打窗口）；
      滚动间隔计划打卡成功后更新下次提醒日期
    - 查询：用户今日打卡记录、某计划今日已打卡时间点、最近一次打卡记录
    - 匹配区间：按相邻提醒的中点划分；末次提醒区间跨日延伸（末次催办+30 分钟，
      且不超过跨日中点），前一日补打窗口让位后首区间起点后移，全天时间轴连续无歧义
    """

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create_checkin(
        self,
        user_id: int,
        plan_id: int,
        plan_time_id: int,
        actual_time: datetime,
    ) -> CheckinRecord:
        """
        创建打卡记录
        - 校验计划存在且属于该用户
        - 校验时间点存在且属于该计划
        - 校验提醒日：打卡日期须为该计划的有效提醒日（日期范围 + 频率类型），
          或处于前一日末次提醒的跨日补打窗口内（仅限该末次时间点）
        - 允许重复打卡（同一时间点可多次打卡）
        - repeat_type=2：打卡成功后 next_remind_date=打卡日期+间隔
        """
        # 校验计划归属（含提醒时间点，供提醒日校验使用）
        plan_result = await self.db.execute(
            select(CheckinPlan)
            .where(CheckinPlan.id == plan_id)
            .options(
                selectinload(CheckinPlan.notification_times),
                selectinload(CheckinPlan.repeat_dates),
            )
        )
        plan = plan_result.scalar_one_or_none()
        if not plan:
            raise ValueError("计划不存在")
        if plan.user_id != user_id:
            raise ValueError("无权操作该计划")

        # 校验时间点归属：优先从已 selectinload 的 notification_times 集合中查找，
        # 命中即免一次数据库往返；未命中（非法入参的异常路径）才补查一次，
        # 区分「时间点不存在」与「时间点不属于该计划」两种对外文案
        plan_time = next((nt for nt in plan.notification_times if nt.id == plan_time_id), None)
        if not plan_time:
            time_result = await self.db.execute(
                select(PlanNotificationTime).where(PlanNotificationTime.id == plan_time_id)
            )
            plan_time = time_result.scalar_one_or_none()
            if not plan_time:
                raise ValueError("通知时间点不存在")
            raise ValueError("通知时间点不属于该计划")

        # 拒绝未来时刻打卡（2026-10-25 安全修复：防预打卡作弊）；
        # 留 5 分钟容差容忍客户端时钟轻微超前
        if actual_time > now_shanghai() + timedelta(minutes=5):
            raise ValueError("打卡时间不能晚于当前时间")

        # 校验提醒日：当日有效（区间覆盖全天，任意时刻可打卡）；
        # 当日非提醒日时，仅允许前一日末次提醒跨日补打窗口内打卡，或滚动间隔计划同日重复打卡
        record_date = actual_time.date()
        if not self._is_plan_on_date(plan, record_date):
            prev_date = record_date - timedelta(days=1)
            allowed = False
            if self._is_plan_on_date(plan, prev_date):
                times = sorted(plan.notification_times, key=lambda nt: nt.notification_time)
                if times:
                    last = times[-1]
                    ext_end = self._last_reminder_ext_end_minutes(plan, prev_date, times)
                    ext_end_dt = datetime.combine(prev_date, dt_time(0, 0, 0)) + timedelta(
                        minutes=ext_end
                    )
                    if plan_time_id == last.id and actual_time < ext_end_dt:
                        allowed = True
            # 滚动间隔计划：当日已打卡时 next_remind_date 已前移，仍允许同日重复打卡
            # （与原「允许重复打卡」行为一致）
            if not allowed and plan.repeat_type == 2:
                day_start = datetime.combine(record_date, dt_time(0, 0, 0))
                day_end = day_start + timedelta(days=1)
                existing = await self.db.execute(
                    select(CheckinRecord.id)
                    .where(
                        CheckinRecord.user_id == user_id,
                        CheckinRecord.plan_id == plan_id,
                        CheckinRecord.actual_time >= day_start,
                        CheckinRecord.actual_time < day_end,
                    )
                    .limit(1)
                )
                allowed = existing.scalar_one_or_none() is not None
            if not allowed:
                raise ValueError("今日非该计划提醒日，无法打卡")

        record = CheckinRecord(
            user_id=user_id,
            plan_id=plan_id,
            plan_time_id=plan_time_id,
            actual_time=actual_time,
        )
        self.db.add(record)
        try:
            await self.db.flush()
            # 滚动间隔计划：打卡成功后从本次打卡日期重新起算下次提醒日期
            # （逾期打卡同样从实际打卡日重新起算；同日重复打卡结果一致）
            if plan.repeat_type == 2 and plan.repeat_interval_days:
                plan.next_remind_date = record.actual_time.date() + timedelta(
                    days=plan.repeat_interval_days
                )
            await self.db.commit()
        except Exception as e:
            await self.db.rollback()
            # 对外仅返回固定文案，异常详情（可能含表名/SQL 片段）只写日志
            logger.exception("创建打卡记录失败 user_id=%s plan_id=%s", user_id, plan_id)
            raise ValueError("打卡失败，请稍后重试") from e
        # 模型无服务器端默认列（id 由 flush 回填，其余列均为客户端赋值），
        # expire_on_commit=False 下无需 refresh 回读
        return record

    async def list_today_by_user(self, user_id: int) -> list[CheckinRecord]:
        """查询用户今日所有打卡记录（使用日期范围比较避免 DATE() 函数时区问题）"""
        today = today_shanghai()
        day_start = datetime.combine(today, dt_time(0, 0, 0))
        day_end = datetime.combine(today + timedelta(days=1), dt_time(0, 0, 0))
        result = await self.db.execute(
            select(CheckinRecord).where(
                and_(
                    CheckinRecord.user_id == user_id,
                    CheckinRecord.actual_time >= day_start,
                    CheckinRecord.actual_time < day_end,
                )
            )
        )
        return list(result.scalars().all())

    async def list_today_by_plan(self, user_id: int, plan_id: int) -> list[CheckinRecord]:
        """查询用户今日某计划的打卡记录（用于判断哪些时间点已打卡）"""
        today = today_shanghai()
        day_start = datetime.combine(today, dt_time(0, 0, 0))
        day_end = datetime.combine(today + timedelta(days=1), dt_time(0, 0, 0))
        result = await self.db.execute(
            select(CheckinRecord).where(
                and_(
                    CheckinRecord.user_id == user_id,
                    CheckinRecord.plan_id == plan_id,
                    CheckinRecord.actual_time >= day_start,
                    CheckinRecord.actual_time < day_end,
                )
            ).order_by(CheckinRecord.actual_time.asc())
        )
        return list(result.scalars().all())

    async def get_latest_checkin(self, user_id: int, plan_id: int) -> CheckinRecord | None:
        """查询用户某计划的最近一次打卡记录（用于多提醒时间间隔判断）"""
        result = await self.db.execute(
            select(CheckinRecord).where(
                and_(
                    CheckinRecord.user_id == user_id,
                    CheckinRecord.plan_id == plan_id,
                )
            ).order_by(CheckinRecord.actual_time.desc()).limit(1)
        )
        return result.scalar_one_or_none()

    async def list_by_month(
        self, user_id: int, year: int, month: int, plan_status: int | None = None
    ) -> list[int]:
        """
        查询用户某月所有打卡记录的日期列表
        - 使用日期范围比较（避免 extract 函数的时区/兼容问题）
        - 返回当月有打卡记录的日期（day of month）列表
        - 用于日历小绿点标识
        - plan_status 非空时仅统计该状态计划（1-进行中 2-暂停 0-已结束）的打卡
        """
        # 构建当月起止时间（用于范围查询）
        first_day = datetime(year, month, 1)
        if month == 12:
            next_month_first = datetime(year + 1, 1, 1)
        else:
            next_month_first = datetime(year, month + 1, 1)

        conditions = [
            CheckinRecord.user_id == user_id,
            CheckinRecord.actual_time >= first_day,
            CheckinRecord.actual_time < next_month_first,
        ]
        if plan_status is not None:
            conditions.append(CheckinPlan.status == plan_status)
        result = await self.db.execute(
            select(CheckinRecord.actual_time)
            .join(CheckinPlan, CheckinPlan.id == CheckinRecord.plan_id)
            .where(and_(*conditions))
        )
        # 在 Python 中提取 day（避免 SQL DAY() 函数的时区问题）
        days = set()
        for row in result.all():
            dt = row[0]
            if dt:
                days.add(dt.day)
        return sorted(days)

    async def list_plans_with_checkins(
        self, user_id: int, start_date: date, end_date: date
    ) -> list[dict]:
        """
        查询指定日期区间内有打卡记录的计划列表（不限计划状态）
        - 用于记录页右上角「查记录」的可选计划下拉
        - 计划处于任意状态（进行中/暂停/已结束），只要区间内存在打卡记录即返回
        - 按计划 priority、创建时间升序返回
        """
        range_start = datetime.combine(start_date, dt_time(0, 0, 0))
        range_end = datetime.combine(end_date + timedelta(days=1), dt_time(0, 0, 0))
        record_plan_ids = (
            select(CheckinRecord.plan_id)
            .where(
                and_(
                    CheckinRecord.user_id == user_id,
                    CheckinRecord.actual_time >= range_start,
                    CheckinRecord.actual_time < range_end,
                )
            )
            .distinct()
        )
        result = await self.db.execute(
            select(CheckinPlan.id, CheckinPlan.name)
            .where(CheckinPlan.id.in_(record_plan_ids))
            .order_by(
                CheckinPlan.priority.asc(),
                CheckinPlan.created_at.asc(),
                CheckinPlan.id.asc(),
            )
        )
        return [{"plan_id": row.id, "plan_name": row.name} for row in result.all()]

    async def list_plan_records(
        self,
        user_id: int,
        plan_id: int,
        start_date: date,
        end_date: date,
        page: int = 1,
        limit: int = 20,
    ) -> dict[str, Any]:
        """
        查询用户某计划指定日期区间内的打卡明细（分页，按打卡时间倒序）
        - 每条 item 为一次实际打卡记录：id / actual_time / notification_time
        - notification_time 为记录归属的当前提醒时间点（plan_time_id 命中优先；
          计划编辑重建时间点后旧记录按 24 小时环形最近距离归属；无提醒时间点时为空串）
        - 返回 total / page / limit / has_more / items
        """
        range_start = datetime.combine(start_date, dt_time(0, 0, 0))
        range_end = datetime.combine(end_date + timedelta(days=1), dt_time(0, 0, 0))
        conditions = [
            CheckinRecord.user_id == user_id,
            CheckinRecord.plan_id == plan_id,
            CheckinRecord.actual_time >= range_start,
            CheckinRecord.actual_time < range_end,
        ]
        count_result = await self.db.execute(
            select(func.count(CheckinRecord.id)).where(and_(*conditions))
        )
        total = int(count_result.scalar_one() or 0)

        offset = (page - 1) * limit
        result = await self.db.execute(
            select(CheckinRecord)
            .where(and_(*conditions))
            .order_by(CheckinRecord.actual_time.desc(), CheckinRecord.id.desc())
            .limit(limit)
            .offset(offset)
        )
        records = list(result.scalars().all())

        # 计划当前提醒时间点（明细行展示归属提醒时刻）
        times_result = await self.db.execute(
            select(PlanNotificationTime)
            .where(PlanNotificationTime.plan_id == plan_id)
            .order_by(PlanNotificationTime.notification_time.asc())
        )
        times = list(times_result.scalars().all())
        time_by_id = {nt.id: nt for nt in times}

        items: list[dict[str, Any]] = []
        for record in records:
            nt = time_by_id.get(record.plan_time_id)
            if nt is None and times:
                minutes = record.actual_time.hour * 60 + record.actual_time.minute
                nt = time_by_id[self._nearest_plan_time_id(times, minutes)]
            items.append(
                {
                    "id": record.id,
                    "actual_time": record.actual_time.isoformat() if record.actual_time else None,
                    "notification_time": nt.notification_time.strftime("%H:%M") if nt else "",
                }
            )
        return {
            "total": total,
            "page": page,
            "limit": limit,
            "has_more": offset + len(items) < total,
            "items": items,
        }

    async def list_range_stats(
        self,
        user_id: int,
        start_date: date,
        end_date: date,
        plan_status: int | None = None,
        plan_id: int | None = None,
    ) -> dict:
        """
        查询用户指定日期区间的打卡统计（用于记录页年/自定义粒度的总览与趋势图）
        - 仅统计区间内存在打卡记录的计划（总览与趋势图口径一致）
        - plans[].checkin_count：区间内该计划的打卡次数（含重复打卡）
        - plans[].series：按计划当前提醒时间点拆分的趋势序列（每个提醒时间点一条折线）
          - 打卡记录归属优先按 plan_time_id 匹配当前时间点；计划编辑会重建时间点（旧 ID 失效），
            旧记录按打卡时刻与当前提醒时刻的最近（24 小时环形）距离归属
          - series[].points：按日期去重的趋势点，取当日该时间点首次打卡时刻
            （minutes=当日分钟数，time=HH:MM）
        - 计划按 priority、创建时间升序返回，前端每个计划渲染一张图、每个时间点一条折线
        - plan_status 非空时仅统计该状态计划（1-进行中 2-暂停 0-已结束）的打卡
        - plan_id 非空时仅统计该计划的打卡（用于「查记录」选中单个计划后的图表）
        """
        range_start = datetime.combine(start_date, dt_time(0, 0, 0))
        range_end = datetime.combine(end_date + timedelta(days=1), dt_time(0, 0, 0))
        conditions = [
            CheckinRecord.user_id == user_id,
            CheckinRecord.actual_time >= range_start,
            CheckinRecord.actual_time < range_end,
        ]
        if plan_status is not None:
            conditions.append(CheckinPlan.status == plan_status)
        if plan_id is not None:
            conditions.append(CheckinRecord.plan_id == plan_id)
        result = await self.db.execute(
            select(
                CheckinRecord.plan_id,
                CheckinPlan.name,
                CheckinRecord.plan_time_id,
                CheckinRecord.actual_time,
            )
            .join(CheckinPlan, CheckinPlan.id == CheckinRecord.plan_id)
            .where(and_(*conditions))
            .order_by(
                CheckinPlan.priority.asc(),
                CheckinPlan.created_at.asc(),
                CheckinRecord.actual_time.asc(),
            )
        )
        rows = result.all()
        if not rows:
            return {
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
                "plan_count": 0,
                "checkin_count": 0,
                "plans": [],
            }

        # 计划当前提醒时间点（折线维度；按提醒时刻升序，前端每个时间点画一条折线）
        plan_ids = {row.plan_id for row in rows}
        times_result = await self.db.execute(
            select(PlanNotificationTime)
            .where(PlanNotificationTime.plan_id.in_(plan_ids))
            .order_by(
                PlanNotificationTime.plan_id.asc(),
                PlanNotificationTime.notification_time.asc(),
            )
        )
        times_by_plan: dict[int, list[PlanNotificationTime]] = {}
        for nt in times_result.scalars().all():
            times_by_plan.setdefault(nt.plan_id, []).append(nt)

        plans: dict[int, dict] = {}
        for plan_id, plan_name, plan_time_id, actual_time in rows:
            info = plans.get(plan_id)
            if info is None:
                info = {
                    "plan_id": plan_id,
                    "plan_name": plan_name,
                    "checkin_count": 0,
                    "series_map": {
                        nt.id: {
                            "plan_time_id": nt.id,
                            "notification_time": nt.notification_time.strftime("%H:%M"),
                            "points": [],
                            "point_dates": set(),
                        }
                        for nt in times_by_plan.get(plan_id, [])
                    },
                }
                plans[plan_id] = info
            info["checkin_count"] += 1
            # 归属当前提醒时间点：plan_time_id 命中优先，未命中（编辑前的旧时间点）按最近时刻归属
            series_map: dict[int, dict] = info["series_map"]
            if not series_map:
                continue
            if plan_time_id in series_map:
                series = series_map[plan_time_id]
            else:
                nearest_id = self._nearest_plan_time_id(
                    times_by_plan[plan_id], actual_time.hour * 60 + actual_time.minute
                )
                series = series_map[nearest_id]
            # 同一时间点同一天多次打卡只保留首次时刻作为趋势点
            day_key = actual_time.date().isoformat()
            if day_key not in series["point_dates"]:
                series["point_dates"].add(day_key)
                series["points"].append(
                    {
                        "date": day_key,
                        "time": actual_time.strftime("%H:%M"),
                        "minutes": actual_time.hour * 60 + actual_time.minute,
                    }
                )

        plan_list = [
            {
                "plan_id": info["plan_id"],
                "plan_name": info["plan_name"],
                "checkin_count": info["checkin_count"],
                "series": [
                    {
                        "plan_time_id": s["plan_time_id"],
                        "notification_time": s["notification_time"],
                        "points": s["points"],
                    }
                    for s in info["series_map"].values()
                ],
            }
            for info in plans.values()
        ]
        return {
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "plan_count": len(plan_list),
            "checkin_count": sum(item["checkin_count"] for item in plan_list),
            "plans": plan_list,
        }

    @staticmethod
    def _nearest_plan_time_id(times: list[PlanNotificationTime], minutes: int) -> int:
        """
        按打卡时刻与提醒时刻的环形最近距离选择归属的当前提醒时间点
        - 距离按 24 小时闭环计算（如 00:05 与 23:30 相距 35 分钟），
          使跨日补打记录归属到前一日晚间提醒
        """

        def distance(nt: PlanNotificationTime) -> int:
            t = nt.notification_time.hour * 60 + nt.notification_time.minute
            diff = abs(minutes - t)
            return min(diff, 1440 - diff)

        return min(times, key=distance).id

    async def list_day_detail(
        self, user_id: int, day_date: date, plan_status: int | None = None
    ) -> list[dict]:
        """
        查询用户某天的打卡详情（含计划提醒时间与跨日补打记录）
        - 当日计划行：仅展示查看日期为有效提醒日（日期范围 + 频率类型，不限 status）的计划，
          每个提醒时间按匹配区间判定是否已打卡；末次提醒区间跨日延伸，
          次日凌晨的补打记录会使查看日末次提醒行显示为已打卡
        - plan_status 非空时仅展示该状态计划（1-进行中 2-暂停 0-已结束）的行
        - 跨天记录行（is_cross_day=true）：查看日凌晨的打卡归属前一日末次提醒，
          即便前一日计划在查看日已非提醒日（如仅工作日计划周六凌晨补打），也展示该记录
        - 同一提醒时间多次打卡：合并为一行展示，返回首次/末次打卡时间及打卡次数
        - 打卡记录必须依附于提醒时间显示，无对应提醒时间的记录不展示
        - 返回格式：[{ plan_name, plan_remark, notification_time, checked,
                      first_actual_time, last_actual_time, checkin_count, is_cross_day }]
        """
        day_start = datetime.combine(day_date, dt_time(0, 0, 0))
        prev_date = day_date - timedelta(days=1)

        # 1. 查询当日与前一日有效提醒日的计划（日期范围过滤后按频率类型筛选，不限 status）
        # 当日计划产生主明细行；前一日计划用于跨天补打记录块与当日首区间起点计算
        plan_conditions = [
            CheckinPlan.user_id == user_id,
            CheckinPlan.start_date <= day_date,
            CheckinPlan.end_date >= prev_date,
        ]
        if plan_status is not None:
            plan_conditions.append(CheckinPlan.status == plan_status)
        plans_result = await self.db.execute(
            select(CheckinPlan)
            .where(and_(*plan_conditions))
            .options(
                selectinload(CheckinPlan.notification_times),
                selectinload(CheckinPlan.repeat_dates),
            )
            .order_by(CheckinPlan.priority.asc(), CheckinPlan.created_at.asc())
        )
        all_plans = list(plans_result.scalars().all())

        # 滚动间隔计划：预取「当日之前最近一次打卡日期」，用于重建历史到期日
        # （next_remind_date 已随打卡前移，无法直接反推查看日是否应提醒）
        interval_plan_ids = [
            p.id for p in all_plans if (p.repeat_type if p.repeat_type is not None else 0) == 2
        ]
        last_checkin_before: dict[int, date] = {}
        if interval_plan_ids:
            last_result = await self.db.execute(
                select(CheckinRecord.plan_id, func.max(CheckinRecord.actual_time))
                .where(
                    CheckinRecord.user_id == user_id,
                    CheckinRecord.plan_id.in_(interval_plan_ids),
                    CheckinRecord.actual_time < day_start,
                )
                .group_by(CheckinRecord.plan_id)
            )
            for pid, last_actual in last_result.all():
                if last_actual:
                    last_checkin_before[pid] = last_actual.date()

        today_plans = [
            p
            for p in all_plans
            if self._is_plan_on_date_for_display(p, day_date, last_checkin_before.get(p.id))
        ]
        prev_plans = []
        for p in all_plans:
            last_before = last_checkin_before.get(p.id)
            repeat_type = p.repeat_type if p.repeat_type is not None else 0
            # 滚动间隔计划前一日已有打卡：说明该日必为提醒日（next_remind_date 已前移）
            if repeat_type == 2 and last_before == prev_date:
                prev_plans.append(p)
            elif self._is_plan_on_date_for_display(p, prev_date, last_before):
                prev_plans.append(p)

        # 2. 计算打卡记录查询窗口：当日 0 点 ~ 次日最大跨日延伸结束
        # （末次提醒区间可延伸至次日，查看当日明细须能看到次日凌晨的补打记录）
        max_end_min = 1440
        for plan in today_plans:
            times = sorted(plan.notification_times, key=lambda nt: nt.notification_time)
            if times:
                max_end_min = max(
                    max_end_min, self._last_reminder_ext_end_minutes(plan, day_date, times)
                )
        records_end = day_start + timedelta(minutes=max_end_min)

        # 3. 查询该窗口内的所有打卡记录（含次日凌晨补打部分）
        records_result = await self.db.execute(
            select(CheckinRecord).where(
                and_(
                    CheckinRecord.user_id == user_id,
                    CheckinRecord.actual_time >= day_start,
                    CheckinRecord.actual_time < records_end,
                )
            ).order_by(CheckinRecord.actual_time.asc())
        )
        records = list(records_result.scalars().all())

        def record_minutes(r: CheckinRecord) -> int:
            """记录时刻相对当日 0 点的分钟数（次日凌晨部分 >1440）"""
            return int((r.actual_time - day_start).total_seconds() // 60)

        cross_rows: list[dict] = []
        normal_rows: list[dict] = []

        # 4. 当日计划行：匹配区间判定已打卡（区间含跨日延伸段）
        for plan in today_plans:
            plan_records = [r for r in records if r.plan_id == plan.id and r.actual_time is not None]
            times = sorted(plan.notification_times, key=lambda nt: nt.notification_time)
            if not times:
                continue
            windows = self.compute_day_windows(plan, day_date, times)
            for i, t in enumerate(times):
                start_min, end_min = windows["intervals"][i]
                matched = [
                    r for r in plan_records if start_min <= record_minutes(r) < end_min
                ]
                row = {
                    "plan_name": plan.name,
                    "plan_remark": plan.remark or "",
                    "notification_time": t.notification_time.strftime("%H:%M"),
                    "checked": bool(matched),
                    "first_actual_time": matched[0].actual_time.isoformat() if matched else None,
                    "last_actual_time": matched[-1].actual_time.isoformat() if matched else None,
                    "checkin_count": len(matched),
                    "is_cross_day": False,
                }
                normal_rows.append(row)

        # 5. 跨天记录行：前一日有效计划的末次提醒，匹配查看日凌晨 [0, 前日延伸结束) 的记录
        for plan in prev_plans:
            times = sorted(plan.notification_times, key=lambda nt: nt.notification_time)
            if not times:
                continue
            last = times[-1]
            prev_ext_end = self._last_reminder_ext_end_minutes(plan, prev_date, times)
            prev_ext_today = prev_ext_end - 1440  # 前日补打窗口在查看日的结束分钟
            if prev_ext_today <= 0:
                continue
            matched = [
                r for r in records if r.plan_id == plan.id and record_minutes(r) < prev_ext_today
            ]
            if not matched:
                continue
            cross_rows.append({
                "plan_name": plan.name,
                "plan_remark": plan.remark or "",
                "notification_time": last.notification_time.strftime("%H:%M"),
                "checked": True,
                "first_actual_time": matched[0].actual_time.isoformat(),
                "last_actual_time": matched[-1].actual_time.isoformat(),
                "checkin_count": len(matched),
                "is_cross_day": True,
            })

        # 跨天行（按实际打卡时间升序）在前，当日行（按提醒时间升序）在后
        normal_rows.sort(key=lambda x: x["notification_time"])
        return cross_rows + normal_rows

    # ==================== 匹配区间计算（调度器/站内信已读判定复用） ====================

    @staticmethod
    def _is_plan_on_date(plan: CheckinPlan, day_date: date) -> bool:
        """
        计划在某日是否为有效提醒日（日期范围内 + 频率类型命中）
        - repeat_type=0 每天：为兼容历史数据仍按 repeat_weekdays 位掩码判定（新计划恒 127）
        - repeat_type=1 指定日期：日期清单命中
        - repeat_type=2 按上次打卡间隔：next_remind_date <= 当日（到期后未打卡每天提醒，
          打卡成功后 next_remind_date 前移，当日后的日期不再命中）
        注意：调用方须预加载 repeat_dates（selectinload），否则异步懒加载会报错
        """
        if plan.start_date > day_date or plan.end_date < day_date:
            return False
        repeat_type = plan.repeat_type if plan.repeat_type is not None else 0
        if repeat_type == 1:
            return any(rd.repeat_date == day_date for rd in (plan.repeat_dates or []))
        if repeat_type == 2:
            return plan.next_remind_date is not None and day_date >= plan.next_remind_date
        weekdays = plan.repeat_weekdays if plan.repeat_weekdays is not None else 127
        return bool(weekdays & (1 << day_date.weekday()))

    @staticmethod
    def _is_plan_on_date_for_display(
        plan: CheckinPlan, day_date: date, last_checkin_before: date | None
    ) -> bool:
        """
        记录页历史口径的提醒日判定
        - 滚动间隔（repeat_type=2）的 next_remind_date 会随打卡前移，无法反推历史到期日，
          按「当日之前最近一次打卡日（无则开始日期）+ 间隔」重建：
          到期日 = base + 间隔，day_date >= 到期日 即当日应提醒（逾期持续提醒）
        - 其余频率类型直接复用 _is_plan_on_date
        """
        repeat_type = plan.repeat_type if plan.repeat_type is not None else 0
        if repeat_type != 2:
            return CheckinService._is_plan_on_date(plan, day_date)
        if plan.start_date > day_date or plan.end_date < day_date:
            return False
        if not plan.repeat_interval_days:
            return False
        base_date = last_checkin_before or plan.start_date
        due_date = base_date + timedelta(days=plan.repeat_interval_days)
        return day_date >= due_date

    @staticmethod
    def _last_followup_offset_minutes(plan_time: PlanNotificationTime) -> int:
        """
        某提醒时间点末次催办相对提醒时间的偏移分钟
        - count=3（默认三段式）：档位2对末次提醒固定 +60 分钟
        - count=2（自定义等间隔）：末次（第2次）提醒为 +间隔分钟
        - count=1（仅准时）：无催办，偏移 0
        """
        count = plan_time.followup_count if plan_time.followup_count is not None else 3
        if count == 3:
            return 60
        if count == 2:
            return plan_time.followup_interval_min or 10
        return 0

    @staticmethod
    def _last_reminder_ext_end_minutes(
        plan: CheckinPlan, day_date: date, times: list[PlanNotificationTime]
    ) -> int:
        """
        某日末次提醒匹配区间的结束分钟（相对当日 0 点，恒 >= 1440）
        - 跨日延伸终点 = min(跨日中点, 末次催办触发点 + 30 分钟宽限)
          跨日中点 = 昨日末次提醒与次日首提醒的中点（次日非提醒日时无中点，直接取催办+30）
        - 恒不小于 1440：跨日延伸只延长、不缩短当日区间（当日部分始终覆盖至 24:00，
          与升级前的全天无留白行为一致）
        """
        if not times:
            return 1440
        last = times[-1]
        m = last.notification_time.hour * 60 + last.notification_time.minute
        followup_end = (
            m + CheckinService._last_followup_offset_minutes(last) + CROSS_DAY_GRACE_MINUTES
        )
        next_day = day_date + timedelta(days=1)
        if CheckinService._is_plan_on_date(plan, next_day):
            first = times[0]
            next_first = first.notification_time.hour * 60 + first.notification_time.minute
            cross_mid = (m + next_first + 1440) // 2
            end = min(cross_mid, followup_end)
        else:
            end = followup_end
        return max(1440, end)

    @staticmethod
    def compute_day_windows(
        plan: CheckinPlan, day_date: date, times: list[PlanNotificationTime]
    ) -> dict:
        """
        计算某计划某日的完整匹配窗口
        - intervals：各提醒时间的匹配区间 [(start, end)]（分钟，末次 end 可 >1440 跨日延伸）
          - 首条：[前一日补打窗口在本日的结束点, midpoint(t1, t2)]（无延伸时起点为 0）
          - 中间：[midpoint(t_{i-1}, t_i), midpoint(t_i, t_{i+1})]
          - 末条：[midpoint(t_{n-1}, t_n), 跨日延伸终点]
        - prev_ext_end：前一日末次提醒补打窗口在本日的结束分钟（0=前一日无延伸）
        """
        prev_ext_end = 0
        if CheckinService._is_plan_on_date(plan, day_date - timedelta(days=1)):
            prev_ext = CheckinService._last_reminder_ext_end_minutes(
                plan, day_date - timedelta(days=1), times
            )
            prev_ext_end = max(0, prev_ext - 1440)

        intervals: list[tuple[int, int]] = []
        n = len(times)
        for i, t in enumerate(times):
            m = t.notification_time.hour * 60 + t.notification_time.minute
            if i == 0:
                start = prev_ext_end  # 口径C：首区间起点让位于前一日补打窗口，保证时间轴连续
            else:
                prev_m = times[i - 1].notification_time.hour * 60 + times[i - 1].notification_time.minute
                start = (prev_m + m) // 2
            if i < n - 1:
                next_m = times[i + 1].notification_time.hour * 60 + times[i + 1].notification_time.minute
                end = (m + next_m) // 2
            else:
                end = CheckinService._last_reminder_ext_end_minutes(plan, day_date, times)
            intervals.append((start, end))
        return {"intervals": intervals, "prev_ext_end": prev_ext_end}
