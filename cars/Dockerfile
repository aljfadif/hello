FROM python:3.12-slim

# 设置工作目录（Zeabur 可能期望 /src）
WORKDIR /src

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    gcc \
    default-libmysqlclient-dev \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件
COPY requirements.txt .

# 安装 Python 依赖
RUN pip install --no-cache-dir -r requirements.txt

# 复制应用代码
COPY . .

# 创建必要的目录
RUN mkdir -p uploads exports

# 设置环境变量
ENV FLASK_APP=app
ENV PYTHONUNBUFFERED=1

# 暴露端口（Zeabur 使用环境变量 PORT）
EXPOSE ${PORT:-5000}

# 使用 gunicorn 启动应用（支持动态端口）
CMD gunicorn --bind 0.0.0.0:${PORT:-5000} --workers 2 --timeout 120 wsgi:app

