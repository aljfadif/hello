# Zeabur 部署指南

本文档说明如何将车辆信息收集平台部署到 Zeabur 云平台。

## 前置准备

1. **Zeabur 账号**：访问 [zeabur.com](https://zeabur.com) 注册账号
2. **GitHub 账号**：将代码推送到 GitHub 仓库（Zeabur 通过 GitHub 部署）
3. **MySQL 数据库**：准备一个 MySQL 数据库（可以使用 Zeabur 的数据库服务或外部数据库）

## 部署步骤

### 1. 将代码推送到 GitHub

```bash
# 初始化 Git 仓库（如果还没有）
git init

# 添加所有文件
git add .

# 提交
git commit -m "Initial commit for Zeabur deployment"

# 在 GitHub 上创建新仓库，然后推送
git remote add origin https://github.com/yourusername/your-repo-name.git
git branch -M main
git push -u origin main
```

### 2. 在 Zeabur 创建项目

1. 登录 [Zeabur Dashboard](https://dash.zeabur.com)
2. 点击 "New Project" 创建新项目
3. 选择 "Import from GitHub" 并授权 GitHub 访问
4. 选择你的仓库

### 3. 配置数据库

#### 选项 A：使用 Zeabur 的 MySQL 服务（推荐）

1. 在 Zeabur 项目中，点击 "Add Service"
2. 选择 "MySQL" 服务
3. Zeabur 会自动创建数据库并设置 `DATABASE_URL` 环境变量

#### 选项 B：使用外部 MySQL 数据库

1. 在项目设置中找到 "Environment Variables"
2. 添加环境变量：
   ```
   DATABASE_URL=mysql+pymysql://username:password@host:port/database_name
   ```

### 4. 配置环境变量

在 Zeabur 项目设置中添加以下环境变量：

#### 必需的环境变量

```
SECRET_KEY=your-secret-key-here  # 生成一个随机字符串作为密钥
DATABASE_URL=mysql+pymysql://...  # 如果使用外部数据库，需要手动设置
```

#### 可选的环境变量（邮件功能）

```
MAIL_SERVER=smtp.dingtalk.com
MAIL_PORT=465
MAIL_USE_SSL=True
MAIL_USERNAME=jiaoshaohan0822@dingtalk.com
MAIL_PASSWORD=your-email-password
MAIL_DEFAULT_SENDER=jiaoshaohan0822@dingtalk.com
```

#### 其他可选配置

```
UPLOAD_FOLDER=uploads
EXPORT_FOLDER=exports
```

### 5. 初始化数据库

部署完成后，需要在 Zeabur 的终端中初始化数据库：

1. 在 Zeabur Dashboard 中，找到你的服务
2. 点击 "Terminal" 标签
3. 运行以下命令：

```bash
flask --app app init-db
```

这将创建所有必要的数据库表并初始化管理员账号。

### 6. 访问应用

部署完成后，Zeabur 会提供一个 URL（例如：`https://your-app.zeabur.app`）

- **管理员登录**：使用用户名 `admin` 登录（首次登录后建议修改密码）
- **物流员登录**：需要在管理员后台创建物流员账号

## 重要提示

### 文件存储

⚠️ **注意**：Zeabur 使用容器化部署，文件系统是临时的。上传的文件在容器重启后会丢失。

**解决方案**：
1. 使用云存储服务（如 AWS S3、阿里云 OSS 等）
2. 或者使用 Zeabur 的持久化存储（如果支持）

### 数据库迁移

如果后续需要修改数据库结构：

```bash
# 在 Zeabur 终端中运行
flask --app app db migrate -m "description"
flask --app app db upgrade
```

### 查看日志

在 Zeabur Dashboard 中可以查看应用日志，用于调试和监控。

## 故障排查

### 应用无法启动

1. 检查环境变量是否正确设置
2. 检查数据库连接是否正常
3. 查看日志中的错误信息

### 数据库连接失败

1. 确认 `DATABASE_URL` 格式正确
2. 检查数据库是否允许外部连接
3. 确认数据库用户名和密码正确

### 邮件发送失败

1. 检查邮件服务器配置
2. 确认钉钉邮箱已开启 SMTP 服务
3. 使用授权码而非登录密码

## 更新应用

每次推送代码到 GitHub 后，Zeabur 会自动检测并重新部署应用。

如果需要手动触发部署：
1. 在 Zeabur Dashboard 中点击 "Redeploy"

## 成本说明

Zeabur 提供免费额度，超出后按使用量计费。建议：
- 使用免费 MySQL 数据库（如果可用）
- 监控资源使用情况
- 根据实际需求选择合适的服务规格

