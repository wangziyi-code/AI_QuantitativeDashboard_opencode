# AI 量化研究与风险管理平台

> 面向内部研究团队的一站式量化投资分析平台——覆盖因子研究、策略回测、组合风控、AI 智能分析、RAG 知识库全链路。

## 目录

- [项目概览](#项目概览)
- [核心功能](#核心功能)
- [技术架构](#技术架构)
- [目录结构](#目录结构)
- [快速开始](#快速开始)
- [环境配置](#环境配置)
- [数据库与迁移](#数据库与迁移)
- [API 概览](#api-概览)
- [因子体系](#因子体系)
- [风控指标与阈值](#风控指标与阈值)
- [AI 智能体](#ai-智能体)
- [RAG 知识库](#rag-知识库)
- [权限体系](#权限体系)
- [测试](#测试)
- [部署](#部署)
- [关键设计决策](#关键设计决策)
- [License](#license)

---

## 项目概览

本平台为基金公司 / 资管机构内部研究团队提供：

| 能力 | 说明 |
|------|------|
| **资产管理** | A 股资产数据库、行情数据导入、K 线图表、财务报表 |
| **因子工厂** | 12 个内置因子、标准化流水线（Winsorize → Z-score → 方向调整 → 合成评分）、Celery 批量计算 |
| **策略回测** | 多因子 Top-N 选股、T+1 执行引擎、复权价格、涨跌停/退市处理、交易成本 |
| **组合风控** | 波动率/最大回撤/VaR/CVaR/Sharpe/集中度(HHI)、压力测试、三级风险预警 |
| **AI 智能体** | 市场分析 / 资产研究 / 策略诊断 / 风险顾问——结构化输出 + 引用溯源 + 免责声明 |
| **RAG 知识库** | 文档上传解析、自动分块向量化、pgvector 语义检索、带引用的智能问答 |
| **审计追踪** | 全操作审计日志、风险分级标记、高敏感操作留痕 |

---

## 核心功能

### P1 — 基础设施与认证

- JWT 认证 + 自动刷新
- 8 级 RBAC 角色权限（CIO、基金经理、研究员、量化研究员、风控、合规、数据工程师、管理员）
- 后端 `require_permission` 装饰器 + 前端 `PermissionGuard` 双重校验
- 全操作审计日志

### P2 — 资产与行情

- A 股资产数据库（代码、名称、行业、板块、上市状态）
- 日线行情数据（开高低收量、复权收盘价）
- 财务报表数据（资产负债表、利润表、现金流）
- ECharts K 线图 + 成交量
- 数据导入脚本（CSV → DB）

### P3 — 因子工厂

- 12 个内置因子：估值（PE/PB/PS 分位）、质量（ROE TTM、毛利率）、成长（营收/净利增速）、动量（20D/60D）、风险（60D 波动率、120D 最大回撤）、流动性（20D 换手率）
- 标准化流水线：1st/99th Winsorize → Z-score → 方向调整 → 加权合成 → 百分位排名
- Celery 异步批量计算
- 因子分析雷达图

### P4 — 策略与回测

- 多因子 Top-N 选股策略定义
- 完整回测引擎：
  - 信号基于 T 日收盘，T+1 开盘价执行
  - 涨跌停/停牌处理（前向填充 ≤5 天）
  - 退市股保留于历史（防范幸存者偏差）
  - 可配置交易成本
- 10 项回测指标：年化收益、年化波动率、Sharpe、Sortino、最大回撤、VaR、CVaR、胜率、换手率、超额收益
- NAV 曲线 + 回撤图 + 持仓明细

### P5 — 组合风控 + AI 智能体

- 风险指标计算：波动率、MDD、VaR(95%)、CVaR、Beta、Sharpe、HHI 集中度
- 三级预警体系（黄/橙/红）
- 压力测试：预设场景（2008 金融危机、2015 A 股暴跌、2020 COVID）+ 自定义冲击
- 资产相关性矩阵
- 4 个 AI 智能体（详见下方 AI 章节）

### P6 — RAG 知识库 + 审计 + 测试

- 文档上传（PDF/DOCX/XLSX/CSV/HTML/TXT，最大 50MB）
- 自动解析 → 分块（800 字符 / 200 重叠）→ 向量化（OpenAI text-embedding-3-small）
- pgvector 余弦相似度语义检索 + 关键词降级
- 带引用的 RAG 问答（未找到依据时明确返回"未找到足够依据"，绝不编造）
- 审计日志页面（按操作类型、风险等级、日期范围筛选）
- 26 个后端测试 + 7 个前端测试

---

## 技术架构

```
┌──────────────────────────────────────────────────────────────┐
│                        Frontend                               │
│   React + TypeScript + Ant Design + ECharts + Zustand        │
│   Nginx (生产) / Vite Dev Server (开发)                       │
└────────────────────────┬─────────────────────────────────────┘
                         │ HTTP / REST
┌────────────────────────▼─────────────────────────────────────┐
│                     FastAPI Backend                           │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐    │
│  │  API v1  │  │ Services │  │   Core   │  │  Schemas │    │
│  │ (Routes) │→ │ (编排层)  │→ │(Auth/RBAC)│  │(Pydantic)│    │
│  └──────────┘  └────┬─────┘  └──────────┘  └──────────┘    │
│                      │                                        │
│  ┌──────────┐  ┌────▼─────┐  ┌──────────┐                   │
│  │  quant/  │  │   DB     │  │  Tasks   │                   │
│  │(纯计算层)│  │(SQLAlchemy)│  │ (Celery) │                   │
│  └──────────┘  └──────────┘  └──────────┘                   │
└──────────────────────────────────────────────────────────────┘
         │               │               │
    ┌────▼────┐   ┌──────▼──────┐  ┌─────▼─────┐
    │PostgreSQL│   │   Redis     │  │OpenAI API │
    │+ pgvector│   │(Cache/Broker)│  │/ 私有模型  │
    └─────────┘   └─────────────┘  └───────────┘
```

### 技术栈

| 层 | 技术 |
|----|------|
| 前端 | React 18 + TypeScript 5 + Ant Design 5 + ECharts 5 + Zustand 5 + Axios |
| 后端 | Python 3.11 + FastAPI 0.111 + SQLAlchemy 2.0 (async) + Pydantic 2.7 |
| 数据库 | PostgreSQL 16 + pgvector 扩展 |
| 缓存 | Redis 7 |
| 任务队列 | Celery 5.4 + Redis Broker |
| 量化引擎 | Pandas 2.2 + NumPy 1.26 |
| AI/LLM | OpenAI API / Anthropic / 自定义模型 |
| RAG | pgvector + LangChain + OpenAI Embeddings |
| 认证 | JWT (PyJWT) |
| 部署 | Docker Compose |

---

## 目录结构

```
.
├── .env.example                    # 环境变量模板
├── docker-compose.yml              # 全栈 Docker 编排
├── Makefile                        # 常用命令快捷入口
├── AGENTS.md                       # AI 协作上下文
├── PROGRESS.md                     # 开发进度追踪
├── DEVELOPMENT_PLAN.md             # 开发计划
├── AI_Quant_Platform_Development_PRD_v1_1.md  # 产品需求文档
│
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── alembic.ini                 # 数据库迁移配置
│   ├── app/
│   │   ├── main.py                 # FastAPI 入口
│   │   ├── api/v1/                 # 路由处理器
│   │   │   ├── auth.py             #   认证 (login, register, me, refresh)
│   │   │   ├── assets.py           #   资产 + 行情 + 财务
│   │   │   ├── factors.py          #   因子 CRUD + 计算 + 分析
│   │   │   ├── strategies.py       #   策略 + 回测
│   │   │   ├── portfolios.py       #   组合 + 风控
│   │   │   ├── risk_alerts.py      #   风险预警
│   │   │   ├── ai.py               #   AI 智能体
│   │   │   ├── knowledge.py        #   知识库 + RAG 问答
│   │   │   └── audit_logs.py       #   审计日志
│   │   ├── core/                   # 核心模块
│   │   │   ├── config.py           #   配置
│   │   │   ├── security.py         #   JWT + 密码哈希
│   │   │   ├── permissions.py      #   RBAC 权限矩阵
│   │   │   └── deps.py             #   FastAPI 依赖注入
│   │   ├── db/                     # 数据层
│   │   │   ├── session.py          #   异步 Session 工厂
│   │   │   ├── models/             #   SQLAlchemy 模型
│   │   │   │   ├── user.py         #     User, Role, UserRole
│   │   │   │   ├── asset.py        #     Asset, MarketPrice, FinancialStatement
│   │   │   │   ├── factor.py       #     FactorDefinition, FactorValue
│   │   │   │   ├── strategy.py     #     Strategy, BacktestResult, NAV, Position
│   │   │   │   ├── portfolio.py    #     Portfolio, Position, RiskMetric, RiskAlert
│   │   │   │   ├── ai_conversation.py  # AIConversation
│   │   │   │   └── document.py     #     Document, DocumentChunk
│   │   │   └── migrations/         #   Alembic 迁移脚本
│   │   ├── services/               # 业务编排层
│   │   │   ├── audit_service.py
│   │   │   ├── asset_service.py
│   │   │   ├── factor_service.py
│   │   │   ├── strategy_service.py
│   │   │   ├── risk_service.py
│   │   │   ├── ai_service.py
│   │   │   ├── agents.py           #   4 个 AI 智能体
│   │   │   ├── document_service.py #   文档上传/解析/分块
│   │   │   └── rag_service.py      #   RAG 嵌入/检索/问答
│   │   ├── quant/                  # 纯计算层（零 HTTP 依赖）
│   │   │   ├── factors.py          #   12 个因子计算函数
│   │   │   ├── standardization.py  #   标准化流水线
│   │   │   ├── backtest.py         #   回测引擎
│   │   │   ├── metrics.py          #   回测指标
│   │   │   └── risk.py             #   风险计算引擎
│   │   ├── schemas/                # Pydantic 数据模型
│   │   │   ├── auth.py
│   │   │   ├── asset.py
│   │   │   ├── factor.py
│   │   │   ├── strategy.py
│   │   │   ├── portfolio.py
│   │   │   ├── knowledge.py
│   │   │   └── audit.py
│   │   └── tasks/                  # Celery 异步任务
│   │       ├── celery_app.py
│   │       ├── factor_tasks.py
│   │       ├── backtest_tasks.py
│   │       └── document_tasks.py
│   ├── scripts/                    # 种子数据脚本
│   │   ├── seed_roles.py
│   │   ├── seed_admin.py
│   │   └── seed_assets.py
│   └── tests/
│       └── test_quant.py           # 26 个量化引擎单元测试
│
└── frontend/
    ├── Dockerfile
    ├── nginx.conf                  # 生产 Nginx 配置
    ├── package.json
    ├── vite.config.ts
    ├── tsconfig.json
    └── src/
        ├── App.tsx                 # 路由定义
        ├── main.tsx                # 入口
        ├── components/             # 共享组件
        │   ├── Layout/             #   侧边栏 + 头部
        │   ├── Charts/             #   KLineChart, 雷达图等
        │   └── PermissionGuard.tsx #   权限守卫
        ├── pages/                  # 页面
        │   ├── Login/              #   登录
        │   ├── Dashboard/          #   仪表盘
        │   ├── Assets/             #   资产列表 + 详情
        │   ├── Factors/            #   因子管理
        │   ├── Strategies/         #   策略列表 + 详情 + 创建
        │   ├── Backtests/          #   回测详情
        │   ├── Risk/               #   风控仪表盘
        │   ├── AIWorkbench/        #   AI 工作台
        │   ├── Knowledge/          #   知识库 + RAG 问答
        │   └── AuditLogs/          #   审计日志
        ├── services/               # API 客户端
        │   ├── api.ts              #   Axios 基础实例
        │   ├── auth.ts
        │   ├── assets.ts
        │   ├── factors.ts
        │   ├── strategies.ts
        │   ├── risk.ts
        │   └── knowledge.ts
        ├── store/                  # Zustand 状态
        │   └── authStore.ts
        ├── utils/                  # 工具函数
        └── tests/                  # 前端测试
            └── utils.test.ts       #   7 个单元测试
```

---

## 快速开始

### 前置要求

- Docker & Docker Compose
- Node.js 18+ (仅本地前端开发需要)
- Python 3.11+ (仅本地后端开发需要)

### 1. 克隆项目

```bash
git clone <repository-url>
cd 智能化分析量化看板
```

### 2. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env`，至少修改以下项：

```bash
# 必须修改
JWT_SECRET=<你的随机密钥>
OPENAI_API_KEY=<你的 OpenAI API Key>

# 可选修改
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/ai_quant
REDIS_URL=redis://localhost:6379/0
LLM_PROVIDER=openai           # openai | anthropic | custom
```

### 3. 使用 Docker Compose 启动（推荐）

```bash
# 启动全部服务
docker compose up -d

# 查看后端日志
docker compose logs -f backend

# 运行数据库迁移
docker compose exec backend alembic upgrade head

# 初始化种子数据（角色 + 管理员用户 + 示例资产）
docker compose exec backend python -m scripts.seed_roles
docker compose exec backend python -m scripts.seed_admin
docker compose exec backend python -m scripts.seed_assets
```

### 4. 访问服务

| 服务 | 地址 |
|------|------|
| 前端 | http://localhost:3000 |
| 后端 API | http://localhost:8000 |
| API 文档 (Swagger) | http://localhost:8000/docs |
| API 文档 (ReDoc) | http://localhost:8000/redoc |

### 5. 默认管理员账号

```
用户名: admin
密码:   admin123
```

> **生产环境请立即修改默认密码。**

---

### 使用 Makefile 快捷命令

```bash
make up              # 启动全部服务
make down            # 停止全部服务
make logs            # 查看后端日志
make dev             # 本地启动后端（不使用 Docker）
make migrate         # 运行数据库迁移
make seed            # 初始化种子数据
make frontend        # 启动前端开发服务器
make test            # 运行后端测试
make install         # 安装后端依赖
make install-frontend # 安装前端依赖
```

---

## 环境配置

完整环境变量说明见 `.env.example`：

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `DATABASE_URL` | `postgresql+asyncpg://user:password@localhost:5432/ai_quant` | 异步数据库连接 |
| `DATABASE_URL_SYNC` | `postgresql://user:password@localhost:5432/ai_quant` | 同步数据库连接（Alembic/Celery） |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis 连接（缓存 + Celery Broker） |
| `JWT_SECRET` | `change_me_in_production` | JWT 签名密钥（生产环境必须修改） |
| `JWT_EXPIRE_MINUTES` | `120` | JWT Token 有效期（分钟） |
| `LLM_PROVIDER` | `openai` | LLM 提供商：openai / anthropic / custom |
| `OPENAI_API_KEY` | — | OpenAI API Key |
| `OPENAI_MODEL` | `gpt-4o` | OpenAI 模型名称 |
| `VECTOR_DB` | `pgvector` | 向量数据库类型 |
| `FILE_STORAGE_PATH` | `/data/uploads` | 文件上传存储路径 |
| `AUDIT_LOG_ENABLED` | `true` | 是否启用审计日志 |

---

## 数据库与迁移

项目使用 Alembic 管理数据库迁移，共 20 张核心表：

| 表名 | 说明 |
|------|------|
| `users` | 用户 |
| `roles` | 角色 |
| `user_roles` | 用户-角色关联 |
| `assets` | 资产（股票） |
| `market_prices` | 日线行情 |
| `financial_statements` | 财务报表 |
| `factor_definitions` | 因子定义 |
| `factor_values` | 因子计算值 |
| `strategy_definitions` | 策略定义 |
| `backtest_results` | 回测结果 |
| `backtest_nav` | 回测净值序列 |
| `backtest_positions` | 回测持仓 |
| `portfolios` | 组合 |
| `portfolio_positions` | 组合持仓 |
| `risk_metrics` | 风险指标 |
| `risk_alerts` | 风险预警 |
| `documents` | 知识库文档 |
| `document_chunks` | 文档分块（含 pgvector 嵌入） |
| `ai_conversations` | AI 对话记录 |
| `audit_logs` | 审计日志 |

关键索引：
- `market_prices`: `(asset_id, trade_date)` UNIQUE
- `factor_values`: `(factor_id, asset_id, trade_date)` UNIQUE

```bash
# 创建新迁移
cd backend && alembic revision --autogenerate -m "描述"

# 执行迁移
cd backend && alembic upgrade head

# 回滚一步
cd backend && alembic downgrade -1
```

---

## API 概览

所有 API 遵循统一响应格式：

```json
// 成功
{
  "success": true,
  "data": { ... },
  "error": null,
  "request_id": "req_xxx"
}

// 失败
{
  "success": false,
  "data": null,
  "error": {
    "code": "PERMISSION_DENIED",
    "message": "无权限执行此操作"
  },
  "request_id": "req_xxx"
}
```

### 端点一览

| 模块 | 端点 | 方法 | 说明 |
|------|------|------|------|
| **认证** | `/api/v1/auth/login` | POST | 登录 |
| | `/api/v1/auth/register` | POST | 注册 |
| | `/api/v1/auth/me` | GET | 当前用户 |
| | `/api/v1/auth/refresh` | POST | 刷新 Token |
| **资产** | `/api/v1/assets` | GET | 资产列表 |
| | `/api/v1/assets/{id}` | GET | 资产详情 |
| | `/api/v1/assets/{id}/kline` | GET | K 线数据 |
| | `/api/v1/assets/{id}/financials` | GET | 财务数据 |
| **因子** | `/api/v1/factors` | GET/POST | 因子列表 / 创建 |
| | `/api/v1/factors/{id}` | GET/PUT/DELETE | 因子详情 / 更新 / 删除 |
| | `/api/v1/factors/{id}/calculate` | POST | 触发因子计算 |
| | `/api/v1/factors/analysis` | GET | 因子分析 |
| **策略** | `/api/v1/strategies` | GET/POST | 策略列表 / 创建 |
| | `/api/v1/strategies/{id}` | GET/PUT/DELETE | 策略详情 / 更新 / 删除 |
| **回测** | `/api/v1/strategies/{id}/backtests` | POST | 提交回测（异步） |
| | `/api/v1/backtests/{id}` | GET | 回测结果 |
| | `/api/v1/backtests/{id}/nav` | GET | 净值曲线 |
| | `/api/v1/backtests/{id}/positions` | GET | 持仓明细 |
| **组合** | `/api/v1/portfolios` | GET/POST | 组合列表 / 创建 |
| | `/api/v1/portfolios/{id}` | GET/PUT | 组合详情 / 更新 |
| | `/api/v1/portfolios/{id}/positions` | GET | 组合持仓 |
| | `/api/v1/portfolios/{id}/risk-metrics` | GET | 风险指标 |
| | `/api/v1/portfolios/{id}/compute-risk` | POST | 计算风险指标 |
| | `/api/v1/portfolios/{id}/stress-test` | POST | 压力测试 |
| | `/api/v1/portfolios/{id}/correlation` | GET | 相关性矩阵 |
| **风控** | `/api/v1/risk-alerts` | GET | 预警列表 |
| | `/api/v1/risk-alerts/{id}/resolve` | POST | 解除预警 |
| **AI** | `/api/v1/ai/agents` | GET | 可用智能体列表 |
| | `/api/v1/ai/agents/{type}/run` | POST | 运行智能体 |
| | `/api/v1/ai/conversations` | GET | 对话历史 |
| | `/api/v1/ai/conversations/{id}` | GET | 对话详情 |
| **知识库** | `/api/v1/knowledge/documents` | GET | 文档列表 |
| | `/api/v1/knowledge/documents/upload` | POST | 上传文档 |
| | `/api/v1/knowledge/documents/{id}` | GET/PUT/DELETE | 文档 CRUD |
| | `/api/v1/knowledge/documents/{id}/chunks` | GET | 文档分块 |
| | `/api/v1/knowledge/ask` | POST | RAG 问答 |
| **审计** | `/api/v1/audit-logs` | GET | 审计日志列表 |
| | `/api/v1/audit-logs/{id}` | GET | 日志详情 |

> 除 `POST /api/v1/auth/login` 和 `POST /api/v1/auth/register` 外，所有端点均需 `Authorization: Bearer <token>` 认证。

---

## 因子体系

### 内置因子（12 个）

| 代码 | 名称 | 类型 | 方向 | 数据来源 |
|------|------|------|------|----------|
| `pe_percentile` | PE 分位 | 估值 | -1 | 财务报表 |
| `pb_percentile` | PB 分位 | 估值 | -1 | 财务报表 |
| `ps_percentile` | PS 分位 | 估值 | -1 | 财务报表 |
| `roe_ttm` | ROE TTM | 质量 | +1 | 财务报表 |
| `gross_margin` | 毛利率 | 质量 | +1 | 财务报表 |
| `revenue_growth_yoy` | 营收同比增速 | 成长 | +1 | 财务报表 |
| `net_income_growth_yoy` | 净利润同比增速 | 成长 | +1 | 财务报表 |
| `momentum_20d` | 20 日动量 | 动量 | +1 | 行情数据 |
| `momentum_60d` | 60 日动量 | 动量 | +1 | 行情数据 |
| `volatility_60d` | 60 日波动率 | 风险 | -1 | 行情数据 |
| `max_drawdown_120d` | 120 日最大回撤 | 风险 | -1 | 行情数据 |
| `turnover_20d` | 20 日换手活跃度 | 流动性 | +1 | 行情数据 |

### 标准化流水线

```
原始因子值 → 1st/99th Winsorize → Z-score 标准化 → 方向调整（-1 取反）→ 加权合成 → 百分位排名 × 100
```

- **方向调整**：方向为 -1 的因子（PE、波动率等）在标准化后乘以 -1
- **合成评分**：`score_i = Σ standardized_factor_i,k × weight_k`，再 `percentile_rank × 100`
- **权重约束**：策略定义时因子权重必须严格求和为 1.0

---

## 风控指标与阈值

### 风险指标

| 指标 | 计算方式 |
|------|----------|
| 年化波动率 | 日收益率标准差 × √252 |
| 最大回撤 (MDD) | 历史峰值到谷底的最大跌幅 |
| VaR (95%) | 日收益率第 5 百分位 |
| CVaR | VaR 以下的条件期望 |
| Beta | Cov(组合, 基准) / Var(基准) |
| Sharpe | (年化收益 - 无风险利率) / 年化波动率 |
| HHI 集中度 | Σ w_i² （资产级 & 行业级） |

### 默认预警阈值

| 指标 | 🟡 黄色 | 🟠 橙色 | 🔴 红色 |
|------|---------|---------|---------|
| 最大回撤 | -8% | -12% | -15% |
| 单资产权重 | 8% | 10% | 12% |
| 单行业权重 | 25% | 30% | 35% |
| VaR 95 | -2% | -3% | -4% |
| 年化波动率 | 18% | 22% | 25% |

### 压力测试场景

| 场景 | 描述 |
|------|------|
| 2008 金融危机 | 全球金融危机冲击 |
| 2015 A 股暴跌 | A 股杠杆牛市崩盘 |
| 2020 COVID | 新冠疫情市场冲击 |
| 自定义 | 用户指定每资产冲击比例 |

---

## AI 智能体

平台内置 4 个领域智能体，均遵循以下约束：

- **不能**生成交易指令
- **不能**绕过权限检查
- 所有结论**必须**包含引用/来源
- 所有输出**必须**包含风险免责声明
- 所有调用**必须**记录到 `ai_conversations` 表

### 智能体列表

| 智能体 | 代码 | 能力 |
|--------|------|------|
| 市场分析师 | `market` | 市场状态判断、驱动因素分析、风险事件识别、受影响资产 |
| 资产研究员 | `asset` | 资产深度研究、亮点提取、估值分析、因子贡献拆解 |
| 策略诊断师 | `strategy` | 策略绩效归因、收益贡献分析、过拟合风险检测 |
| 风险顾问 | `risk` | 组合风险等级评估、限额 breached 分析、改善建议 |

### 统一输出格式

```json
{
  "summary": "一句话摘要",
  "reasoning": ["推理步骤1", "推理步骤2"],
  "risks": ["风险点1", "风险点2"],
  "citations": [],
  "confidence": 0.75,
  "disclaimer": "本内容仅供内部研究和风险管理参考，不构成交易指令。"
}
```

---

## RAG 知识库

### 工作流程

```
上传文档 → 解析(PDF/DOCX/XLSX/CSV/HTML/TXT)
         → 分块(800字符/200重叠)
         → 向量化(OpenAI text-embedding-3-small, 1536维)
         → 存储到 pgvector
         → 语义检索 + RAG 问答
```

### 技术细节

- **向量存储**：PostgreSQL + pgvector 扩展，`Vector(1536)` 列，余弦相似度
- **降级策略**：pgvector 不可用时自动降级为关键词搜索
- **分块策略**：固定窗口 800 字符，200 字符重叠
- **文件去重**：SHA-256 内容哈希，重复文件自动识别
- **文件大小**：单文件最大 50MB
- **安全约束**：
  - RAG 检索继承用户文档权限
  - 无相关文档时返回"未找到足够依据"，绝不编造
  - 所有 Q&A 交互记录审计日志

---

## 权限体系

### RBAC 角色（8 级）

| 角色 | 代码 | 说明 |
|------|------|------|
| CIO | `cio` | 首席投资官，全局只读 |
| 基金经理 | `fund_manager` | 组合管理、策略审批 |
| 研究员 | `researcher` | 资产研究、因子查看 |
| 量化研究员 | `quant_researcher` | 因子创建、策略开发、回测 |
| 风控 | `risk` | 风险监控、预警管理 |
| 合规 | `compliance` | 审计日志查看、合规检查 |
| 数据工程师 | `data_engineer` | 数据导入、系统配置 |
| 管理员 | `admin` | 全部权限 |

### 权限校验机制

```
请求 → JWT 验证 → 角色提取 → require_permission("module", "action")
                                         │
                                   权限矩阵匹配
                                    ├── 通过 → 继续执行
                                    └── 拒绝 → 403 + 审计日志
```

前端侧通过 `PermissionGuard` 组件控制菜单和功能可见性，但**安全边界在后端强制执行**。

---

## 测试

### 后端测试

```bash
# 在 Docker 中运行
docker compose exec backend pytest tests/ -v

# 本地运行
cd backend && pytest tests/ -v
```

当前 26 个测试覆盖：

| 测试类 | 测试数 | 覆盖范围 |
|--------|--------|----------|
| TestFactorCalculations | 6 | 动量、波动率、最大回撤、换手率、空数据 |
| TestStandardization | 5 | Winsorize、Z-score、方向调整、合成评分 |
| TestBacktestMetrics | 4 | 年化收益、最大回撤、Sharpe、VaR |
| TestRiskEngine | 6 | HHI 集中度、风险预警、压力测试、相关性矩阵 |
| TestDocumentChunking | 5 | 基本分块、短文本、空文本、空白、重叠 |

### 前端测试

```bash
cd frontend && npx vitest run
```

当前 7 个测试覆盖工具函数（文件大小格式化、风险等级映射、状态映射）。

### 手动验证

```bash
# 后端所有 Python 文件语法检查
find backend/app -name "*.py" -exec python -m py_compile {} \;

# 前端构建检查
cd frontend && npx vite build
```

---

## 部署

### Docker Compose（开发/测试）

```bash
docker compose up -d
```

服务清单：

| 服务 | 镜像 | 端口 |
|------|------|------|
| `postgres` | pgvector/pgvector:pg16 | 5432 |
| `redis` | redis:7-alpine | 6379 |
| `backend` | 自建 (Python) | 8000 |
| `celery_worker` | 自建 (Python) | — |
| `frontend` | 自建 (Node + Nginx) | 3000 |

### 生产部署注意事项

1. **修改 `JWT_SECRET`**：使用强随机字符串
2. **修改默认管理员密码**
3. **配置 HTTPS**：通过 Nginx 反向代理
4. **数据库备份**：配置 PostgreSQL 定期备份
5. **LLM API Key 安全**：使用密钥管理服务
6. **限制 CORS**：修改 `backend/app/main.py` 中的 CORS 配置
7. **日志收集**：配置集中日志服务
8. **文件存储**：生产环境建议使用对象存储（S3/OSS）替代本地卷

---

## 关键设计决策

| 决策 | 原因 |
|------|------|
| `quant/` 目录纯计算，零 HTTP 依赖 | 可独立单元测试，关注点分离 |
| `services/` 仅做编排，不含业务公式 | 避免逻辑分散，计算逻辑集中在 `quant/` |
| Celery 异步处理因子/回测/文档 | 耗时操作不阻塞 API 响应 |
| 回测引擎使用 T+1 开盘价执行 | 模拟真实交易，防止未来函数 |
| 退市股保留在回测历史中 | 防范幸存者偏差 |
| 财务数据使用公告日+45天 | 避免未来函数（look-ahead bias） |
| 缺失价格前向填充 ≤5 天 | 平衡数据连续性与合理性 |
| pgvector + 关键词降级 | 保证 RAG 可用性 |
| AI 不生成交易指令 | 合规红线 |
| RAG 无依据时明确说明 | 防止 AI 编造（hallucination） |
| 因子权重必须严格求和为 1.0 | 策略有效性约束 |
| 后端强制权限校验 | 安全边界不依赖前端 |

---

## License

内部项目，未公开授权。
