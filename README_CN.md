# API 状态监控系统

一个全面的 API 模型性能监控系统，完全按照 CLAUDE.md 中的技术规格构建。

## 功能特性

- **实时监控**: 跟踪不同分组/提供商的模型性能表现
- **多模型类型支持**: 支持文本模型（TPS重点）和媒体模型（时长重点）
- **30分钟聚合**: 每30分钟自动数据收集和聚合
- **状态分级**: 基于可配置阈值自动评估状态（正常/降级/故障）
- **时间序列可视化**: 显示历史性能的交互式图表
- **管理界面**: 模型、分组、阈值和数据源的配置管理
- **数据导出**: CSV导出功能用于分析
- **无数据处理**: 当没有新数据时智能复制前一快照

## 系统架构

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   远端 MySQL    │    │   聚合器服务    │    │  本地数据库     │
│  (oneapi.logs)  │◄───│                │───►│   (快照数据)    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                                       │
┌─────────────────┐    ┌─────────────────┐            │
│     前端界面    │◄───│   API 服务      │◄───────────┘
│   (Next.js)     │    │   (FastAPI)     │
└─────────────────┘    └─────────────────┘
```

## 快速开始

### 环境要求

- Docker 和 Docker Compose
- 访问包含 `oneapi.logs` 表的 MySQL 数据库

### 1. 克隆和配置

```bash
git clone <仓库地址>
cd status-dashboard
cp .env.example .env
```

### 2. 配置环境

编辑 `.env` 文件并设置您的配置。以下是所有可用的环境变量：

```env
# 本地数据库配置
DATABASE_URL=mysql+pymysql://user:password@localhost:3306/statusdb  # 完整数据库连接字符串（可替代单独的 DB_* 变量）
DB_ROOT_PASSWORD=status_root_pwd    # Docker 容器的 MySQL root 密码
DB_NAME=statusdb                    # 本地数据库名称
DB_USER=statususer                  # 本地数据库用户
DB_PASSWORD=status_pwd              # 本地数据库密码
DB_PORT=3307                        # 本地数据库端口（外部）

# 远端数据库 (oneapi.logs) - 源数据
REMOTE_DB_HOST=localhost            # 远端 MySQL 主机
REMOTE_DB_PORT=3306                 # 远端 MySQL 端口
REMOTE_DB_NAME=oneapi               # 远端数据库名称
REMOTE_DB_USER=readonly             # 远端数据库用户（应具有只读权限）
REMOTE_DB_PASSWORD=password         # 远端数据库密码

# JWT 认证
JWT_SECRET_KEY=your-secret-key-change-in-production-please  # JWT 签名密钥（生产环境务必修改！）
JWT_ALGORITHM=HS256                 # JWT 算法
JWT_EXPIRE_MINUTES=30               # JWT 令牌过期时间

# 管理员用户配置
DEFAULT_ADMIN_USERNAME=admin        # 默认管理员用户名
DEFAULT_ADMIN_PASSWORD=admin123     # 默认管理员密码（生产环境务必修改！）

# 服务端口
API_PORT=8000                       # 后端 API 服务端口
FRONTEND_PORT=3000                  # 前端服务端口
HTTP_PORT=80                        # Nginx HTTP 端口
HTTPS_PORT=443                      # Nginx HTTPS 端口

# 聚合器配置
AGG_WINDOW_MINUTES=30               # 聚合窗口大小（分钟）
USE_TIME_UNIT=ms                    # 源数据中的时间单位（'ms' 或 's'）

# 应用程序配置
PUBLIC_BASE_URL=http://localhost:8000    # 公共 API 基础 URL
CORS_ORIGINS=["http://localhost:3000"]   # 允许的 CORS 源（JSON 数组格式）
```

**重要安全提示：**
- 在生产环境中务必将 `JWT_SECRET_KEY` 修改为强且唯一的值
- 首次登录后立即更改 `DEFAULT_ADMIN_PASSWORD`
- 对所有数据库连接使用强密码
- 将 `REMOTE_DB_USER` 限制为对 logs 表的只读权限

### 3. 启动服务

```bash
docker-compose up -d
```

### 4. 访问仪表板

- **用户仪表板**: http://localhost （或配置的端口）
- **管理界面**: http://localhost/admin （默认：admin/admin123）
- **API文档**: http://localhost:8000/docs

## 数据源要求

您的远端 MySQL 数据库应该有一个包含以下字段的 `logs` 表：

```sql
CREATE TABLE logs (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    model_name VARCHAR(128) NOT NULL,
    token_group VARCHAR(128),
    prompt_tokens BIGINT,
    completion_tokens BIGINT,
    use_time BIGINT,  -- 毫秒或秒
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    -- 用于成功率跟踪的可选字段：
    is_success BOOLEAN,
    http_code INT,
    error_code VARCHAR(64)
);
```

## 系统配置

### 1. 管理员访问

1. 访问 http://localhost/admin
2. 使用默认凭据登录（admin/admin123）
3. 配置模型、分组和阈值

### 2. 模型和分组

- **模型**: 定义要监控的AI模型（例如：gpt-4o, claude-3-5）
- **分组**: 定义提供商/配置（例如：azure, openai, default）
- **映射**: 关联模型与分组

### 3. 阈值设置

为不同指标配置警报阈值：
- **文本模型**: TPS（每秒Token数）、成功率
- **媒体模型**: 时长（毫秒）、成功率

### 4. 数据源

配置到包含原始日志的远端数据库的连接。

## 手动操作

### 运行手动聚合

```bash
# 聚合当前窗口
docker-compose exec aggregator python main.py manual

# 聚合特定时间
docker-compose exec aggregator python main.py manual "2025-09-05T10:00:00"

# 回填日期范围
docker-compose exec aggregator python main.py backfill "2025-09-05T00:00:00" "2025-09-05T23:59:59"
```

### 数据库迁移

```bash
# 运行迁移
docker-compose exec api alembic upgrade head

# 创建新迁移
docker-compose exec api alembic revision --autogenerate -m "描述"
```

## API 接口

### 公开接口（无需认证）

- `GET /api/public/models` - 列出所有模型及最新状态
- `GET /api/public/models/{id}/latest` - 模型详情及分组状态
- `GET /api/public/models/{id}/groups/{group_id}/series` - 时间序列数据
- `GET /api/public/export.csv` - 导出数据为CSV

### 管理接口（需要认证）

- `POST /api/admin/login` - 管理员登录
- `GET /api/admin/config` - 获取所有配置
- `POST/PATCH/DELETE /api/admin/models` - 模型管理
- `POST/PATCH/DELETE /api/admin/groups` - 分组管理
- `POST/PATCH/DELETE /api/admin/thresholds` - 阈值管理
- `POST /api/admin/datasources` - 数据源管理

## 监控

### 健康检查

- **API**: http://localhost:8000/healthz
- **系统**: 检查Docker容器状态

### 日志查看

```bash
# 查看聚合器日志
docker-compose logs -f aggregator

# 查看API日志
docker-compose logs -f api
```

## 开发环境

### 后端开发

```bash
cd backend
pip install -r ../requirements.txt
export PYTHONPATH=.
uvicorn app.main:app --reload
```

### 前端开发

```bash
cd frontend
npm install
npm run dev
```

### 数据库设置

```bash
# 创建迁移
alembic revision --autogenerate -m "初始化"

# 运行迁移
alembic upgrade head
```

## 生产部署

### 1. 安全配置

- 更改默认管理员密码
- 使用强JWT密钥
- 配置HTTPS和SSL证书
- 限制数据库访问

### 2. 监控

- 设置容器监控
- 配置日志聚合
- 设置服务故障警报

### 3. 备份

- 定期数据库备份
- 配置备份
- 日志保留策略

## 故障排除

### 常见问题

1. **聚合器未运行**: 检查远端数据库连接性
2. **无数据显示**: 验证模型/分组映射和数据源配置
3. **认证错误**: 检查JWT配置和管理员用户设置
4. **时区问题**: 确保所有服务使用一致的UTC时间

### 调试命令

```bash
# 测试远端数据库连接
docker-compose exec aggregator python -c "from src.remote_fetcher import RemoteFetcher; print(RemoteFetcher().test_connection())"

# 检查本地数据库
docker-compose exec db mysql -u statususer -p statusdb

# 查看容器日志
docker-compose logs <服务名称>
```

## 测试数据

项目包含示例数据脚本用于测试：

```bash
# 在您的oneapi数据库中运行
mysql -h your_host -u your_user -p oneapi < scripts/sample-data.sql
```

## 快速启动脚本

使用提供的启动脚本快速开始：

```bash
chmod +x scripts/start.sh
./scripts/start.sh
```

## 连接测试

测试系统连接：

```bash
python scripts/test-connection.py
```

## 技术栈

- **后端**: FastAPI, SQLAlchemy, Alembic, MySQL
- **前端**: Next.js, React, TypeScript, TailwindCSS
- **图表**: ECharts
- **认证**: JWT + bcrypt
- **部署**: Docker Compose + Nginx
- **定时任务**: APScheduler
- **数据处理**: NumPy, Pandas

## 许可证

本项目采用 MIT 许可证 - 详见 LICENSE 文件。