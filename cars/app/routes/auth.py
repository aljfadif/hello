from datetime import datetime

from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from .. import db
from ..models import LogisticsUser, LoginEvent

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/", methods=["GET"])
def login_page():
    users = LogisticsUser.query.filter_by(is_active=True).order_by(LogisticsUser.name).all()
    return render_template("login.html", logistics_users=users)


@auth_bp.route("/login", methods=["POST"])
def login():
    role = request.form.get("role")
    name = (request.form.get("name") or "").strip()

    if not role or not name:
        flash("请输入姓名并选择登录身份。", "warning")
        return redirect(url_for("auth.login_page"))

    session.clear()
    session.permanent = True

    if role == "admin":
        if name.lower() != "admin":
            flash("管理员用户名固定为 admin。", "danger")
            return redirect(url_for("auth.login_page"))
        session["role"] = "admin"
        session["name"] = "admin"
        session["user_id"] = None
        _log_login(role, name)
        return redirect(url_for("admin.vehicles"))

    if role == "logistics":
        user = LogisticsUser.query.filter_by(name=name).first()
        if not user:
            flash("未找到该物流员，请联系管理员创建账号。", "danger")
            return redirect(url_for("auth.login_page"))
        session["role"] = "logistics"
        session["name"] = user.name
        session["user_id"] = user.id
        user.last_login_at = datetime.utcnow()
        db.session.commit()
        _log_login(role, user.name, user.id)
        return redirect(url_for("logistics.dashboard"))

    flash("未知的登录身份。", "danger")
    return redirect(url_for("auth.login_page"))


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("您已退出登录。", "info")
    return redirect(url_for("auth.login_page"))


def _log_login(role: str, name: str, user_id: int | None = None):
    event = LoginEvent(role=role, name=name, user_id=user_id)
    db.session.add(event)
    db.session.commit()

