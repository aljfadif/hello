import csv
import io
from typing import Dict, Iterable, List, Tuple

from openpyxl import load_workbook
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from .. import db
from ..models import LogisticsUser, Vehicle

VEHICLE_FIELDS = [
    "fleet_name",
    "driver_name",
    "phone",
    "primary_route",
    "plate_number",
    "logistics_park",
    "owner_id",
]

EXCEL_HEADER_MAP = {
    "车队": "fleet_name",
    "司机姓名": "driver_name",
    "手机号": "phone",
    "主要路线": "primary_route",
    "路线": "primary_route",  # 支持简化的列名
    "车牌号": "plate_number",
    "所属物流员": "owner_name",
}

# 反向映射：字段名 -> 中文列名（用于导出）
EXCEL_FIELD_TO_HEADER = {
    "fleet_name": "车队",
    "driver_name": "司机姓名",
    "phone": "手机号",
    "primary_route": "主要路线",
    "plate_number": "车牌号",
    "owner_name": "所属物流员",
}


class VehicleConflictError(Exception):
    """Raised when vehicle creation fails due to duplicates."""


def normalize_plate(plate: str) -> str:
    return (plate or "").strip().upper()


def resolve_owner(owner_id: int | str | None, fallback_user_id: int | None) -> LogisticsUser | None:
    if owner_id:
        try:
            owner_id = int(owner_id)
        except (TypeError, ValueError):
            owner_id = None
        if owner_id:
            return LogisticsUser.query.get(owner_id)
    if fallback_user_id:
        return LogisticsUser.query.get(fallback_user_id)
    return None


def resolve_owner_by_name(owner_name: str | None) -> LogisticsUser | None:
    if not owner_name:
        return None
    normalized = owner_name.strip()
    if not normalized:
        return None
    return (
        LogisticsUser.query.filter(func.lower(LogisticsUser.name) == normalized.lower())
        .order_by(LogisticsUser.id.asc())
        .first()
    )


def sync_owner_and_logistics_park(vehicle: Vehicle, owner: LogisticsUser | None = None, logistics_park: str | None = None):
    """同步所属物流员和物流园字段：设置owner时自动设置logistics_park，设置logistics_park时自动匹配owner"""
    if owner:
        # 如果设置了owner，将logistics_park设置为owner的姓名
        vehicle.owner = owner
        vehicle.logistics_park = owner.name
    elif logistics_park:
        # 如果设置了logistics_park，尝试匹配物流员
        matched_owner = resolve_owner_by_name(logistics_park)
        if matched_owner:
            vehicle.owner = matched_owner
        vehicle.logistics_park = logistics_park


def create_or_update_vehicle(data: Dict, actor: Dict) -> Tuple[Vehicle, str]:
    """Create vehicle or update blank/未知 fields if plate exists."""
    plate = normalize_plate(data.get("plate_number"))
    if not plate:
        raise ValueError("车牌号不能为空")

    vehicle = Vehicle.query.filter_by(plate_number=plate).first()
    owner = resolve_owner(data.get("owner_id"), actor.get("user_id"))
    logistics_park = data.get("logistics_park")

    if vehicle:
        # 检查是否允许更新：车队为"个人"时允许更新所有字段
        is_personal_fleet = vehicle.fleet_name == "个人"
        
        # Update only if existing has unknown/blank fields, or fleet is "个人"
        fields_to_check = [
            "fleet_name",
            "driver_name",
            "phone",
            "primary_route",
        ]
        updated = False
        for field in fields_to_check:
            new_value = data.get(field)
            if not new_value:
                continue
            current_value = getattr(vehicle, field)
            
            # 如果车队为"个人"，允许更新所有字段
            if is_personal_fleet:
                if new_value != current_value:
                    setattr(vehicle, field, new_value)
                    updated = True
            # 如果路线不一样，需要更新（无论车队是否为"个人"）
            elif field == "primary_route":
                if new_value != current_value:
                    setattr(vehicle, field, new_value)
                    updated = True
            # 其他字段：只更新空值或"未知"
            else:
                if not current_value or current_value == "未知":
                    setattr(vehicle, field, new_value)
                    updated = True

        # 同步所属物流员和物流园（只有在实际改变时才更新）
        old_owner_id = vehicle.owner_id
        old_logistics_park = vehicle.logistics_park
        
        if owner or logistics_park:
            sync_owner_and_logistics_park(vehicle, owner, logistics_park)
            # 检查是否真的改变了
            if vehicle.owner_id != old_owner_id or vehicle.logistics_park != old_logistics_park:
                updated = True
        elif data.get("owner_id") is not None or logistics_park is not None:
            # 即使值为空，也更新（清空）
            if data.get("owner_id") is not None:
                if vehicle.owner_id is not None:
                    vehicle.owner_id = None
                    vehicle.logistics_park = None
                    updated = True
            if logistics_park is not None:
                old_logistics_park_before = vehicle.logistics_park
                sync_owner_and_logistics_park(vehicle, None, logistics_park)
                if vehicle.logistics_park != old_logistics_park_before:
                    updated = True

        if not updated:
            raise VehicleConflictError("车辆档案中已存在该车牌，且无可更新字段。")

        vehicle.updated_by_role = actor.get("role")
        vehicle.updated_by_name = actor.get("name")
        db.session.commit()
        return vehicle, "updated"

    # create new
    vehicle = Vehicle(
        fleet_name=data.get("fleet_name") or "未知",
        driver_name=data.get("driver_name") or "未知",
        phone=data.get("phone"),
        primary_route=data.get("primary_route"),
        plate_number=plate,
        created_by_role=actor.get("role"),
        created_by_name=actor.get("name"),
    )
    # 同步所属物流员和物流园
    sync_owner_and_logistics_park(vehicle, owner, logistics_park)
    db.session.add(vehicle)
    try:
        db.session.commit()
    except IntegrityError as exc:
        db.session.rollback()
        raise VehicleConflictError("车牌号已存在，创建失败。") from exc
    return vehicle, "created"


def bulk_create(vehicles: Iterable[Dict], actor: Dict) -> dict:
    stats = {"created": 0, "updated": 0, "skipped": 0, "errors": []}
    for idx, row in enumerate(vehicles, start=1):
        try:
            _, action = create_or_update_vehicle(row, actor)
            stats[action] += 1
        except VehicleConflictError as exc:
            stats["skipped"] += 1
            stats["errors"].append(f"第{idx}行：{exc}")
        except Exception as exc:  # pylint: disable=broad-except
            db.session.rollback()
            stats["errors"].append(f"第{idx}行：{exc}")
    return stats


def import_from_csv(file_storage, actor: Dict) -> dict:
    stream = io.StringIO(file_storage.stream.read().decode("utf-8-sig"))
    reader = csv.DictReader(stream)
    required_headers = {"fleet_name", "driver_name", "plate_number"}
    if not required_headers.issubset(set(reader.fieldnames or [])):
        raise ValueError("CSV必须包含 fleet_name, driver_name, plate_number")

    return bulk_create(reader, actor)


def import_from_excel(file_storage, actor: Dict) -> dict:
    content = file_storage.read()
    if not content:
        raise ValueError("Excel 文件为空")

    workbook = load_workbook(io.BytesIO(content), data_only=True)
    sheet = workbook.active
    rows = sheet.iter_rows(values_only=True)
    try:
        headers = next(rows)
    except StopIteration as exc:
        raise ValueError("Excel 文件中没有数据") from exc

    header_keys: List[str | None] = []
    for header in headers:
        normalized = (str(header).strip() if header is not None else "")
        header_keys.append(EXCEL_HEADER_MAP.get(normalized))

    required_headers = {"fleet_name", "driver_name", "plate_number"}
    provided_headers = {key for key in header_keys if key}
    if not required_headers.issubset(provided_headers):
        raise ValueError("Excel 必须包含 车队、司机姓名、车牌号 列")

    stats = {"created": 0, "updated": 0, "skipped": 0, "errors": []}

    for idx, row in enumerate(rows, start=2):
        payload: Dict[str, str] = {}
        owner_name = None
        for key, value in zip(header_keys, row):
            if not key:
                continue
            text_value = str(value).strip() if value is not None else ""
            if key == "owner_name":
                owner_name = text_value
            else:
                payload[key] = text_value

        if not payload.get("plate_number"):
            stats["skipped"] += 1
            stats["errors"].append(f"第{idx}行：缺少车牌号，已跳过")
            continue

        owner = resolve_owner_by_name(owner_name)
        if owner:
            payload["owner_id"] = owner.id

        try:
            _, action = create_or_update_vehicle(payload, actor)
            stats[action] += 1
        except VehicleConflictError as exc:
            stats["skipped"] += 1
            stats["errors"].append(f"第{idx}行：{exc}")
        except Exception as exc:  # pylint: disable=broad-except
            db.session.rollback()
            stats["errors"].append(f"第{idx}行：{exc}")

    return stats


def export_vehicles(query) -> Tuple[str, str]:
    """Return CSV string + filename."""
    output = io.StringIO()
    writer = csv.writer(output)
    # 使用中文列名，与Excel导入格式一致
    writer.writerow(
        [
            EXCEL_FIELD_TO_HEADER["fleet_name"],
            EXCEL_FIELD_TO_HEADER["driver_name"],
            EXCEL_FIELD_TO_HEADER["phone"],
            EXCEL_FIELD_TO_HEADER["primary_route"],
            EXCEL_FIELD_TO_HEADER["plate_number"],
            EXCEL_FIELD_TO_HEADER["owner_name"],
        ]
    )
    for vehicle in query:
        writer.writerow(
            [
                vehicle.fleet_name or "",
                vehicle.driver_name or "",
                vehicle.phone or "",
                vehicle.primary_route or "",
                vehicle.plate_number or "",
                vehicle.owner.name if vehicle.owner else "",
            ]
        )

    filename = "vehicles_export.csv"
    return output.getvalue(), filename

