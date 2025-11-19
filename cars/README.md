## 销售一部车辆信息收集平台

基于 Flask + MySQL + 原生 HTML/CSS/JS 打造的轻量级后台，用于管理员与物流员协同维护车辆、车队与司机档案，并提供实时数据分析、导入导出与交互式工作流。

### 功能提要

- **登录门户**：仅输入姓名即可登录。`admin` 保留为管理员账号，其余姓名需在物流员管理中创建后方可登录。
- **管理员后台**
  - 车辆信息：搜索、批量操作、导出、单/多条录入、CSV 及 Excel 批量导入（可按“所属物流园”自动分配物流员）。
  - 车队/司机概览：展示当前系统中的车队数、车辆数、司机数。
  - 物流员管理：增删改查、查看登录日志、重置统计。
  - 数据分析：同日提交量排行、累计车队与个人车队排行、未提交登记、概览与多维度导出。
- **物流员工作台**
  - 单条、批量及文件导入车辆信息。
  - “未知字段补录”智能合并：若车牌已存在且有字段为“未知”，自动补全；否则阻止重复录入。
  - 数据概览与自有车辆的编辑同步。

### 核心数据模型

| 表名 | 关键字段 | 说明 |
| --- | --- | --- |
| `logistics_users` | `id`, `name`, `email`, `last_login_at`, `is_active` | 物流员主数据 |
| `vehicles` | `id`, `fleet_name`, `driver_name`, `phone`, `primary_route`, `plate_number`, `logistics_park`, `owner_id`, `created_by_id` | 车辆档案，新增 `logistics_park` 表示所属物流园，车牌唯一 |
| `login_events` | `id`, `role`, `user_id`, `name`, `logged_at` | 记录管理员/物流员登录 |
| `daily_registers` | `id`, `user_id`, `register_date`, `note` | “当日未提交”登记 |

所有统计（提交量、车队数、司机数等）均基于 `vehicles` 表实时计算，以避免重复维护冗余字段。

### 本地启动

1. 安装依赖

   ```bash
   python -m venv .venv
   .venv\Scripts\activate  # Windows
   pip install -r requirements.txt
   ```

2. 配置数据库

  - 新建 MySQL 数据库，例如 `cars_db`。
  - 在环境变量中写入 `DATABASE_URL=mysql+mysqlconnector://user:pwd@host:3306/cars_db`（也可在 IDE 中配置）。
  - 运行 `flask --app app init-db` 自动创建基础表，如使用旧版本数据库，请执行迁移或参考 `schema.sql` 手动新增 `logistics_park` 列。

3. 运行

   ```bash
   flask --app app run --debug
   ```

### 部署到 Zeabur

详细部署说明请参考 [DEPLOY.md](DEPLOY.md)

快速步骤：
1. 将代码推送到 GitHub
2. 在 Zeabur 创建项目并连接 GitHub 仓库
3. 配置数据库和环境变量
4. 在终端运行 `flask --app app init-db` 初始化数据库

### 目录结构

```
├── app/
│   ├── __init__.py          # create_app，注册蓝图/扩展
│   ├── models.py            # SQLAlchemy 数据模型
│   ├── services/            # 领域服务 & 统计逻辑
│   ├── routes/              # auth / admin / logistics 蓝图
│   ├── templates/           # login + admin + logistics 页面
│   └── static/              # Tailwind/Alpine 构建的样式与脚本
├── app.py                   # 入口，仅用于本地运行
├── config.py
├── requirements.txt
├── Dockerfile               # Docker 部署配置
├── .dockerignore            # Docker 忽略文件
├── schema.sql               # MySQL 建表脚本
└── DEPLOY.md                # 部署指南
```

