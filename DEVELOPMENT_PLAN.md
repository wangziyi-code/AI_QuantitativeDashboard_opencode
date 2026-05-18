# 开发方案与任务清单

> 本文档基于 PRD v1.1，给出可执行的开发方案。确认后按此执行。

***

## 一、总体架构

```
┌─────────────────────────────────────────────────────┐
│                    Docker Compose                     │
│  ┌──────────┐  ┌──────────┐  ┌────┐  ┌───────────┐  │
│  │ Frontend │  │ Backend  │  │Redis│  │ PostgreSQL │  │
│  │ React TS │──│ FastAPI  │──│     │──│ + pgvector │  │
│  │ :3000    │  │ :8000    │  │     │  │ :5432      │  │
│  └──────────┘  └────┬─────┘  └────┘  └───────────┘  │
│                     │                                │
│                ┌────┴─────┐                          │
│                │  Celery   │                          │
│                │  Worker   │                          │
│                └──────────┘                          │
└─────────────────────────────────────────────────────┘
```

**核心设计原则：**

1. **quant/ 目录纯计算**：因子、回测、风控指标全部放在 `backend/app/quant/`，零 HTTP 依赖，可独立单测
2. **services/ 编排层**：调用 quant 做计算 + 调用 db 做持久化 + 调用 audit 写日志，本身不包含业务公式
3. **Celery 异步任务**：因子批量计算、回测执行、文档解析/向量化 三个耗时操作走 Celery，API 立即返回 task\_id
4. **前端按页面拆分**：每个 page 独立目录，共享组件放 components/，API 调用放 services/
5. **权限双校验**：后端中间件强制校验 + 前端 PermissionGuard 控制可见性

***

## 二、开发顺序与阶段划分

PRD 定义了 8 个 Sprint。我将其整合为 **6 个可交付阶段**，每阶段产出可运行、可验证的增量：

| 阶段 | 名称              | 核心交付            | 对应 PRD Sprint |
| -- | --------------- | --------------- | ------------- |
| P1 | 基础设施 + 认证权限     | 可登录，角色菜单不同      | Sprint 1      |
| P2 | 资产行情            | 可搜索资产，看 K 线     | Sprint 2      |
| P3 | 因子工厂            | 12 个内置因子可计算评分   | Sprint 3      |
| P4 | 策略回测            | 可创建策略、运行回测、看报告  | Sprint 4      |
| P5 | 组合风控 + AI Agent | 风险指标、预警、AI 摘要   | Sprint 5 + 6  |
| P6 | RAG + 审计 + 测试   | 知识库问答、审计日志、测试覆盖 | Sprint 7 + 8  |

**调整理由：** Sprint 5（风控）和 Sprint 6（AI Agent）合并为一个阶段，因为 AI Agent 的 Risk Agent 和 Strategy Agent 依赖风控指标；Sprint 7（RAG）和 Sprint 8（审计+测试）合并，因为审计日志贯穿全程（P1 就开始写），P6 主要是补齐 + RAG + 系统测试。

***

## 三、各阶段详细任务清单

### P1：基础设施 + 认证权限

> **验收标准：** 用户可登录，不同角色看到不同菜单，无权限返回 403

| #     | 任务                | 交付物                                                                                         | 依赖         | 复杂度 |
| ----- | ----------------- | ------------------------------------------------------------------------------------------- | ---------- | --- |
| P1-1  | 创建后端项目骨架          | `backend/` 完整目录、`requirements.txt`、FastAPI app 入口、CORS 配置、异常处理器                             | 无          | 中   |
| P1-2  | 创建前端项目骨架          | `frontend/` 完整目录、CRA/Vite 初始化、Ant Design + ECharts + React Router 配置、Layout 组件              | 无          | 中   |
| P1-3  | Docker Compose 基础 | `docker-compose.yml`（PG + Redis）、`.env.example`、`Makefile` 常用命令                             | P1-1       | 低   |
| P1-4  | 数据库模型 + 迁移        | SQLAlchemy models（users, roles, user\_roles, audit\_logs）、Alembic 初始化、seed 脚本（8 个角色 + 测试用户） | P1-1, P1-3 | 中   |
| P1-5  | JWT 认证            | `core/security.py`（hash/verify 密码、生成/校验 JWT）、`core/config.py`（环境变量加载）                       | P1-4       | 中   |
| P1-6  | 权限中间件             | `core/permissions.py`（RBAC 装饰器，按角色+操作类型校验）、403 时写审计日志                                       | P1-5       | 高   |
| P1-7  | Auth API          | `api/v1/auth.py`（login、me、menus）、`schemas/auth.py`、`services/auth_service.py`               | P1-5, P1-6 | 中   |
| P1-8  | 审计日志基础            | `services/audit_service.py`（通用写入函数）、审计日志中间件（自动记录请求）                                         | P1-4, P1-6 | 中   |
| P1-9  | 前端登录页             | `pages/Login/`、`services/auth.ts`（API 调用 + token 存储）、路由守卫                                   | P1-7, P1-2 | 中   |
| P1-10 | 前端权限菜单            | `components/PermissionGuard/`、`components/Layout/Sidebar.tsx`（按角色渲染菜单）                      | P1-9       | 中   |
| P1-11 | 验证                | 登录/登出/403/菜单权限 测试用例通过                                                                       | P1-10      | 低   |

**技术要点：**

- JWT 存 `httpOnly cookie` 或 `localStorage`，刷新 token 走独立端点
- 权限矩阵用 dict 配置，不硬编码在装饰器里
- 审计中间件：所有 `POST/PUT/DELETE` 自动记录，GET 只记录高风险端点
- Seed 脚本为每个角色创建一个测试用户（如 `admin@test.com`、`quant@test.com`）

***

### P2：资产行情

> **验收标准：** 可搜索资产、查看详情、展示 K 线图

| #    | 任务         | 交付物                                                                               | 依赖          | 复杂度 |
| ---- | ---------- | --------------------------------------------------------------------------------- | ----------- | --- |
| P2-1 | 资产数据模型     | SQLAlchemy models（assets, market\_prices, financial\_statements）、Alembic 迁移       | P1-4        | 中   |
| P2-2 | 资产数据导入脚本   | `scripts/import_assets.py`（从 CSV 导入资产 + 行情 + 财务数据，含示例数据）                          | P2-1        | 中   |
| P2-3 | Assets API | `api/v1/assets.py`（列表/详情/行情/因子评分）、`schemas/assets.py`、`services/asset_service.py` | P2-1        | 中   |
| P2-4 | 前端资产列表页    | `pages/Assets/`（搜索、筛选、排序、分页表格）                                                    | P2-3, P1-10 | 中   |
| P2-5 | 前端资产详情页    | `pages/Assets/Detail/`（基本信息、K 线图、财务摘要）                                            | P2-3        | 高   |
| P2-6 | K 线组件      | `components/Charts/KLineChart.tsx`（ECharts K 线 + 成交量 + 均线）                        | P2-3        | 高   |
| P2-7 | 验证         | 搜索/详情/K线/数据缺失提示 测试通过                                                              | P2-6        | 低   |

**技术要点：**

- 行情 API 默认返回最近 1 年数据，支持 `start_date/end_date` 筛选
- K 线用 ECharts 的 `candlestick` 系列，叠加 MA5/MA20 均线
- 缺失行情前端显示灰色占位 + "数据缺失" 标记
- 导入脚本包含 5-10 只示例股票的 2 年行情数据

***

### P3：因子工厂

> **验收标准：** 资产详情页展示因子分项和综合得分

| #    | 任务             | 交付物                                                               | 依赖         | 复杂度 |
| ---- | -------------- | ----------------------------------------------------------------- | ---------- | --- |
| P3-1 | 因子数据模型         | SQLAlchemy models（factor\_definitions, factor\_values）、Alembic 迁移 | P2-1       | 中   |
| P3-2 | 因子计算引擎         | `quant/factors.py`（12 个内置因子的纯计算函数，输入 DataFrame，输出 Series）         | P3-1       | 高   |
| P3-3 | 因子标准化          | `quant/factors.py`（winsorize + z-score + 方向翻转 + 综合评分）             | P3-2       | 中   |
| P3-4 | 因子计算 Celery 任务 | `tasks/factor_tasks.py`（批量计算因子值，写 factor\_values 表）               | P3-3, P1-3 | 中   |
| P3-5 | Factors API    | `api/v1/factors.py`（列表/详情/计算触发/分析结果）、schemas、service              | P3-4       | 中   |
| P3-6 | 内置因子 seed      | `scripts/seed_factors.py`（12 个因子定义写入 factor\_definitions）         | P3-5       | 低   |
| P3-7 | 前端因子列表页        | `pages/Factors/`（表格 + 计算触发按钮）                                     | P3-5       | 中   |
| P3-8 | 前端因子评分模块       | 资产详情页内嵌因子评分 Tab（雷达图 + 分项得分表格）                                     | P3-5, P2-5 | 中   |
| P3-9 | 验证             | 因子计算/标准化/评分/资产详情因子展示 测试通过                                         | P3-8       | 低   |

**技术要点：**

- `quant/factors.py` 是纯函数，接收 Pandas DataFrame，返回计算结果，**不依赖数据库或 HTTP**
- 财务因子（PE/PB/PS 分位、ROE TTM 等）必须用公告日期 + 45 天规则
- 因子计算走 Celery 异步任务，API 返回 `task_id`，前端轮询状态
- 综合评分公式：`score = Σ(weight_k × standardized_k)`，然后 `percentile_rank × 100`
- 因子值写 `raw_value` + `standardized_value` + `percentile` 三个字段

***

### P4：策略回测

> **验收标准：** 可创建多因子策略、运行回测、看收益回撤风险指标

| #    | 任务             | 交付物                                                                                                | 依赖         | 复杂度    |
| ---- | -------------- | -------------------------------------------------------------------------------------------------- | ---------- | ------ |
| P4-1 | 策略数据模型         | SQLAlchemy models（strategy\_definitions, backtest\_results, backtest\_nav, backtest\_positions）、迁移 | P3-1       | 中      |
| P4-2 | 回测引擎           | `quant/backtest.py`（多因子 Top N 选股回测，含 T+1 执行、停牌/退市处理、交易成本扣减）                                        | P3-3, P4-1 | **极高** |
| P4-3 | 回测指标计算         | `quant/metrics.py`（年化收益、波动率、Sharpe、最大回撤、VaR、CVaR、胜率、换手率）                                           | P4-2       | 高      |
| P4-4 | 回测 Celery 任务   | `tasks/backtest_tasks.py`（执行回测，写 results/nav/positions 三张表）                                        | P4-3       | 中      |
| P4-5 | Strategies API | `api/v1/strategies.py`（CRUD + 权重校验）、`api/v1/backtests.py`（提交/状态/结果）                                | P4-4       | 中      |
| P4-6 | 前端策略列表 + 创建页   | `pages/Strategies/`（列表 + 创建表单，因子权重交互组件）                                                            | P4-5       | 高      |
| P4-7 | 前端回测结果页        | `pages/Backtests/`（净值曲线、回撤曲线、月度收益热力图、持仓变化、风险指标）                                                    | P4-5       | **极高** |
| P4-8 | 验证             | 策略创建/回测运行/结果展示/T+1规则/退市保留 测试通过                                                                     | P4-7       | 低      |

**技术要点：**

- 回测引擎是整个项目最复杂的模块，**必须严格遵守反作弊规则**：
  - 信号 T 日收盘后生成，T+1 开盘执行（用 `open_t+1` 作为买入价）
  - 财务因子只用公告日之后的数据
  - 退市资产不删除，持仓按最后可用价估值
  - 每笔交易扣除 `cost = amount × transaction_cost_rate + amount × slippage_rate`
- 回测步骤：初始化 → 遍历交易日 → 计算因子评分 → 排序选 Top N → 调仓 → 记录持仓和净值 → 计算指标
- 前端结果页用 ECharts：双轴折线图（策略 vs 基准净值）、面积图（回撤）、热力图（月度收益）
- 权重校验：前端提交时实时检查 `Σweight = 1.0`，后端再次校验

***

### P5：组合风控 + AI Agent

> **验收标准：** 风险指标可查、预警可生成/处理、AI 可输出带引用的摘要

| #     | 任务                    | 交付物                                                                                 | 依赖               | 复杂度 |
| ----- | --------------------- | ----------------------------------------------------------------------------------- | ---------------- | --- |
| P5-1  | 组合数据模型                | SQLAlchemy models（portfolios, portfolio\_positions, risk\_metrics, risk\_alerts）、迁移 | P4-1             | 中   |
| P5-2  | 风险计算引擎                | `quant/risk.py`（波动率、VaR、CVaR、Beta、集中度、行业暴露）                                         | P5-1             | 高   |
| P5-3  | 风险预警引擎                | `services/risk_service.py`（阈值比对、生成预警、等级判定）                                          | P5-2             | 中   |
| P5-4  | Portfolios + Risk API | `api/v1/portfolios.py`、`api/v1/risk.py`（组合详情/持仓/风险/预警/压力测试）                         | P5-3             | 中   |
| P5-5  | AI 通用调用框架             | `services/ai_service.py`（LLM 调用封装、prompt 模板、输出 JSON 解析、对话记录写入）                      | P1-4             | 高   |
| P5-6  | AI Agent 实现           | Market / Asset / Strategy / Risk 四个 Agent（prompt + 输出 schema + citations）           | P5-5, P5-4       | 高   |
| P5-7  | AI API                | `api/v1/ai.py`（agent 调用、流式输出）                                                       | P5-6             | 中   |
| P5-8  | 前端风险看板                | `pages/Risk/`（风险指标卡片、预警列表、处理弹窗）                                                     | P5-4             | 高   |
| P5-9  | 前端 AI 工作台             | `pages/AIWorkbench/`（Agent 选择器 + 对话框 + 引用展示 + 免责声明）                                 | P5-7             | 中   |
| P5-10 | AI 接入回测/风控页           | 回测结果页 AI 策略解释按钮、风控页 AI 风险解释按钮                                                       | P5-7, P4-7, P5-8 | 中   |
| P5-11 | 验证                    | 风险计算/预警/Agent 输出/citations/审计日志 测试通过                                                | P5-10            | 低   |

**技术要点：**

- 风险计算用历史模拟法：`VaR_95 = daily_returns 的 5% 分位数`
- 预警引擎：每次计算风险指标后自动比对阈值，超限即生成预警记录
- AI 调用支持流式输出（SSE），前端逐字渲染
- 每个 Agent 的 prompt 模板包含：角色定义 + 可用工具描述 + 输出 JSON schema 约束 + 免责声明要求
- AI 对话必须写入 `ai_conversations` 表（含 prompt、response、citations、confidence）
- **AI 禁止事项硬编码**：任何输出含"买入""卖出""交易指令"时自动拦截或追加免责

***

### P6：RAG + 审计 + 测试

> **验收标准：** 知识库可问答+引用，审计日志完整，测试覆盖率 ≥ 60%

| #     | 任务            | 交付物                                                                            | 依赖         | 复杂度 |
| ----- | ------------- | ------------------------------------------------------------------------------ | ---------- | --- |
| P6-1  | 文档数据模型        | SQLAlchemy models（documents, document\_chunks）、pgvector 扩展迁移                   | P1-4       | 中   |
| P6-2  | 文档解析 + 向量化    | `services/rag_service.py`（文件解析 → chunk → embedding → pgvector 写入）              | P6-1       | 高   |
| P6-3  | 文档 Celery 任务  | `tasks/document_tasks.py`（异步解析+向量化）                                            | P6-2       | 中   |
| P6-4  | Knowledge API | `api/v1/knowledge.py`（上传/列表/问答，问答含权限过滤 + citations）                            | P6-3       | 高   |
| P6-5  | 前端知识库页        | `pages/Knowledge/`（上传、文档列表、问答对话框、引用高亮）                                         | P6-4       | 高   |
| P6-6  | 审计日志补齐        | 补全 P1-P5 遗漏的审计点、`api/v1/audit.py` 完整实现                                         | P5-4       | 中   |
| P6-7  | 前端审计日志页       | `pages/AuditLogs/`（筛选、分页、风险等级标记）                                               | P6-6       | 低   |
| P6-8  | 首页驾驶舱         | `pages/Dashboard/`（AUM/风险/策略/市场/AI 简报卡片 + 净值曲线 + 热力图）                          | P5-4, P5-7 | 高   |
| P6-9  | 后端单元测试        | `tests/` 下覆盖：quant 模块（因子/回测/指标）、services、API 端点                                | 全部         | 高   |
| P6-10 | 集成测试          | 端到端 MVP 闭环测试：登录→搜资产→看因子→建策略→跑回测→看风控→AI问答→查审计                                   | 全部         | 高   |
| P6-11 | Docker 化      | `backend/Dockerfile`、`frontend/Dockerfile`、`docker-compose.yml` 完整版、`Makefile` | 全部         | 中   |
| P6-12 | 验证            | 全流程跑通 + 测试覆盖 ≥ 60% + Docker 部署验证                                               | 全部         | 低   |

**技术要点：**

- 文档解析支持 PDF/DOCX/XLSX，用 `unstructured` 或 `langchain` 的 document loaders
- Chunk 规则：800-1200 tokens，overlap 100-200，metadata 含 document\_id/permission\_level
- 向量化用 `text-embedding-3-small` 或本地模型，存 pgvector
- 检索用混合模式：pgvector 相似度 + tsquery 全文搜索，结果按权限过滤
- 无匹配结果时 AI 必须返回 "未找到足够依据"，不编造
- 审计中间件已覆盖大部分场景，P6-6 补齐的是：文档上传/问答/导出 的特定字段

***

## 四、技术选型细节

| 决策点     | 选择                           | 理由                            |
| ------- | ---------------------------- | ----------------------------- |
| 前端框架    | Vite + React 18 + TypeScript | Vite 构建快，React 生态成熟           |
| UI 组件库  | Ant Design 5.x               | 企业级组件齐全，Table/Form/Modal 开箱即用 |
| 图表      | ECharts 5                    | 金融图表（K线、热力图）支持好，中文文档          |
| 状态管理    | Zustand                      | 比 Redux 轻量，TypeScript 友好      |
| 后端框架    | FastAPI + Uvicorn            | 异步支持好，自动 OpenAPI 文档           |
| ORM     | SQLAlchemy 2.0 (async)       | 声明式模型 + 异步 session            |
| 迁移      | Alembic                      | SQLAlchemy 标配                 |
| 数据校验    | Pydantic v2                  | FastAPI 原生，schemas 层用         |
| 任务队列    | Celery + Redis               | 回测/因子/文档 三个异步任务               |
| JWT     | PyJWT + passlib\[bcrypt]     | 轻量，不引入 Keycloak               |
| 向量库     | pgvector                     | 不额外部署 Milvus，PG 扩展即可          |
| LLM 调用  | LangChain + OpenAI SDK       | prompt 模板 + 输出解析 + 流式         |
| 文档解析    | unstructured                 | PDF/DOCX/XLSX 统一接口            |
| 前端 HTTP | Axios                        | 拦截器加 token / 401 跳转           |

***

## 五、共享规范

### API 响应格式（所有端点统一）

```python
# 成功
{"success": True, "data": {...}, "error": None, "request_id": "req_xxx"}

# 失败
{"success": False, "data": None, "error": {"code": "PERMISSION_DENIED", "message": "..."}, "request_id": "req_xxx"}
```

### 数据库迁移规范

- 每个阶段开始时创建迁移脚本，不手动改表
- 迁移文件命名：`alembic revision --autogenerate -m "add_xxx_tables"`
- Seed 数据用独立脚本，不放在迁移里

### 审计日志规范

```python
# 任何关键操作后调用
audit_service.log(
    user_id=current_user.id,
    action_type="backtest_run",
    object_type="strategy",
    object_id=strategy_id,
    risk_level="medium"
)
```

### AI 输出规范

所有 Agent 输出必须包含：

```json
{
  "summary": "...",
  "reasoning": [...],
  "risks": [...],
  "citations": [...],
  "confidence": 0.75,
  "disclaimer": "本内容仅供内部研究和风险管理参考，不构成交易指令。"
}
```

***

## 六、风险与注意事项

| 风险               | 缓解措施                                                                            |
| ---------------- | ------------------------------------------------------------------------------- |
| 回测引擎复杂度高，容易出 bug | `quant/backtest.py` 先写测试用例（手工计算验证），再写实现；用已知的 A 股指数做基准验证                         |
| AI 输出不可控         | prompt 模板严格约束输出 JSON schema，后端解析失败时返回降级提示                                       |
| 财务数据未来函数         | 因子计算函数必须接收 `available_date` 参数，只使用该日期之前的数据                                      |
| 权限遗漏             | 权限用集中配置表，不用散落的 if-else；集成测试覆盖每个角色的每个端点                                          |
| 前端图表性能           | ECharts 开启 `large` 模式，行情数据超 1 年时分段加载                                            |
| 数据库性能            | `(asset_id, trade_date)` 唯一索引、`(factor_id, asset_id, trade_date)` 唯一索引，查询必带时间范围 |

***

## 七、建议开发节奏

- **P1**：2-3 天（骨架+认证，纯脚手架）
- **P2**：2-3 天（CRUD 为主，K 线组件稍复杂）
- **P3**：3-4 天（因子引擎是核心，需仔细实现 12 个因子）
- **P4**：4-5 天（回测引擎最复杂，需要充分测试）
- **P5**：4-5 天（风控 + AI 两个领域叠加）
- **P6**：3-4 天（RAG + 测试 + 部署）

**总计约 18-24 天**（单人 AI 辅助开发节奏，实际以交付为准）

***

## 八、确认事项

请确认以下内容后，我将按 P1 开始执行：

1. ✅ 技术选型是否认同（Vite/Reac，AI，t/Ant Design/ECharts + FastAPI/SQLAlchemy/Celery/pgvector）
2. ✅ 阶段划分是否认同（6 阶段 vs PRD 的 8 Sprint）
3. ✅ 是否有额外的优先级要求（如某模块需要提前）
4. ✅ 是否有额外约束（如必须用某个 ORM/状态管理库、部署环境限制等）
5. ✅ AI 接入方式（用 OpenAI API 还是有企业私有大模型地址）

确认后我将从 **P1-1 创建后端项目骨架** 开始执行。
