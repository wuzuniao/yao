from datetime import date, datetime
from fastapi import APIRouter, Depends, HTTPException, Path, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.database import get_db
from ...core.deps import get_current_user_id
from ...core.rate_limit import limit_authenticated
from ...schemas.checkin_record import CreateCheckin
from ...services.checkin_service import CheckinService
from ...utils.timezone import SHANGHAI_TZ

router = APIRouter()


def _record_to_dict(record) -> dict:
    """将 CheckinRecord 对象转换为响应字典"""
    return {
        "id": record.id,
        "user_id": record.user_id,
        "plan_id": record.plan_id,
        "plan_time_id": record.plan_time_id,
        "actual_time": record.actual_time.isoformat() if record.actual_time else None,
    }


def _parse_date_range(start: str, end: str) -> tuple[date, date]:
    """解析并校验 YYYY-MM-DD 起止日期（结束日期不得早于开始日期）"""
    try:
        start_date = datetime.strptime(start, "%Y-%m-%d").date()
        end_date = datetime.strptime(end, "%Y-%m-%d").date()
    except ValueError:
        raise HTTPException(status_code=400, detail="日期格式不正确，应为 YYYY-MM-DD")
    if end_date < start_date:
        raise HTTPException(status_code=400, detail="结束日期不能早于开始日期")
    return start_date, end_date


@router.post("", dependencies=[Depends(limit_authenticated)])
async def create_checkin(
    payload: CreateCheckin,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """
    创建打卡记录（user_id 来自 JWT）
    - 允许重复打卡（同一计划同一时间点可多次打卡，由 CheckinService.create_checkin 校验计划/时间点归属）
    """
    service = CheckinService(db)
    try:
        actual_time = datetime.fromisoformat(payload.actual_time)
    except ValueError:  # pragma: no cover — CreateCheckin.validate_actual_time 已拦截非法格式
        raise HTTPException(status_code=400, detail="打卡时间格式不正确")
    # 确保写入数据库的是 naive Shanghai datetime（无 tzinfo）
    # 前端应发送无时区后缀的本地时间字符串（如 2026-07-02T14:30:00）
    # 若前端误传带时区的字符串（如 ...Z 或 ...+08:00），转换为上海时间后去除时区标记
    if actual_time.tzinfo is not None:
        actual_time = actual_time.astimezone(SHANGHAI_TZ).replace(tzinfo=None)
    try:
        record = await service.create_checkin(
            user_id=user_id,
            plan_id=payload.plan_id,
            plan_time_id=payload.plan_time_id,
            actual_time=actual_time,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {
        "code": 0,
        "msg": "打卡成功",
        "data": _record_to_dict(record),
    }


@router.get("/today", dependencies=[Depends(limit_authenticated)])
async def list_today_checkins(
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """查询当前登录用户今日所有打卡记录（user_id 来自 JWT）"""
    service = CheckinService(db)
    records = await service.list_today_by_user(user_id)
    return {
        "code": 0,
        "msg": "success",
        "data": [_record_to_dict(r) for r in records],
    }


@router.get("/today/{plan_id}", dependencies=[Depends(limit_authenticated)])
async def list_today_checkins_by_plan(
    plan_id: int = Path(..., gt=0, description="计划ID，必须为正整数"),
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """查询当前登录用户今日某计划的打卡记录（user_id 来自 JWT，返回已打卡的时间点ID列表）"""
    service = CheckinService(db)
    records = await service.list_today_by_plan(user_id, plan_id)
    return {
        "code": 0,
        "msg": "success",
        "data": {
            "checked_time_ids": [r.plan_time_id for r in records],
            "records": [_record_to_dict(r) for r in records],
        },
    }


@router.get("/month", dependencies=[Depends(limit_authenticated)])
async def list_month_checkins(
    year: int = Query(..., ge=2000, le=9999, description="年份，2000-9999"),
    month: int = Query(..., ge=1, le=12, description="月份，1-12"),
    plan_status: int | None = Query(
        None, ge=0, le=2, description="计划状态筛选：1-进行中 2-暂停 0-已结束，缺省为全部"
    ),
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """
    查询当前登录用户某月有打卡记录的日期列表（user_id 来自 JWT）
    - 用于日历小绿点标识
    - 返回 checked_days：当月有打卡记录的日期（day of month）列表
    - plan_status 非空时仅返回该状态计划产生的打卡日期
    """
    service = CheckinService(db)
    checked_days = await service.list_by_month(user_id, year, month, plan_status)
    return {
        "code": 0,
        "msg": "success",
        "data": {
            "checked_days": checked_days,
        },
    }


@router.get("/range", dependencies=[Depends(limit_authenticated)])
async def get_range_stats(
    start: str = Query(..., description="开始日期，格式 YYYY-MM-DD"),
    end: str = Query(..., description="结束日期，格式 YYYY-MM-DD"),
    plan_status: int | None = Query(
        None, ge=0, le=2, description="计划状态筛选：1-进行中 2-暂停 0-已结束，缺省为全部"
    ),
    plan_id: int | None = Query(None, gt=0, description="计划ID筛选，缺省为全部计划"),
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """
    查询当前登录用户指定日期区间的打卡统计（user_id 来自 JWT）
    - 用于记录页「年 / 自定义」粒度的总览卡片与打卡时间趋势折线图
    - 返回区间内有打卡记录的计划数、总打卡次数、逐计划打卡次数，
      以及按提醒时间点拆分的每日首次打卡时刻（前端每个时间点渲染一条折线）
    - plan_status 非空时仅统计该状态的计划
    - plan_id 非空时仅统计该计划的打卡（记录页「查记录」选中单个计划后的图表）
    """
    start_date, end_date = _parse_date_range(start, end)
    service = CheckinService(db)
    data = await service.list_range_stats(user_id, start_date, end_date, plan_status, plan_id)
    return {
        "code": 0,
        "msg": "success",
        "data": data,
    }


@router.get("/plans", dependencies=[Depends(limit_authenticated)])
async def list_range_plans(
    start: str = Query(..., description="开始日期，格式 YYYY-MM-DD"),
    end: str = Query(..., description="结束日期，格式 YYYY-MM-DD"),
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """
    查询指定日期区间内有打卡记录的可选计划列表（user_id 来自 JWT）
    - 用于记录页右上角「查记录」计划下拉
    - 不限计划当前状态，只要区间内存在打卡记录即返回
    """
    start_date, end_date = _parse_date_range(start, end)
    service = CheckinService(db)
    plans = await service.list_plans_with_checkins(user_id, start_date, end_date)
    return {
        "code": 0,
        "msg": "success",
        "data": {"plans": plans},
    }


@router.get("/plan-records", dependencies=[Depends(limit_authenticated)])
async def list_plan_records(
    plan_id: int = Query(..., gt=0, description="计划ID，必须为正整数"),
    start: str = Query(..., description="开始日期，格式 YYYY-MM-DD"),
    end: str = Query(..., description="结束日期，格式 YYYY-MM-DD"),
    page: int = Query(1, ge=1, description="页码，从1开始"),
    limit: int = Query(20, ge=1, le=100, description="每页数量，1-100"),
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """
    查询某计划指定日期区间内的打卡明细（user_id 来自 JWT，分页）
    - 用于记录页「查记录」选中计划后的打卡明细（按打卡时间倒序，懒加载分页）
    - 每条记录包含实际打卡时间与归属的当前提醒时间点
    """
    start_date, end_date = _parse_date_range(start, end)
    service = CheckinService(db)
    data = await service.list_plan_records(user_id, plan_id, start_date, end_date, page, limit)
    return {
        "code": 0,
        "msg": "success",
        "data": data,
    }


@router.get("/day", dependencies=[Depends(limit_authenticated)])
async def list_day_checkins(
    date: str = Query(..., description="日期，格式 YYYY-MM-DD，如 2026-06-15"),
    plan_status: int | None = Query(
        None, ge=0, le=2, description="计划状态筛选：1-进行中 2-暂停 0-已结束，缺省为全部"
    ),
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """
    查询当前登录用户某天的打卡详情（user_id 来自 JWT，含计划提醒时间）
    - 返回当天所有有效计划（不限状态，可按 plan_status 过滤）的提醒时间及打卡状态
    - 已打卡：checked=true + actual_time
    - 未打卡：checked=false，actual_time=null
    """
    service = CheckinService(db)
    try:
        day_date = datetime.strptime(date, "%Y-%m-%d").date()
    except ValueError:
        raise HTTPException(status_code=400, detail="日期格式不正确，应为 YYYY-MM-DD")
    detail = await service.list_day_detail(user_id, day_date, plan_status)
    return {
        "code": 0,
        "msg": "success",
        "data": detail,
    }
