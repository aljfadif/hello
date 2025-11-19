from functools import wraps

from flask import flash, redirect, session, url_for


def login_required(role=None):
    """Guard routes that require authentication and optional role."""

    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if not session.get("role"):
                flash("请先登录。", "warning")
                return redirect(url_for("auth.login_page"))

            if role and session.get("role") != role:
                flash("无权访问该页面。", "danger")
                return redirect(url_for("auth.login_page"))

            return func(*args, **kwargs)

        return wrapper

    return decorator

