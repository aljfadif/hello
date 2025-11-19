import os
from datetime import timedelta


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key")
    # 支持 Zeabur 的 DATABASE_URL 格式（可能包含 mysql:// 或 mysql+pymysql://）
    database_url = os.environ.get("DATABASE_URL", "mysql+pymysql://root:jiaoshaohan@localhost:3306/cars")
    # 如果 DATABASE_URL 是 mysql:// 格式，转换为 mysql+pymysql://
    if database_url.startswith("mysql://") and not database_url.startswith("mysql+pymysql://"):
        database_url = database_url.replace("mysql://", "mysql+pymysql://", 1)
    SQLALCHEMY_DATABASE_URI = database_url
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SESSION_COOKIE_SECURE = False
    REMEMBER_COOKIE_DURATION = timedelta(days=7)
    UPLOAD_FOLDER = os.environ.get("UPLOAD_FOLDER", "uploads")
    EXPORT_FOLDER = os.environ.get("EXPORT_FOLDER", "exports")
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5MB upload limit
    JSON_AS_ASCII = False
    
    # Email configuration
    MAIL_SERVER = os.environ.get("MAIL_SERVER", "smtp.dingtalk.com")
    MAIL_PORT = int(os.environ.get("MAIL_PORT", 465))
    MAIL_USE_TLS = os.environ.get("MAIL_USE_TLS", "False").lower() == "true"
    MAIL_USE_SSL = os.environ.get("MAIL_USE_SSL", "True").lower() == "true"
    MAIL_USERNAME = os.environ.get("MAIL_USERNAME", "jiaoshaohan0822@dingtalk.com")
    MAIL_PASSWORD = os.environ.get("MAIL_PASSWORD", "")
    MAIL_DEFAULT_SENDER = os.environ.get("MAIL_DEFAULT_SENDER", "jiaoshaohan0822@dingtalk.com")


