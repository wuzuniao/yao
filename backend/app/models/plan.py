from datetime import date

from sqlalchemy import Column, BigInteger, String, Integer, Date, SmallInteger, DateTime, Time, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from ..core.database import Base

# 计划结束日期哨兵值：end_mode=2（长期不结束）时写入 end_date，
# 保证调度查询（end_date >= notify_date）零改动即永续；展示层按 end_mode 分支处理
PLAN_END_DATE_SENTINEL = date(9999, 12, 31)


class CheckinPlan(Base):
    """
    打卡计划主表 ORM 模型（对应 wuzuniao_yao.checkin_plans 表）
    --------------------------------------------------------------------------
    用户创建的每个打卡/通知计划，包含日期范围、重复星期、结束方式、状态等
    """

    __tablename__ = "checkin_plans"

    id = Column(BigInteger, primary_key=True, index=True)
    user_id = Column(BigInteger, nullable=False, index=True, comment="创建者用户ID")
    name = Column(String(100), nullable=False, comment="计划名称")
    remark = Column(String(255), nullable=True, comment="备注/描述")
    start_date = Column(Date, nullable=False, comment="开始日期")
    end_date = Column(Date, nullable=False, comment="结束日期（end_mode=2时存9999-12-31哨兵）")
    repeat_weekdays = Column(SmallInteger, nullable=False, default=127, comment="重复星期位掩码（兼容字段，新计划恒为127=每天）")
    repeat_type = Column(SmallInteger, nullable=False, default=0, comment="频率类型：0-每天，1-指定日期，2-按上次打卡间隔")
    repeat_interval_days = Column(Integer, nullable=True, comment="按上次打卡间隔天数（repeat_type=2时生效）")
    next_remind_date = Column(Date, nullable=True, comment="下次提醒日期（repeat_type=2时维护）")
    end_mode = Column(SmallInteger, nullable=False, default=0, comment="结束方式：0-按end_date，2-长期不结束")
    status = Column(SmallInteger, nullable=False, default=1, comment="状态：1-进行中，2-暂停，0-已结束")
    priority = Column(Integer, nullable=False, default=3, comment="优先级：数字越小优先级越高（范围0-3，默认3）")
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # 关联关系：通知时间点列表、关联通知渠道列表、指定打卡日期列表
    notification_times = relationship("PlanNotificationTime", back_populates="plan", cascade="all, delete-orphan")
    channels = relationship("PlanNotificationChannel", back_populates="plan", cascade="all, delete-orphan")
    repeat_dates = relationship("PlanRepeatDate", back_populates="plan", cascade="all, delete-orphan")


class PlanRepeatDate(Base):
    """
    计划指定打卡日期表 ORM 模型（对应 wuzuniao_yao.plan_repeat_dates 表）
    --------------------------------------------------------------------------
    repeat_type=1（指定日期）时生效，仅这些日期需要打卡；
    首末日期即计划的开始/结束日期，最后一日次日计划自动结束
    """

    __tablename__ = "plan_repeat_dates"

    id = Column(BigInteger, primary_key=True, index=True)
    plan_id = Column(BigInteger, ForeignKey("checkin_plans.id"), nullable=False, index=True, comment="所属计划ID")
    repeat_date = Column(Date, nullable=False, comment="指定打卡日期")
    created_at = Column(DateTime, server_default=func.now())

    plan = relationship("CheckinPlan", back_populates="repeat_dates")


class PlanNotificationTime(Base):
    """
    每日通知时间点表 ORM 模型（对应 wuzuniao_yao.plan_notification_times 表）
    --------------------------------------------------------------------------
    每个计划可设置多个通知时刻（如 08:00、20:00），每个时刻可独立配置提醒次数与间隔
    """

    __tablename__ = "plan_notification_times"

    id = Column(BigInteger, primary_key=True, index=True)
    plan_id = Column(BigInteger, ForeignKey("checkin_plans.id"), nullable=False, index=True, comment="所属计划ID")
    notification_time = Column(Time, nullable=False, comment="每日通知时刻（HH:MM:SS）")
    followup_count = Column(Integer, nullable=False, default=3, comment="提醒总次数（含准时）：3=默认三段式，1/2=自定义等间隔")
    followup_interval_min = Column(Integer, nullable=False, default=10, comment="自定义等间隔分钟（5-60，followup_count=3时不生效）")
    created_at = Column(DateTime, server_default=func.now())

    plan = relationship("CheckinPlan", back_populates="notification_times")


class PlanNotificationChannel(Base):
    """
    计划-通知渠道关联表 ORM 模型（对应 wuzuniao_yao.plan_notification_channels 表）
    --------------------------------------------------------------------------
    多对多关联：一个计划可绑定多个渠道，一个渠道可用于多个计划
    """

    __tablename__ = "plan_notification_channels"

    id = Column(BigInteger, primary_key=True, index=True)
    plan_id = Column(BigInteger, ForeignKey("checkin_plans.id"), nullable=False, index=True, comment="计划ID")
    channel_id = Column(BigInteger, nullable=False, index=True, comment="渠道ID")
    created_at = Column(DateTime, server_default=func.now())

    plan = relationship("CheckinPlan", back_populates="channels")
