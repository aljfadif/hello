# 🚀 Zeabur 快速部署指南

## 5 步完成部署

### 第 1 步：准备代码并推送到 GitHub

```bash
# 1. 初始化 Git（如果还没有）
git init

# 2. 添加所有文件
git add .

# 3. 提交代码
git commit -m "准备部署到 Zeabur"

# 4. 在 GitHub 上创建新仓库（访问 https://github.com/new）
#    仓库名例如：cars-platform

# 5. 连接远程仓库并推送
git remote add origin https://github.com/你的用户名/cars-platform.git
git branch -M main
git push -u origin main
```

### 第 2 步：在 Zeabur 创建项目

1. 访问 [Zeabur Dashboard](https://dash.zeabur.com) 并登录
2. 点击 **"New Project"** 创建新项目
3. 选择 **"Import from GitHub"** 并授权 GitHub 访问
4. 选择你刚创建的仓库
5. Zeabur 会自动检测到 Dockerfile 并开始构建

### 第 3 步：添加 MySQL 数据库

1. 在 Zeabur 项目中，点击 **"Add Service"**
2. 选择 **"MySQL"** 服务
3. Zeabur 会自动创建数据库并设置 `DATABASE_URL` 环境变量

### 第 4 步：配置环境变量

在 Zeabur 项目设置中找到 **"Environment Variables"**，添加：

**必需变量：**
```
SECRET_KEY=你的随机密钥（可以用这个命令生成：python -c "import secrets; print(secrets.token_hex(32))"）
```

**可选变量（如果需要邮件功能）：**
```
MAIL_SERVER=smtp.dingtalk.com
MAIL_PORT=465
MAIL_USE_SSL=True
MAIL_USERNAME=jiaoshaohan0822@dingtalk.com
MAIL_PASSWORD=你的邮箱密码或授权码
MAIL_DEFAULT_SENDER=jiaoshaohan0822@dingtalk.com
```

### 第 5 步：初始化数据库

1. 等待部署完成后，在 Zeabur Dashboard 中找到你的服务
2. 点击 **"Terminal"** 标签
3. 运行以下命令初始化数据库：

```bash
flask --app app init-db
```

## ✅ 完成！

部署完成后，Zeabur 会提供一个公网 URL，例如：
- `https://your-app.zeabur.app`

**登录信息：**
- 管理员账号：`admin`
- 首次登录后建议修改密码

## 📝 重要提示

1. **自动部署**：每次推送代码到 GitHub，Zeabur 会自动重新部署
2. **文件存储**：上传的文件在容器重启后会丢失，建议后续集成云存储
3. **查看日志**：在 Zeabur Dashboard 中可以查看应用日志

## 🆘 遇到问题？

查看 [DEPLOY.md](DEPLOY.md) 获取详细的故障排查指南。

