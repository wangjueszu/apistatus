下面是一份**可直接交给其它 AI/工程团队落地实现**的详细开发文档（技术规格 + 实施指南）。我已把您给出的要点全部结构化，并补充了工程上需要但当前尚未明确的部分。文档末尾附「**需您补充/确认**」清单；即使暂未补充，也不影响先行开发，默认值与兜底方案已给出。

---

# API 状态页系统（Status Dashboard）技术规格 v1.0

## 0. 摘要

* **目标**：构建一个供普通用户查看、对内可配置的「大模型调用状态」网页，展示**各模型**及其**分组**在最近一次与历史周期内的性能/稳定性数据。
* **关键特性**

  * 模型分组对比（如：gpt-4o 的 default/微软/OpenAI/OpenAI原价等分组）
  * 文本模型关注：**吞吐速度（tokens/s）**
  * 图片/视频模型关注：**完成时长（ms）**
  * 数据源：远端 MySQL（oneapi.logs）
  * 本地库：存储聚合后的**历史快照**；**每 30 分钟**更新一次；若窗口无新请求则**复制上次状态**
  * 后台：**密码登录**，可配置模型/分组/类型与数据源连接信息
  * 前台：标签化总览、分组最新状态面板、「更多」进入完整明细与时间段筛选、导出 CSV

---

## 1. 术语与范围

* **模型**：如 gpt-4o、gpt-4o-mini、claude-3.x 等
* **分组（token\_group）**：同一模型的不同提供路径/渠道/结算策略（如：default、微软、OpenAI、OpenAI原价…）
* **模型类型**：

  * **text**（文本）——计算吞吐速度
  * **media**（图片/视频）——统计完成时长
* **时间窗**：系统每 30 分钟滚动聚合一次，形成**快照（snapshot）**
* **状态**：根据阈值规则把性能指标映射为 **OK / Degraded / Incident**（可按模型/分组独立配置阈值）

---

## 2. 系统架构

```
┌──────────────┐     只读连接     ┌──────────────────────────┐
│  远端 MySQL  │  <────────────>  │  Aggregator 作业服务     │
│  oneapi.logs │                  │  - 30 分钟滚动聚合        │
└─────▲────────┘                  │  - 无数据复制策略          │
      │                           └──────────┬───────────────┘
      │ 数据抽取                                   │
      ▼                                           ▼
┌──────────────────────┐                 ┌──────────────────────┐
│ 本地 PostgreSQL/     │                 │  API 服务 (FastAPI)  │
│ MySQL（聚合历史库）  │  <───────────>  │  - REST/JSON         │
│ - 配置表/快照表      │    ORM          │  - Auth(后台)        │
└──────────▲───────────┘                 └───────▲──────────────┘
           │                                         │
           │                                         │
           ▼                                         ▼
     ┌───────────────┐                       ┌───────────────┐
     │ 后台管理前端  │                       │  用户可视化   │
     │ - 登录/配置   │                       │ - 标签总览    │
     │ - 阈值/模型   │                       │ - 分组对比    │
     └───────────────┘                       │ - 时间筛选    │
                                              └───────────────┘
```

> **推荐技术栈**（可等价替换）：
>
> * 后端：Python 3.11 + FastAPI + SQLAlchemy + Alembic（或 Node.js + NestJS + Prisma）
> * 聚合作业：同语言单独进程（Cron/apscheduler）
> * 本地库：PostgreSQL 16（或 MySQL 8.0）
> * 前端：Next.js + TypeScript + TailwindCSS + ECharts
> * 运行：Docker Compose（见 §12）

---

## 3. 数据来源（远端 oneapi.logs）

**表：oneapi.logs（只读）**

> 已知字段：
>
> * `model_name`（模型名）
> * `prompt_tokens`（输入 tokens）
> * `completion_tokens`（输出 tokens）
> * `use_time`（总耗时，建议单位 ms）
> * `token_group`（分组）



---

## 4. 本地数据库（聚合历史库）设计

> 用mysql数据库

### 4.1 配置与元数据

```sql
-- 管理员用户
CREATE TABLE admin_users (
  id            BIGSERIAL PRIMARY KEY,
  username      VARCHAR(64) UNIQUE NOT NULL,
  password_hash VARCHAR(255) NOT NULL,  -- Argon2
  role          VARCHAR(16) DEFAULT 'admin',
  created_at    TIMESTAMPTZ DEFAULT now()
);

-- 远端数据源连接（可多源，初版至少1个）
CREATE TABLE data_sources (
  id            BIGSERIAL PRIMARY KEY,
  name          VARCHAR(64) UNIQUE NOT NULL,
  db_type       VARCHAR(16) NOT NULL,         -- 'mysql'
  host          VARCHAR(128) NOT NULL,
  port          INT NOT NULL,
  database      VARCHAR(64) NOT NULL,
  username      VARCHAR(128) NOT NULL,
  password_enc  TEXT NOT NULL,                -- KMS/本地密钥加密
  options_json  JSONB DEFAULT '{}'::jsonb,
  is_active     BOOLEAN DEFAULT TRUE,
  created_at    TIMESTAMPTZ DEFAULT now()
);

-- 模型
CREATE TABLE models (
  id            BIGSERIAL PRIMARY KEY,
  name          VARCHAR(128) NOT NULL,        -- e.g. 'gpt-4o'
  type          VARCHAR(16)  NOT NULL,        -- 'text' | 'media'
  display_name  VARCHAR(128),
  is_active     BOOLEAN DEFAULT TRUE,
  created_at    TIMESTAMPTZ DEFAULT now(),
  UNIQUE(name)
);

-- 分组（token_group）
CREATE TABLE model_groups (
  id            BIGSERIAL PRIMARY KEY,
  name          VARCHAR(128) NOT NULL,        -- e.g. 'default','微软','OpenAI','OpenAI原价'
  provider      VARCHAR(64),                  -- 可选：'azure','openai'...
  display_name  VARCHAR(128),
  is_active     BOOLEAN DEFAULT TRUE,
  created_at    TIMESTAMPTZ DEFAULT now(),
  UNIQUE(name)
);

-- 模型与分组映射（多对多）
CREATE TABLE model_group_map (
  id            BIGSERIAL PRIMARY KEY,
  model_id      BIGINT NOT NULL REFERENCES models(id),
  group_id      BIGINT NOT NULL REFERENCES model_groups(id),
  UNIQUE(model_id, group_id)
);

-- 阈值配置（可按模型+分组定制；为空则用全局默认）
CREATE TABLE thresholds (
  id            BIGSERIAL PRIMARY KEY,
  model_id      BIGINT REFERENCES models(id),
  group_id      BIGINT REFERENCES model_groups(id),
  metric        VARCHAR(32) NOT NULL,         -- 'tps' | 'duration_ms' | 'success_rate'
  warn          DOUBLE PRECISION,             -- 警告阈值（≤/≥规则见 §6.3）
  incident      DOUBLE PRECISION,             -- 故障阈值
  compare_op    VARCHAR(4) NOT NULL DEFAULT '<=', -- '<=' or '>='
  UNIQUE(model_id, group_id, metric)
);
```

### 4.2 快照与明细

```sql
-- 聚合快照（每30分钟一条/每模型+分组）
CREATE TABLE agg_snapshots (
  id                BIGSERIAL PRIMARY KEY,
  snapshot_time     TIMESTAMPTZ NOT NULL,      -- 对齐半点：00/30分
  model_id          BIGINT NOT NULL REFERENCES models(id),
  group_id          BIGINT NOT NULL REFERENCES model_groups(id),

  -- 通用指标
  request_count     BIGINT NOT NULL,
  success_count     BIGINT NOT NULL,
  success_rate      DOUBLE PRECISION,          -- success_count / request_count

  -- 文本模型
  -- 吞吐（输出 tokens/s）
  tps_avg           DOUBLE PRECISION,          -- avg(completion_tokens/use_time_s)
  tps_p90           DOUBLE PRECISION,

  -- 媒体模型（完成时长毫秒）
  duration_p50_ms   DOUBLE PRECISION,
  duration_p90_ms   DOUBLE PRECISION,

  -- 通用耗时（若需要）
  use_time_p50_ms   DOUBLE PRECISION,
  use_time_p90_ms   DOUBLE PRECISION,

  status_overall    VARCHAR(16),               -- 'OK'|'Degraded'|'Incident'
  no_data_copied    BOOLEAN DEFAULT FALSE,     -- 本窗口无新数据，复制上一条
  created_at        TIMESTAMPTZ DEFAULT now(),

  UNIQUE(snapshot_time, model_id, group_id)
);

-- 可选：原始缓存（拉取的远端行，便于补偿/回放）
CREATE TABLE raw_cache (
  id            BIGSERIAL PRIMARY KEY,
  source_id     BIGINT NOT NULL REFERENCES data_sources(id),
  remote_id     BIGINT,              -- 若远端有自增ID
  event_time    TIMESTAMPTZ NOT NULL,
  model_name    VARCHAR(128) NOT NULL,
  token_group   VARCHAR(128),
  prompt_tokens BIGINT,
  completion_tokens BIGINT,
  use_time_ms   BIGINT,
  is_success    BOOLEAN,
  http_code     INT,
  error_code    VARCHAR(64),
  inserted_at   TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX idx_raw_cache_event_time ON raw_cache(event_time);
```

---

## 5. 指标定义与计算

### 5.1 基本字段统一

* `use_time` 统一转为 **毫秒**（`use_time_ms`），并保留秒值 `use_time_s = use_time_ms / 1000.0`。
* 成功判定：若有 `is_success`/`http_code` 字段，**2xx/成功**为成功；否则默认**全部成功**（不推荐，见 §18）。

### 5.2 文本模型（type='text'）

* **吞吐速度（TPS）**：`tps = completion_tokens / use_time_s`

  * 窗口指标：**tps\_avg**（均值）、**tps\_p90**（90 分位）。

### 5.3 图片/视频模型（type='media'）

* **完成时长（ms）**：直接使用`use_time_ms`。

  * 窗口指标：**duration\_p50\_ms**、**duration\_p90\_ms**。

### 5.4 成功率

* `success_rate = success_count / request_count`（若无状态字段，默认 1.0）。

### 5.5 百分位计算

* 首选数据库 `PERCENTILE_CONT`（PostgreSQL 有；MySQL 8 可应用窗口函数或在应用层计算）。
* 若底层不支持，聚合器在内存中计算（t-digest/简易排序）。

---

## 6. 状态判定（映射为 OK / Degraded / Incident）

### 6.1 评估维度

* 文本：`tps_p50/avg`、`success_rate`
* 媒体：`duration_p90_ms`、`success_rate`

### 6.2 默认阈值（可后台覆盖）

> 方向性建议（需按真实业务再微调；后台可针对**模型+分组**单独配置）

* `success_rate`（比较符 `>=`）

  * Incident： `< 0.90`
  * Degraded： `[0.90, 0.98)`
  * OK： `>= 0.98`
* `tps_p50`（`>=`）：

  * Incident： `< 20`
  * Degraded： `[20, 40)`
  * OK： `>= 40`
* `duration_p90_ms`（`<=`）：

  * Incident： `> 30000`
  * Degraded： `(15000, 30000]`
  * OK： `<= 15000`

> **status\_overall** 计算：
>
> * 逐项打分：任一指标达 Incident → **Incident**；否则若任一指标达 Degraded → **Degraded**；否则 **OK**。
> * 缺失指标（如 TTFT 缺失）**不参与**降级，但在 UI 标注“未上报”。

### 6.3 无数据复制策略

* 若某模型+分组在本 30 分钟窗内 `request_count=0`：

  * 复制上一条该模型+分组的快照，设置 `no_data_copied = TRUE`，`snapshot_time` 为当前窗时间。
  * 若**从未**有历史快照：插入 `request_count=0` 的占位，`status_overall='Degraded'` 并标注“暂无数据”。

---

## 7. 聚合作业（Aggregator）

### 7.1 运行频率

* **每 30 分钟**（UTC 对齐 00/30 分）
* Cron 示例：`0,30 * * * *`

### 7.2 抽取范围

* 最近 30 分钟窗口（半开区间）：`[t-30m, t)`
* 为避免重复/漏数，使用**高水位**策略：

  * 优先按 `created_at`；若无，按远端 `id`（自增）+ 本地记录最后拉取位点。
  * 写入 `raw_cache`（可选），再做聚合。

### 7.3 聚合流程（伪代码）

```python
for each (model_name, token_group) in window_rows.group_by():
    rows = ...
    req_cnt = len(rows)
    succ_cnt = count(rows where success==True or http_code in 200..299 or null→1)
    success_rate = succ_cnt / max(req_cnt,1)

    if model.type == 'text':
        tps_list = [ row.completion_tokens / max(row.use_time_ms/1000, eps) for row in rows ]
        tps_avg = mean(tps_list)
        tps_p90 = pctl(tps_list, 0.9)
        use_p50 = pctl([r.use_time_ms],0.5); use_p90 = pctl(...)

    elif model.type == 'media':
        dur_list = [ r.use_time_ms for r in rows ]
        duration_p50 = pctl(dur_list,0.5); duration_p90 = pctl(dur_list,0.9)
        use_p50 = duration_p50; use_p90 = duration_p90

    status = evaluate_status(metrics, thresholds_for(model, group))
    upsert agg_snapshots(snapshot_time=t, ...)
```

### 7.4 并发与幂等

* 单实例运行或使用分布式锁（如基于 DB `pg_advisory_lock`）。
* 聚合写入使用 `INSERT ... ON CONFLICT DO UPDATE`（按 `snapshot_time, model_id, group_id` 唯一）。

---

## 8. API 设计（REST/JSON）

### 8.1 鉴权

* **公开接口**：普通用户可读，无需登录。
* **后台接口**：`Authorization: Bearer <JWT>`。后台登录获取 JWT，过期刷新。

### 8.2 路由

```http
GET /api/public/models
- 返回可见模型列表及每个模型的“默认展示分组”最新快照摘要
Response: { models: [{id,name,display_name,type,default_group_id, latest: {snapshot_time,status_overall, metrics...}}] }

GET /api/public/models/{model_id}/latest
- 返回该模型所有分组的“最新快照”
Response: { model:{...}, groups:[{group_id,group_name, latest:{...}}] }

GET /api/public/models/{model_id}/groups/{group_id}/series?from=ISO&to=ISO&interval=30m|1h|1d
- 返回时间序列（按快照粒度聚合）
Response: { points: [{t, request_count, success_rate, tps_avg, ...}], meta:{interval,missing:bool}}

GET /api/public/export.csv?model_id=&group_id=&from=&to=
- 导出 CSV

POST /api/admin/login
Body: {username,password}
Response: {token, expires_in}

GET /api/admin/config
- 模型/分组/阈值/数据源配置集合

POST /api/admin/models
PATCH /api/admin/models/{id}
DELETE /api/admin/models/{id}

POST /api/admin/groups
PATCH /api/admin/groups/{id}
...

POST /api/admin/thresholds
PATCH /api/admin/thresholds/{id}

POST /api/admin/datasources (测试连接并保存)
- Body: {host,port,database,username,password,...}
- Response: {ok:true|false, message}

POST /api/admin/recompute
- 触发指定时间窗重算（限后台）
```

**字段字典（节选）**

* `metrics`（根据模型类型返回相应字段；缺失值以 `null`）

  * text：`success_rate, tps_avg, tps_p90, use_time_p50_ms, use_time_p90_ms`
  * media：`success_rate, duration_p50_ms, duration_p90_ms`

---

## 9. 前端交互与信息架构

### 9.1 普通用户界面

* **顶部标签墙**：所有模型（`models`）以可点击标签（Chip）展示；右侧**徽标**展示“默认展示分组”的`status_overall`（彩色点/文字）。
* **模型详情抽屉/页**

  * **分组最新状态卡片**（grid）：每个分组 1 卡，显示：`status_overall`、成功率、主要指标（按类型选择：文本→TPS 均值/P90、媒体→时长 P90）。
  * **更多**按钮 → 进入**明细页**。
* **明细页**

  * 时间段筛选（快捷：近 24h/7d/30d，自定义）
  * 折线/阶梯图：随时间的主要指标（多图分面）
  * 数据表格：每个 30 分钟的快照（支持导出 CSV）
  * 空窗复制的点以**虚线/灰点**显示（`no_data_copied=true`）。

### 9.2 后台管理界面

* 登录（用户名/密码，支持找回/重置流程）
* 模型管理：新增/编辑（名称、类型、默认展示分组）
* 分组管理：新增/编辑（名称、提供方等）
* 阈值管理：选择模型+分组+指标，设置 warn/incident 与比较方向
* 数据源：配置远端 MySQL 连接，点击“测试连接”
* 工具页：一键重算某时间窗、查看最近一次聚合日志

---

## 10. 安全与合规

* 密码存储：**Argon2id**；后台登录失败**速率限制**与**IP 黑名单**
* JWT 短期令牌 + 刷新令牌；CSRF 保护（后台）
* Secrets：环境变量注入，磁盘加密或 KMS；永不写入日志
* CORS：仅允许前端域名
* TLS：通过 Nginx/云负载实现 HTTPS
* 审计日志：后台配置变更需记录操作人与快照

---

## 11. 性能与容量规划

* 远端日志量假设：**百万级/日**
* 聚合仅取 30 分钟窗数据，强制使用远端索引：(`created_at`, `model_name`, `token_group`)
* 本地快照：每模型×分组×48 条/天，数据量可控
* 历史保留：快照保留 365 天；`raw_cache`（若开启）保留 7–30 天

---

## 12. 部署（Docker Compose 示例）

```yaml
version: "3.8"
services:
  db:
    image: postgres:16
    environment:
      POSTGRES_PASSWORD: status_pwd
      POSTGRES_DB: statusdb
    volumes: [ "db_data:/var/lib/postgresql/data" ]
  api:
    image: yourrepo/status-api:latest
    env_file: .env
    depends_on: [ db ]
  aggregator:
    image: yourrepo/status-agg:latest
    env_file: .env
    depends_on: [ db ]
  web:
    image: yourrepo/status-web:latest
    env_file: .env
    depends_on: [ api ]
  nginx:
    image: nginx:stable
    volumes:
      - ./deploy/nginx.conf:/etc/nginx/nginx.conf
    ports: ["80:80","443:443"]
    depends_on: [ web ]
volumes: { db_data: {} }
```

**.env（示例）**

```
DB_URL=postgresql+psycopg://postgres:status_pwd@db:5432/statusdb
JWT_SECRET=...
AGG_WINDOW_MINUTES=30
PUBLIC_BASE_URL=https://status.example.com
```

---

## 13. 监控与可观测性

* 健康检查：`/healthz`（API & Aggregator）
* Prometheus 指标：聚合耗时、窗口数据量、失败率、API RT
* 结构化日志（JSON），按请求链路标识 `trace_id`

---

## 14. 迁移与版本管理

* 使用 Alembic/Prisma 管理 schema 迁移
* 配置表首批种子数据：常见模型与分组
* 版本号语义化：`vMAJOR.MINOR.PATCH`

---

## 15. 测试计划

* **单元测试**：指标计算、阈值判定、无数据复制
* **集成测试**：对接一份模拟的 `oneapi.logs` 数据集
* **E2E**：前端流程（可用 Playwright）
* **负载测试**：API 只读查询在 P95 < 200ms（缓存命中）

---

## 16. 样例 SQL

**从远端抽取 30 分钟窗口（MySQL 8）**

```sql
SELECT
  model_name,
  token_group,
  SUM(CASE WHEN http_code BETWEEN 200 AND 299 OR is_success=1 THEN 1 ELSE 0 END) AS success_count,
  COUNT(*) AS request_count,
  AVG(completion_tokens / NULLIF(use_time/1000.0,0)) AS tps_avg,
  -- 百分位建议在应用层计算，或使用窗口函数近似
  MIN(created_at) AS window_start,
  MAX(created_at) AS window_end
FROM oneapi.logs
WHERE created_at >= ? AND created_at < ?
GROUP BY model_name, token_group;
```

**写入/更新快照（PostgreSQL）**

```sql
INSERT INTO agg_snapshots (...)
VALUES (...)
ON CONFLICT (snapshot_time, model_id, group_id)
DO UPDATE SET ...;
```

---

## 17. 前端文案与视觉（要点）

* 状态徽标：**绿=OK、黄=Degraded、红=Incident、灰=无数据**
* 指标单位：时长均以**毫秒**（鼠标悬浮可显示秒）
* 缺失指标以 `—` 显示，并在卡片底部小字提示"源日志未上报该指标"
* 可导出 CSV；时区统一为 **UTC**（右上角可切换本地时区）

---

## 18. 兼容与兜底策略（当源日志缺字段时）

* **没有时间戳**：必须补齐（见 §19 的补充项 1）；否则无法分窗聚合。
* **没有成功/失败**：`success_rate` 恒定为 1.0，同时在 UI 标注“未知错误率”。
* **use\_time 单位不明**：默认视为 **毫秒**；聚合器启动时支持配置 `USE_TIME_UNIT=ms|s`。
* **分组名大小写/别名**：后台提供**别名映射**（如 `openai_raw` → `OpenAI原价`）。

---

## 19. 验收标准（Definition of Done）

1. 普通用户可在 Web 端看到**所有模型**标签及**默认分组**最新状态徽标
2. 点击任意模型，能看到**该模型所有分组**的**最新快照卡片**
3. 点击“更多”，能按时间段查看**每 30 分钟**粒度的历史序列，并导出 CSV
4. 后台可：

   * 登录/退出
   * 新增/编辑模型、分组、阈值
   * 配置并测试远端 MySQL 数据源
5. 聚合作业每 30 分钟执行一次；若窗口无数据，会**复制上一条**快照并标记 `no_data_copied=true`
6. 状态判定按阈值规则在 UI 正确显示颜色/文案
7. 全链路容灾：单实例重启不会重复写入（幂等）

---

## 20. 开发任务拆解（可并行）

* **后端 API**

  * [ ] 数据模型与迁移（§4）
  * [ ] 鉴权与后台接口（§8）
  * [ ] 公共只读接口（列表/最新/序列/导出）
  * [ ] 状态评估器（§6）

* **聚合器**

  * [ ] 远端拉取与位点管理
  * [ ] 百分位/均值计算
  * [ ] 空窗复制逻辑
  * [ ] 幂等写入

* **前端**

  * [ ] 标签总览页
  * [ ] 模型分组卡片
  * [ ] 明细页（图表+表格+导出）
  * [ ] 后台（登录/配置/阈值/数据源）

* **运维**

  * [ ] Docker 化与 Nginx
  * [ ] 监控与日志
  * [ ] 灰度与回滚脚本

---

## 21. 需要您补充 / 确认（高优先级）

为确保错误率等指标准确，请尽量提供或确认以下信息。若暂时没有，我已在 §18 给出兜底策略，系统仍可运行。

1. **时间戳字段**：oneapi.logs 是否已有 `created_at` 或 `start_time`？（用于 30 分钟分窗）。
2. **成功/失败**：是否有 `is_success` / `http_code` / `error_code` 字段？如无，是否可在后续版本的日志中补充？
3. **use\_time 单位**：请确认是 **毫秒** 还是 **秒**。
4. **默认展示分组**：每个模型在总览标签右侧展示哪个分组的状态（如优先展示 `default`）？
5. **初始模型/分组清单**：请提供首批需要展示的模型与分组（名称与友好显示名）。
6. **阈值偏好**：是否采用本文默认阈值？若否，请给出每个模型/分组的自定义阈值（TPS/时长/成功率）。
7. **品牌与域名**：站点名称、LOGO、主要色，部署域名/证书。
8. **数据保留期**：快照/原始缓存的保留时间（默认快照 365 天，raw\_cache 30 天）。
9. **权限**：后台是否需要多角色（只读/运维/管理员）？（默认仅管理员）

---

### 附：前后端字段对照（示例返回）

```json
{
  "model": { "id": 1, "name": "gpt-4o", "type": "text" },
  "groups": [
    {
      "group_id": 2,
      "group_name": "微软",
      "latest": {
        "snapshot_time": "2025-09-05T10:00:00Z",
        "status_overall": "OK",
        "no_data_copied": false,
        "metrics": {
          "success_rate": 0.995,
          "tps_avg": 58.2,
          "tps_p90": 82.4,
          "use_time_p50_ms": 2100,
          "use_time_p90_ms": 3200
        }
      }
    }
  ]
}
```
