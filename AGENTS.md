# AGENTS.md — AI Quant Research & Risk Platform

## Project Status

In development. See `PROGRESS.md` for detailed phase-by-phase progress, decisions, and next steps.

**Phase Progress:**
- ✅ P1: Infrastructure + Auth (DB models, JWT, RBAC, audit, Docker Compose)
- ✅ P2: Assets + Market Data (models, import scripts, API, K-line charts, asset pages)
- ✅ P3: Factor Factory (12 built-in factors, standardization, Celery task, API, frontend page)
- ✅ P4: Strategy + Backtest (backtest engine, metrics, 10 API endpoints, 3 frontend pages)
- ✅ P5: Portfolio Risk + AI Agents (risk engine, alerts, 4 AI agents, risk+AI pages)
- ✅ P6: RAG + Audit + Testing (document upload/parse/embed, RAG Q&A, audit logs UI, test coverage)

**Context Management Protocol:**
- Each phase completion → update `PROGRESS.md` with handoff details
- Before `/compact` → update `PROGRESS.md` first, then compact with phase summary
- New session → read `PROGRESS.md` for continuity, no need to re-explore completed phases

## Tech Stack (decided)

| Layer | Technology |
|-------|-----------|
| Frontend | React + TypeScript + Ant Design + ECharts |
| Backend | Python FastAPI |
| Database | PostgreSQL |
| Cache | Redis |
| Task Queue | Celery (with Redis broker) |
| Quant Engine | Pandas + NumPy |
| Charts | ECharts (frontend) + Plotly (reports) |
| AI/LLM | OpenAI API or enterprise private model |
| RAG | pgvector + LangChain/LlamaIndex |
| Auth | JWT (PyJWT), future: Keycloak/SSO |
| Deploy | Docker Compose |

## Directory Structure (follow PRD §18)

```
backend/
  app/
    api/v1/         # Route handlers: auth, assets, factors, strategies, backtests, portfolios, risk, ai, knowledge, audit
    core/           # config, security, permissions
    db/             # session, models, migrations/
    services/       # Business logic per domain
    quant/          # factors, backtest, metrics, risk — pure computation, no HTTP
    schemas/        # Pydantic models per domain
    tasks/          # Celery tasks: factor_tasks, backtest_tasks, document_tasks
  tests/
  Dockerfile
  requirements.txt

frontend/
  src/
    pages/          # Login, Dashboard, Market, Assets, Factors, Strategies, Backtests, Risk, AIWorkbench, Knowledge, AuditLogs
    components/     # Layout, Charts, Tables, PermissionGuard, AIResponse
    services/       # API clients per domain (auth.ts, assets.ts, etc.)
    store/          # State management
    utils/
  package.json
  Dockerfile
```

## Sprint Order (do not skip)

1. **Project skeleton + DB schema + login/JWT/permissions** — users can log in, different roles see different menus
2. **Assets + market data** — search assets, view details, K-line charts
3. **Factor factory** — factor definitions, calculation, scoring (12 built-in factors)
4. **Strategy + backtesting** — multi-factor Top N stock selection, backtest engine
5. **Portfolio risk** — risk metrics, alerts, risk dashboard
6. **AI Agent basics** — Market/Asset/Strategy/Risk agents, AI workbench page
7. **RAG knowledge base** — document upload, parsing, vectorization, Q&A with citations
8. **Audit, testing, deployment** — fill audit gaps, write tests, Docker Compose

Each sprint should be a complete, testable increment. Do not mix sprints.

## API Conventions

- Base URL: `/api/v1`
- Auth header: `Authorization: Bearer <jwt_token>`
- Success response: `{"success": true, "data": {...}, "error": null, "request_id": "req_xxx"}`
- Error response: `{"success": false, "data": null, "error": {"code": "PERMISSION_DENIED", "message": "..."}, "request_id": "req_xxx"}`
- All endpoints require auth except `POST /api/v1/auth/login`
- Backtest submission returns `{"backtest_id": "...", "status": "queued"}` — execution is async

## Critical Domain Rules

### Quantitative Computing

- Always use `adj_close` (复权收盘价) for return calculations
- Daily return: `return_t = adj_close_t / adj_close_{t-1} - 1`
- Missing prices: forward-fill for ≤5 consecutive days; remove asset from tradable universe if >5 days missing
- Suspended stocks: cannot buy; existing positions valued at last available price
- Delisted stocks: must remain in backtest history (survivorship bias prevention)

### Financial Data Lag

- Financial factors must only use data after the announcement date (避免未来函数)
- If only report_date exists (no announcement_date), default to report_date + 45 days as availability date

### Factor Standardization

1. Winsorize at 1st/99th percentile
2. Z-score standardization: `z = (x - mean) / std`
3. Negative-direction factors (volatility, PE) multiply by -1 before scoring
4. Composite score: `score_i = Σ standardized_factor_i,k × weight_k`, then percentile_rank × 100

### Backtest Anti-Cheat (MUST enforce)

- No future prices allowed
- Financial data uses availability date, not report date
- Signals generated after T-day close, executed on T+1
- Delisted assets cannot be removed from history
- Reports must show: transaction costs, turnover, sample period

### Strategy Validation

- Factor weights must sum to exactly 1.0
- Backtest start_date must be before end_date
- initial_capital must be > 0
- top_n must be > 0
- transaction_cost must be ≥ 0

### Risk Alert Thresholds (defaults)

| Metric | Yellow | Orange | Red |
|--------|--------|--------|-----|
| Max Drawdown | -8% | -12% | -15% |
| Single Asset Weight | 8% | 10% | 12% |
| Single Industry Weight | 25% | 30% | 35% |
| VaR 95 | -2% | -3% | -4% |
| Annual Volatility | 18% | 22% | 25% |

### AI Agent Constraints

- Agents CANNOT generate trade instructions
- Agents CANNOT bypass permission checks
- All conclusions must include citations/sources
- All outputs must include risk disclaimer
- All agent calls must be logged to `ai_conversations` table
- RAG retrieval must inherit user document permissions
- If no relevant docs found, AI must say "未找到足够依据" — never fabricate

### Audit Requirements

These operations MUST write to `audit_logs`:
- Login/logout, asset queries, position queries
- Factor create/modify, strategy create/modify
- Backtest run/result view, AI agent calls
- Document upload, document Q&A, report export
- Permission changes, risk alert resolution

High-risk operations (risk_level=high): export positions, modify risk thresholds, delete strategy, modify permissions.

## RBAC Roles

8 roles: CIO, fund_manager, researcher, quant_researcher, risk, compliance, data_engineer, admin.

Key permission rules:
- Backend MUST enforce permissions (not just frontend hiding)
- 403 on unauthorized access + audit log entry
- High-risk operations require confirmation (delete strategy, modify thresholds, export sensitive data)
- Menu visibility follows role

## DB Schema (20 tables)

Core tables: `users`, `roles`, `user_roles`, `assets`, `market_prices`, `financial_statements`, `factor_definitions`, `factor_values`, `strategy_definitions`, `backtest_results`, `backtest_nav`, `backtest_positions`, `portfolios`, `portfolio_positions`, `risk_metrics`, `risk_alerts`, `documents`, `document_chunks`, `ai_conversations`, `audit_logs`

Unique indexes: `(asset_id, trade_date)` on market_prices, `(factor_id, asset_id, trade_date)` on factor_values.

## Environment Variables

```
DATABASE_URL=postgresql://user:password@localhost:5432/ai_quant
REDIS_URL=redis://localhost:6379/0
JWT_SECRET=change_me
JWT_EXPIRE_MINUTES=120
OPENAI_API_KEY=your_key
LLM_PROVIDER=openai
VECTOR_DB=pgvector
FILE_STORAGE_PATH=/data/uploads
AUDIT_LOG_ENABLED=true
```

## Built-in Factors (12)

| Code | Name | Type | Direction |
|------|------|------|-----------|
| pe_percentile | PE 分位 | valuation | -1 |
| pb_percentile | PB 分位 | valuation | -1 |
| ps_percentile | PS 分位 | valuation | -1 |
| roe_ttm | ROE TTM | quality | 1 |
| gross_margin | 毛利率 | quality | 1 |
| revenue_growth_yoy | 营收同比增速 | growth | 1 |
| net_income_growth_yoy | 净利润同比增速 | growth | 1 |
| momentum_20d | 20 日动量 | momentum | 1 |
| momentum_60d | 60 日动量 | momentum | 1 |
| volatility_60d | 60 日波动率 | risk | -1 |
| max_drawdown_120d | 120 日最大回撤 | risk | -1 |
| turnover_20d | 20 日换手活跃度 | liquidity | 1 |

## AI Output JSON Schemas

All agents use this base structure:
```json
{
  "summary": "...",
  "reasoning": ["..."],
  "risks": ["..."],
  "citations": [],
  "confidence": 0.75,
  "disclaimer": "本内容仅供内部研究和风险管理参考，不构成交易指令。"
}
```

Specialized agents add domain fields (see PRD §5.3, §5.5, §5.10, §9 for exact schemas).

## Non-Functional Targets

- Page load: ≤3s
- Asset list query: ≤2s
- Backtest submission: ≤2s (returns task ID, runs async)
- AI first token: ≤5s (streaming allowed)
- Availability target: ≥99.5%

## What NOT to Build (v1.1 scope boundary)

- No auto-trading execution
- No high-frequency trading
- No reinforcement learning auto-rebalancing
- No complex derivatives pricing
- No external client advisory
- No buy/sell recommendations without human review
- No full MRM platform
- No full investment committee approval workflow
