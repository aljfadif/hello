from flask import (
    Blueprint,
    Response,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from sqlalchemy import func

from .. import db
from ..decorators import login_required
from ..models import LogisticsUser, Vehicle
from ..services import vehicles as vehicle_service

logistics_bp = Blueprint("logistics", __name__, template_folder="../templates/logistics")


@logistics_bp.before_request
@login_required(role="logistics")
def before_request():
    return None


@logistics_bp.route("/dashboard", methods=["GET"])
def dashboard():
    user_id = session.get("user_id")
    vehicles = (
        Vehicle.query.filter_by(owner_id=user_id).order_by(Vehicle.updated_at.desc()).all()
    )

    stats = {
        "vehicle_total": len(vehicles),
        "fleet_total": db.session.query(func.count(func.distinct(Vehicle.fleet_name)))
        .filter(Vehicle.owner_id == user_id)
        .scalar()
        or 0,
        "driver_total": db.session.query(func.count(func.distinct(Vehicle.driver_name)))
        .filter(Vehicle.owner_id == user_id)
        .scalar()
        or 0,
    }

    return render_template("logistics/dashboard.html", vehicles=vehicles, stats=stats)


@logistics_bp.route("/vehicles", methods=["POST"])
def create_vehicle():
    user_id = session.get("user_id")
    actor = {"role": "logistics", "name": session.get("name"), "user_id": user_id}
    data = request.form.to_dict()
    try:
        vehicle, action = vehicle_service.create_or_update_vehicle(data, actor)
        if action == "updated":
            # 车牌号重复，已更新
            update_info = []
            if vehicle.updated_by_name:
                update_info.append(f"更新人：{vehicle.updated_by_name}")
            if vehicle.updated_at:
                update_info.append(f"更新时间：{vehicle.updated_at.strftime('%Y-%m-%d %H:%M:%S')}")
            update_record = "，".join(update_info) if update_info else "更新记录信息"
            flash(f"您填写的车牌号重复，已更新，{update_record}。", "warning")
        else:
            flash("车辆信息提交成功。", "success")
    except vehicle_service.VehicleConflictError as exc:
        flash(str(exc), "danger")
    except Exception as exc:  # pylint: disable=broad-except
        flash(f"提交失败：{exc}", "danger")
    return redirect(url_for("logistics.dashboard"))


@logistics_bp.route("/vehicles/<int:vehicle_id>", methods=["POST"])
def update_vehicle(vehicle_id):
    user_id = session.get("user_id")
    vehicle = Vehicle.query.get_or_404(vehicle_id)
    if vehicle.owner_id != user_id:
        flash("只能修改自己填写的车辆。", "danger")
        return redirect(url_for("logistics.dashboard"))

    for field in ["fleet_name", "driver_name", "phone", "primary_route"]:
        new_value = request.form.get(field)
        if new_value:
            setattr(vehicle, field, new_value)
    
    # 同步所属物流员和物流园（物流员更新时，自动设置为当前登录的物流员，物流园等于物流员姓名）
    owner = LogisticsUser.query.get(user_id)
    if owner:
        # 物流员更新时，无论输入什么，都设置为当前登录的物流员，物流园等于物流员姓名
        vehicle_service.sync_owner_and_logistics_park(vehicle, owner, None)
    
    vehicle.updated_by_role = "logistics"
    vehicle.updated_by_name = session.get("name")
    db.session.commit()
    flash("车辆信息已更新。", "success")
    return redirect(url_for("logistics.dashboard"))


@logistics_bp.route("/vehicles/import-excel", methods=["POST"])
def import_vehicles_excel():
    user_id = session.get("user_id")
    file = request.files.get("file")
    if not file:
        flash("请上传 Excel 文件。", "warning")
        return redirect(url_for("logistics.dashboard"))

    filename = (file.filename or "").lower()
    if not filename.endswith((".xlsx", ".xlsm", ".xls")):
        flash("仅支持扩展名为 .xlsx/.xlsm/.xls 的 Excel 文件。", "warning")
        return redirect(url_for("logistics.dashboard"))

    actor = {"role": "logistics", "name": session.get("name"), "user_id": user_id}
    try:
        stats = vehicle_service.import_from_excel(file, actor)
        flash(
            f"Excel 导入完成，新增 {stats['created']} 条，更新 {stats['updated']} 条，跳过 {stats['skipped']} 条。",
            "success",
        )
        if stats.get("errors"):
            flash("；".join(stats["errors"][:5]), "warning")
    except Exception as exc:  # pylint: disable=broad-except
        flash(f"Excel 导入失败：{exc}", "danger")
    return redirect(url_for("logistics.dashboard"))


@logistics_bp.route("/vehicles/export", methods=["GET"])
def export_vehicle():
    user_id = session.get("user_id")
    query = Vehicle.query.filter_by(owner_id=user_id).order_by(Vehicle.updated_at.desc()).all()
    csv_content, filename = vehicle_service.export_vehicles(query)
    filename = f"my_vehicles_{filename}"
    return Response(
        csv_content,
        mimetype="text/csv",
        headers={"Content-disposition": f"attachment; filename={filename}"},
    )

