from datetime import date

from sqlalchemy import func

from .. import db
from ..models import DailyRegister, LogisticsUser, Vehicle


def data_overview():
    return {
        "logistics_total": LogisticsUser.query.count(),
        "vehicle_total": Vehicle.query.count(),
        "fleet_total": db.session.query(func.count(func.distinct(Vehicle.fleet_name))).scalar()
        or 0,
        "driver_total": db.session.query(func.count(func.distinct(Vehicle.driver_name))).scalar()
        or 0,
    }


def today_submission_rankings(target_date: date | None = None):
    target_date = target_date or date.today()
    rows = (
        db.session.query(
            LogisticsUser.name,
            func.count(Vehicle.id).label("count"),
        )
        .join(Vehicle, Vehicle.owner_id == LogisticsUser.id)
        .filter(func.date(Vehicle.created_at) == target_date)
        .group_by(LogisticsUser.id)
        .order_by(func.count(Vehicle.id).desc())
        .all()
    )
    return [{"name": row.name, "count": row.count} for row in rows]


def lifetime_rankings():
    rows = (
        db.session.query(
            LogisticsUser.name,
            func.count(func.distinct(Vehicle.fleet_name)).label("fleet_total"),
            func.count(Vehicle.id).label("vehicle_total"),
        )
        .join(Vehicle, Vehicle.owner_id == LogisticsUser.id)
        .group_by(LogisticsUser.id)
        .order_by(
            func.count(func.distinct(Vehicle.fleet_name)).desc(),
            func.count(Vehicle.id).desc(),
        )
        .all()
    )
    return [
        {
            "name": row.name,
            "fleet_total": row.fleet_total,
            "vehicle_total": row.vehicle_total,
        }
        for row in rows
    ]


def register_missing_submission(user_id: int, target_date: date, note: str | None = None):
    record = DailyRegister.query.filter_by(user_id=user_id, register_date=target_date).first()
    if record:
        record.note = note
        db.session.commit()
        return record, "updated"

    record = DailyRegister(user_id=user_id, register_date=target_date, note=note)
    db.session.add(record)
    db.session.commit()
    return record, "created"


def monthly_registers(year: int, month: int):
    rows = (
        DailyRegister.query.filter(
            func.extract("year", DailyRegister.register_date) == year,
            func.extract("month", DailyRegister.register_date) == month,
        )
        .order_by(DailyRegister.register_date.desc())
        .all()
    )
    return rows


def auto_register_missing_submissions(target_date: date | None = None):
    """
    自动登记今天未提交车辆信息的人员。
    返回 (created_count, updated_count) 元组。
    """
    target_date = target_date or date.today()
    
    # 找出今天有提交的物流员ID
    submitted_user_ids = (
        db.session.query(Vehicle.owner_id)
        .filter(func.date(Vehicle.created_at) == target_date)
        .distinct()
        .all()
    )
    submitted_user_ids = {row[0] for row in submitted_user_ids if row[0] is not None}
    
    # 找出所有活跃的物流员
    all_users = LogisticsUser.query.filter(LogisticsUser.is_active == True).all()
    
    created_count = 0
    updated_count = 0
    
    for user in all_users:
        # 如果该用户今天没有提交，则自动登记
        if user.id not in submitted_user_ids:
            existing = DailyRegister.query.filter_by(
                user_id=user.id, register_date=target_date
            ).first()
            
            if existing:
                # 如果已存在记录，更新备注（如果为空）
                if not existing.note:
                    existing.note = "自动登记：今日未提交"
                    updated_count += 1
            else:
                # 创建新记录
                record = DailyRegister(
                    user_id=user.id,
                    register_date=target_date,
                    note="自动登记：今日未提交",
                )
                db.session.add(record)
                created_count += 1
    
    if created_count > 0 or updated_count > 0:
        db.session.commit()
    return created_count, updated_count


def missing_submission_counts():
    """
    统计每个用户的未提交累计次数（按降序排列）。
    """
    rows = (
        db.session.query(
            LogisticsUser.name,
            func.count(DailyRegister.id).label("count"),
        )
        .join(DailyRegister, DailyRegister.user_id == LogisticsUser.id)
        .group_by(LogisticsUser.id)
        .order_by(func.count(DailyRegister.id).desc())
        .all()
    )
    return [{"name": row.name, "count": row.count} for row in rows]

