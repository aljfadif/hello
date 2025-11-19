from datetime import date, datetime

from sqlalchemy import UniqueConstraint, func

from . import db


class TimestampMixin:
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(
        db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )


class LogisticsUser(db.Model, TimestampMixin):
    __tablename__ = "logistics_users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), unique=True, nullable=False)
    email = db.Column(db.String(120))
    last_login_at = db.Column(db.DateTime)
    is_active = db.Column(db.Boolean, default=True)

    vehicles = db.relationship(
        "Vehicle",
        backref="owner",
        lazy="dynamic",
        foreign_keys="Vehicle.owner_id",
    )

    def __repr__(self):
        return f"<LogisticsUser {self.name}>"


class Vehicle(db.Model, TimestampMixin):
    __tablename__ = "vehicles"
    __table_args__ = (
        UniqueConstraint("plate_number", name="uq_vehicle_plate"),
    )

    id = db.Column(db.Integer, primary_key=True)
    fleet_name = db.Column(db.String(120), nullable=False)
    driver_name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(32))
    primary_route = db.Column(db.String(255))
    plate_number = db.Column(db.String(32), nullable=False)
    logistics_park = db.Column(db.String(120))
    owner_id = db.Column(db.Integer, db.ForeignKey("logistics_users.id"))
    created_by_role = db.Column(db.String(32))
    created_by_name = db.Column(db.String(64))
    updated_by_role = db.Column(db.String(32))
    updated_by_name = db.Column(db.String(64))

    def to_dict(self):
        return {
            "id": self.id,
            "fleet_name": self.fleet_name,
            "driver_name": self.driver_name,
            "phone": self.phone,
            "primary_route": self.primary_route,
            "plate_number": self.plate_number,
            "logistics_park": self.logistics_park,
            "owner_id": self.owner_id,
            "owner_name": self.owner.name if self.owner else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class LoginEvent(db.Model):
    __tablename__ = "login_events"

    id = db.Column(db.Integer, primary_key=True)
    role = db.Column(db.String(32), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("logistics_users.id"))
    name = db.Column(db.String(64), nullable=False)
    logged_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship("LogisticsUser", backref="login_events", lazy="joined")


class DailyRegister(db.Model, TimestampMixin):
    __tablename__ = "daily_registers"
    __table_args__ = (
        UniqueConstraint("user_id", "register_date", name="uq_daily_register"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("logistics_users.id"), nullable=False)
    register_date = db.Column(db.Date, default=date.today, nullable=False)
    note = db.Column(db.String(255))

    user = db.relationship("LogisticsUser", backref="daily_registers", lazy="joined")


def seed_admin():
    """Placeholder for CLI compatibility."""
    return True


# ---- Query helpers ------------------------------------------------------- #


def vehicles_for_user(user_id):
    return (
        Vehicle.query.filter(Vehicle.owner_id == user_id)
        .order_by(Vehicle.updated_at.desc())
        .all()
    )


def daily_vehicle_count_per_user(target_date):
    return (
        db.session.query(LogisticsUser.name, func.count(Vehicle.id).label("count"))
        .join(Vehicle, Vehicle.owner_id == LogisticsUser.id)
        .filter(func.date(Vehicle.created_at) == target_date)
        .group_by(LogisticsUser.id)
        .order_by(func.count(Vehicle.id).desc())
        .all()
    )


def fleet_rankings():
    unique_fleet_subquery = (
        db.session.query(
            Vehicle.owner_id,
            func.count(func.distinct(Vehicle.fleet_name)).label("fleet_total"),
            func.count(Vehicle.id).label("vehicle_total"),
        )
        .group_by(Vehicle.owner_id)
        .subquery()
    )

    return (
        db.session.query(
            LogisticsUser.name,
            unique_fleet_subquery.c.fleet_total,
            unique_fleet_subquery.c.vehicle_total,
        )
        .join(unique_fleet_subquery, unique_fleet_subquery.c.owner_id == LogisticsUser.id)
        .order_by(unique_fleet_subquery.c.fleet_total.desc())
        .all()
    )

