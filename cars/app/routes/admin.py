import csv
import io
from datetime import date, datetime

from flask import (
    Blueprint,
    Response,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError

from .. import db
from ..decorators import login_required
from ..models import LogisticsUser, LoginEvent, Vehicle
from ..services import analytics as analytics_service
from ..services import email as email_service
from ..services import vehicles as vehicle_service

admin_bp = Blueprint("admin", __name__, template_folder="../templates/admin")


@admin_bp.before_request
@login_required(role="admin")
def before_request():
    """All admin routes require admin login."""
    return None


@admin_bp.route("/vehicles", methods=["GET"])
def vehicles():
    search = request.args.get("q", "").strip()
    page = request.args.get("page", 1, type=int)
    per_page = 20  # 每页显示20条记录
    
    query = Vehicle.query

    if search:
        like = f"%{search}%"
        query = query.filter(
            or_(
                Vehicle.fleet_name.ilike(like),
                Vehicle.driver_name.ilike(like),
                Vehicle.plate_number.ilike(like),
            )
        )

    pagination = query.order_by(Vehicle.updated_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    vehicles_list = pagination.items
    overview = analytics_service.data_overview()
    logistics_users = LogisticsUser.query.filter_by(is_active=True).order_by(LogisticsUser.name).all()

    return render_template(
        "admin/vehicles.html",
        vehicles=vehicles_list,
        pagination=pagination,
        overview=overview,
        logistics_users=logistics_users,
        search=search,
    )


@admin_bp.route("/vehicles", methods=["POST"])
def create_vehicle():
    data = request.form.to_dict()
    actor = {"role": "admin", "name": session.get("name"), "user_id": None}
    try:
        vehicle, action = vehicle_service.create_or_update_vehicle(data, actor)
        flash(
            f"车辆 {vehicle.plate_number} 已{ '创建' if action == 'created' else '更新' }。",
            "success",
        )
    except vehicle_service.VehicleConflictError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("admin.vehicles"))


@admin_bp.route("/vehicles/<int:vehicle_id>", methods=["POST"])
def update_vehicle(vehicle_id):
    vehicle = Vehicle.query.get_or_404(vehicle_id)
    for field in [
        "fleet_name",
        "driver_name",
        "phone",
        "primary_route",
        "plate_number",
    ]:
        setattr(vehicle, field, request.form.get(field) or getattr(vehicle, field))

    # 同步所属物流员和物流园
    owner_id = request.form.get("owner_id")
    logistics_park = request.form.get("logistics_park")
    owner = None
    if owner_id:
        owner = LogisticsUser.query.get(int(owner_id))
    vehicle_service.sync_owner_and_logistics_park(vehicle, owner, logistics_park)

    vehicle.updated_by_role = "admin"
    vehicle.updated_by_name = session.get("name")
    try:
        db.session.commit()
        flash("车辆信息已更新。", "success")
    except IntegrityError:
        db.session.rollback()
        flash("车牌号已存在，更新失败。", "danger")
    return redirect(url_for("admin.vehicles"))


@admin_bp.route("/vehicles/delete", methods=["POST"])
def delete_vehicles():
    ids = [int(_id) for _id in request.form.getlist("vehicle_ids")]
    if ids:
        Vehicle.query.filter(Vehicle.id.in_(ids)).delete(synchronize_session=False)
        db.session.commit()
        flash(f"已删除 {len(ids)} 条车辆记录。", "info")
    return redirect(url_for("admin.vehicles"))


@admin_bp.route("/vehicles/delete-all", methods=["POST"])
def delete_all_vehicles():
    count = Vehicle.query.count()
    if count > 0:
        Vehicle.query.delete()
        db.session.commit()
        flash(f"已清除全部 {count} 条车辆记录。", "info")
    else:
        flash("没有可删除的车辆记录。", "info")
    return redirect(url_for("admin.vehicles"))


@admin_bp.route("/vehicles/import-excel", methods=["POST"])
def import_vehicles_excel():
    file = request.files.get("file")
    if not file:
        flash("请上传 Excel 文件。", "warning")
        return redirect(url_for("admin.vehicles"))

    filename = (file.filename or "").lower()
    if not filename.endswith((".xlsx", ".xlsm", ".xls")):
        flash("仅支持扩展名为 .xlsx/.xlsm/.xls 的 Excel 文件。", "warning")
        return redirect(url_for("admin.vehicles"))

    actor = {"role": "admin", "name": session.get("name"), "user_id": None}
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
    return redirect(url_for("admin.vehicles"))


@admin_bp.route("/vehicles/export", methods=["GET"])
def export_vehicles():
    query = Vehicle.query.order_by(Vehicle.updated_at.desc()).all()
    csv_content, filename = vehicle_service.export_vehicles(query)
    return Response(
        csv_content,
        mimetype="text/csv",
        headers={"Content-disposition": f"attachment; filename={filename}"},
    )


# ---------------- Logistics User management ------------------------------ #


@admin_bp.route("/logistics", methods=["GET"])
def logistics_index():
    users = LogisticsUser.query.order_by(LogisticsUser.created_at.desc()).all()
    logs = LoginEvent.query.order_by(LoginEvent.logged_at.desc()).limit(50).all()
    return render_template("admin/logistics.html", users=users, logs=logs)


@admin_bp.route("/logistics", methods=["POST"])
def create_logistics():
    name = request.form.get("name")
    email = request.form.get("email")
    if not name:
        flash("物流员姓名必填。", "warning")
        return redirect(url_for("admin.logistics_index"))

    if LogisticsUser.query.filter_by(name=name).first():
        flash("该姓名已存在。", "danger")
        return redirect(url_for("admin.logistics_index"))

    user = LogisticsUser(name=name.strip(), email=email)
    db.session.add(user)
    db.session.commit()
    flash("物流员已创建。", "success")
    return redirect(url_for("admin.logistics_index"))


@admin_bp.route("/logistics/<int:user_id>", methods=["POST"])
def update_logistics(user_id):
    user = LogisticsUser.query.get_or_404(user_id)
    user.name = request.form.get("name") or user.name
    user.email = request.form.get("email") or user.email
    user.is_active = bool(request.form.get("is_active"))
    db.session.commit()
    flash("物流员信息已更新。", "success")
    return redirect(url_for("admin.logistics_index"))


@admin_bp.route("/logistics/<int:user_id>/delete", methods=["POST"])
def delete_logistics(user_id):
    user = LogisticsUser.query.get_or_404(user_id)
    if user.vehicles.count():
        flash("该物流员仍有车辆记录，无法删除。", "danger")
        return redirect(url_for("admin.logistics_index"))
    db.session.delete(user)
    db.session.commit()
    flash("物流员账户已删除。", "info")
    return redirect(url_for("admin.logistics_index"))


# ---------------- Analytics ---------------------------------------------- #


@admin_bp.route("/analytics", methods=["GET"])
def analytics_home():
    # 自动登记今天未提交的人员
    auto_created, auto_updated = analytics_service.auto_register_missing_submissions()
    if auto_created > 0 or auto_updated > 0:
        flash(
            f"已自动登记 {auto_created} 条未提交记录，更新 {auto_updated} 条记录。",
            "info",
        )
    
    overview = analytics_service.data_overview()
    today_rank = analytics_service.today_submission_rankings()
    lifetime_rank = analytics_service.lifetime_rankings()
    missing_counts = analytics_service.missing_submission_counts()
    users = LogisticsUser.query.order_by(LogisticsUser.name).all()
    month = request.args.get("month")
    year = request.args.get("year")
    today = date.today()
    year = int(year) if year else today.year
    month = int(month) if month else today.month
    registers = analytics_service.monthly_registers(year, month)

    return render_template(
        "admin/analytics.html",
        overview=overview,
        today_rank=today_rank,
        lifetime_rank=lifetime_rank,
        missing_counts=missing_counts,
        users=users,
        registers=registers,
        year=year,
        month=month,
    )


@admin_bp.route("/analytics/register", methods=["POST"])
def analytics_register():
    user_id = int(request.form.get("user_id"))
    target_date = request.form.get("register_date")
    note = request.form.get("note")
    if not target_date:
        flash("请提供登记日期。", "warning")
        return redirect(url_for("admin.analytics_home"))
    target_date = datetime.strptime(target_date, "%Y-%m-%d").date()
    analytics_service.register_missing_submission(user_id, target_date, note)
    flash("登记完成。", "success")
    return redirect(url_for("admin.analytics_home"))


@admin_bp.route("/analytics/export", methods=["GET"])
def analytics_export():
    today_rank = analytics_service.today_submission_rankings()
    lifetime_rank = analytics_service.lifetime_rankings()
    import io

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["当日物流员提交量排行"])
    writer.writerow(["姓名", "提交车辆数"])
    for row in today_rank:
        writer.writerow([row["name"], row["count"]])
    writer.writerow([])
    writer.writerow(["累计车队/车辆排行"])
    writer.writerow(["姓名", "车队数量", "车辆数量"])
    for row in lifetime_rank:
        writer.writerow([row["name"], row["fleet_total"], row["vehicle_total"]])

    csv_data = buffer.getvalue()
    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-disposition": "attachment; filename=analytics.csv"},
    )


@admin_bp.route("/analytics/send-report", methods=["POST"])
def send_analytics_report():
    """批量发送数据分析报表邮件给所有有邮箱的物流员"""
    success, message = email_service.send_analytics_report_to_all()
    
    if success:
        flash(message, "success")
    else:
        flash(message, "danger")
    
    return redirect(url_for("admin.analytics_home"))
