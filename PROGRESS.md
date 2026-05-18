# PROGRESS.md — AI Quant Platform Development Progress

> **Protocol**: Before `/compact` or session end, update this file. New sessions read this for continuity.

---

## Phase Overview

| Phase | Status | Key Deliverables |
|-------|--------|-----------------|
| P1: Infrastructure + Auth | ✅ Done | DB models, JWT, RBAC, audit logging, seed scripts, Docker Compose |
| P2: Assets + Market Data | ✅ Done | Asset/MarketPrice/FinancialStatement models, import scripts, API, K-line chart, asset pages |
| P3: Factor Factory | ✅ Done | 12 factors, standardization pipeline, Celery task, API, frontend page |
| P4: Strategy + Backtest | ✅ Done | Backtest engine, metrics, 10 API endpoints, 3 frontend pages |
| P5: Portfolio Risk + AI | ✅ Done | Risk models, risk engine, alerts, 4 AI agents, risk+AI pages |
| P6: RAG + Audit + Testing | ✅ Done | Document models, upload/parse, pgvector+embedding, RAG Q&A, Knowledge+Audit pages, 26 backend tests, 7 frontend tests |

---

## P1: Infrastructure + Auth ✅

### Backend
- `backend/app/db/models/user.py` — User, Role, UserRole models (UUID PK, SQLAlchemy 2.0 Mapped[])
- `backend/app/core/security.py` — JWT create/verify, password hashing
- `backend/app/core/permissions.py` — RBAC matrix (8 roles × 15+ resources), `require_permission` decorator
- `backend/app/core/deps.py` — `CurrentUser`, `DbSession` FastAPI dependencies
- `backend/app/api/v1/auth.py` — login, register, me, token refresh
- `backend/app/services/audit_service.py` — `log_audit()` helper
- `backend/app/db/session.py` — async SQLAlchemy session factory
- `backend/app/main.py` — FastAPI app, CORS, router registration
- `backend/requirements.txt` — all Python deps
- `backend/Dockerfile`
- `docker-compose.yml` — PostgreSQL + Redis + backend + Celery worker

### Frontend
- React + TypeScript + Vite setup
- Ant Design + ECharts integration
- `frontend/src/components/Layout/` — Sidebar with role-based menu visibility
- `frontend/src/pages/Login/` — Login page
- `frontend/src/services/api.ts` — Axios instance with JWT interceptor
- `frontend/src/store/authStore.ts` — Zustand auth state

### Seed Data
- `backend/scripts/seed_roles.py` — 8 roles with permissions
- `backend/scripts/seed_admin.py` — admin user
- `backend/scripts/seed_assets.py` — sample A-share stocks

---

## P2: Assets + Market Data ✅

### Backend
- `backend/app/db/models/asset.py` — Asset, MarketPrice, FinancialStatement models
- `backend/app/api/v1/assets.py` — CRUD + K-line data + financial statements
- `backend/app/services/asset_service.py` — query/filter/pagination

### Frontend
- `frontend/src/pages/Assets/` — asset list page + detail page
- `frontend/src/components/Charts/KLineChart.tsx` — ECharts K-line with volume
- `frontend/src/services/assets.ts` — API client

---

## P3: Factor Factory ✅

### Backend
- `backend/app/db/models/factor.py` — FactorDefinition, FactorValue models
- `backend/app/quant/factors.py` — 12 built-in factor calculations (pure computation, no HTTP)
- `backend/app/quant/standardization.py` — winsorize, z-score, direction adjust, composite score
- `backend/app/tasks/factor_tasks.py` — Celery task for batch factor calculation
- `backend/app/api/v1/factors.py` — factor CRUD + trigger calculation + analysis
- `backend/app/services/factor_service.py` — orchestration layer
- `backend/app/schemas/factor.py` — Pydantic schemas
- `backend/scripts/seed_factors.py` — 12 built-in factor definitions

### Frontend
- `frontend/src/pages/Factors/index.tsx` — factor table + calc trigger + analysis modal (radar chart)
- Asset detail page factor scores tab — radar chart + dashboard + score table
- `frontend/src/services/factors.ts` — API client
- Route: `/factors`

---

## P4: Strategy + Backtest ✅

### Backend
- `backend/app/db/models/strategy.py` — StrategyDefinition, BacktestResult, BacktestNAV, BacktestPosition
- `backend/app/quant/backtest.py` — multi-factor Top-N engine with T+1 execution, suspended/delisted handling, forward-fill, transaction costs
- `backend/app/quant/metrics.py` — annual return/vol/Sharpe/Sortino/MDD/VaR/CVaR/win rate/turnover
- `backend/app/tasks/backtest_tasks.py` — Celery task for async backtest execution
- `backend/app/api/v1/strategies.py` — 5 strategy + 5 backtest endpoints
- `backend/app/services/strategy_service.py` — orchestration layer
- `backend/app/schemas/strategy.py` — Pydantic schemas with validation (weights sum=1.0, etc.)

### Frontend
- `frontend/src/pages/Strategies/index.tsx` — strategy list + create
- `frontend/src/pages/Strategies/Detail.tsx` — strategy detail + edit + backtest modal + metrics summary
- `frontend/src/pages/Backtests/Detail.tsx` — NAV chart + drawdown chart + positions table + metrics cards
- `frontend/src/services/strategies.ts` — API client
- Routes: `/strategies`, `/strategies/create`, `/strategies/:strategyId`, `/backtests/:backtestId`

### Key Design Decisions
- Backtest engine uses **open price** for T+1 execution; signals from previous close
- Positions stored only on **rebalance dates** for DB efficiency
- Celery task writes NAV/positions via `pg_insert` with `on_conflict_do_nothing`
- Factor composite score = percentile rank of weighted sum of direction-adjusted standardized values

---

## P5: Portfolio Risk + AI Agents ✅

### P5 Task Breakdown

| # | Task | Status |
|---|------|--------|
| P5-1 | Portfolio/Risk DB models (`db/models/portfolio.py`) | ✅ Done |
| P5-2 | Risk engine (`quant/risk.py`) | ✅ Done |
| P5-3 | Risk service + schemas + API | ✅ Done |
| P5-4 | AI Agent framework + 4 agents | ✅ Done |
| P5-5 | AI API endpoints + conversation logging | ✅ Done |
| P5-6 | Frontend Risk Dashboard page | ✅ Done |
| P5-7 | Frontend AI Workspace page | ✅ Done |

### Backend — Portfolio & Risk
- `backend/app/db/models/portfolio.py` — Portfolio, PortfolioPosition, RiskMetric, RiskAlert (4 tables)
- `backend/app/db/models/ai_conversation.py` — AIConversation (logs all agent interactions)
- `backend/app/quant/risk.py` — Pure computation engine:
  - `portfolio_beta()` — Cov(portfolio, benchmark) / Var(benchmark)
  - `concentration_hhi()` — Herfindahl-Hirschman Index for concentration
  - `compute_portfolio_risk_metrics()` — All-in-one: vol, MDD, VaR, CVaR, beta, Sharpe, concentration, leverage
  - `run_stress_test()` — Historical scenarios (2008 crisis, 2015 A-share crash, COVID) + custom shocks
  - `evaluate_risk_alerts()` — Threshold evaluation against yellow/orange/red levels
  - `correlation_matrix()` — Asset correlation matrix
  - `DEFAULT_THRESHOLDS` — Configurable risk alert thresholds
- `backend/app/schemas/portfolio.py` — Pydantic schemas for all portfolio/risk/stress/alert endpoints
- `backend/app/services/risk_service.py` — Orchestration layer:
  - Portfolio CRUD (list/get/create/update)
  - Position loading with asset name resolution
  - `compute_and_save_risk_metrics()` — Loads positions → gets returns → calls quant → persists metrics → creates alerts
  - Stress test orchestration
  - Risk alert list + resolve
  - Correlation matrix computation
- `backend/app/api/v1/portfolios.py` — Portfolio + Risk API:
  - `GET /portfolios` — List portfolios
  - `POST /portfolios` — Create portfolio
  - `GET /portfolios/{id}` — Portfolio detail
  - `PUT /portfolios/{id}` — Update portfolio
  - `GET /portfolios/{id}/positions` — Get positions
  - `GET /portfolios/{id}/risk-metrics` — Risk metrics history
  - `POST /portfolios/{id}/compute-risk` — Compute + save risk metrics
  - `POST /portfolios/{id}/stress-test` — Run stress test
  - `GET /portfolios/{id}/correlation` — Correlation matrix
  - `GET /risk-alerts` — List alerts (separate router)
  - `POST /risk-alerts/{id}/resolve` — Resolve alert

### Backend — AI Agents
- `backend/app/services/agents.py` — Agent framework:
  - `BaseAgent` abstract class with `run()` and `run_stream()`
  - `MarketAgent` — Market status, drivers, risk events, affected assets
  - `AssetAgent` — Asset research, highlights, valuation, factor contributions
  - `StrategyAgent` — Strategy performance, return attribution, overfitting risk
  - `RiskAgent` — Portfolio risk level, limit breaches, recommended actions
  - `AGENT_REGISTRY` — Dict of agent_type → agent instance
- `backend/app/api/v1/ai.py` — AI API:
  - `GET /ai/agents` — List available agents
  - `POST /ai/agents/{agent_type}/run` — Run agent (logs to ai_conversations + audit)
  - `GET /ai/conversations` — List user's conversation history
  - `GET /ai/conversations/{id}` — Get full conversation details

### Frontend
- `frontend/src/services/risk.ts` — API client for portfolios, risk alerts, AI agents
- `frontend/src/pages/Risk/index.tsx` — Risk Dashboard:
  - Portfolio selector
  - Risk metrics cards (vol, MDD, VaR, CVaR, Sharpe, HHI)
  - Risk trend chart (line chart)
  - Risk alerts table with severity tags and resolve action
  - Stress test modal (scenario selection + result display)
  - Recompute risk button
- `frontend/src/pages/AIWorkbench/index.tsx` — AI Workspace:
  - Agent selector with descriptions
  - Text input for questions
  - Structured result display (summary, reasoning, risks, agent-specific fields)
  - Conversation history tab
  - Confidence indicators and citations
- Routes: `/risk`, `/ai`

### Key Design Decisions
- Risk engine uses historical VaR (5th percentile of returns), matching PRD v1.1
- HHI concentration index used for both asset-level and industry-level
- Stress tests support both predefined scenarios and custom per-asset shocks
- AI agents always include disclaimer and never generate trade instructions
- Agent outputs are structured JSON with `summary`, `reasoning`, `risks`, `citations`, `confidence`
- AI conversations logged to `ai_conversations` table for audit trail

---

## P6: RAG + Audit + Testing ✅

### P6 Task Breakdown
| # | Task | Status |
|---|------|--------|
| P6-1 | Document/DocumentChunk DB models | ✅ Done |
| P6-2 | Document upload + parsing service | ✅ Done |
| P6-3 | pgvector integration + embedding pipeline | ✅ Done |
| P6-4 | RAG Q&A service with citations | ✅ Done |
| P6-5 | Knowledge API endpoints + schemas | ✅ Done |
| P6-6 | Frontend Knowledge page | ✅ Done |
| P6-7 | Frontend Audit Logs page | ✅ Done |
| P6-8 | Backend test coverage | ✅ Done |
| P6-9 | Frontend test coverage | ✅ Done |
| P6-10 | Docker Compose full stack | ✅ Done |

### Backend — Document & RAG
- `backend/app/db/models/document.py` — Document (title, file_name, file_path, file_type, file_size, content_hash, status, chunk_count, tags, access_level), DocumentChunk (content, char_count, embedding via pgvector Vector(1536), page_number, section_title)
- `backend/app/services/document_service.py` — Upload, list/get/update/delete, text extraction (PDF/DOCX/XLSX/CSV/HTML/TXT), chunking (800 chars, 200 overlap), process_document_sync (Celery-compatible)
- `backend/app/services/rag_service.py` — Embedding (OpenAI text-embedding-3-small), similarity search (pgvector cosine distance with keyword fallback), RAG Q&A with citations
- `backend/app/tasks/document_tasks.py` — process_document_task (parse + chunk), embed_document_task (vectorize chunks)
- `backend/app/schemas/knowledge.py` — Document/Chunk/RAG Pydantic schemas
- `backend/app/api/v1/knowledge.py` — Knowledge API:
  - `GET /knowledge/documents` — List documents with filters
  - `POST /knowledge/documents/upload` — Upload file (multipart, triggers async processing)
  - `GET /knowledge/documents/{id}` — Document detail
  - `PUT /knowledge/documents/{id}` — Update metadata
  - `DELETE /knowledge/documents/{id}` — Delete document
  - `GET /knowledge/documents/{id}/chunks` — List chunks
  - `POST /knowledge/ask` — RAG Q&A with citations

### Backend — Audit Logs
- `backend/app/schemas/audit.py` — AuditLogItem, AuditLogListResponse
- `backend/app/api/v1/audit_logs.py` — Audit Log API:
  - `GET /audit-logs` — List logs with filters (user, action, object, risk level, date range)
  - `GET /audit-logs/{id}` — Log detail with request_payload

### Frontend
- `frontend/src/services/knowledge.ts` — API client for knowledge + audit logs
- `frontend/src/pages/Knowledge/index.tsx` — Knowledge page:
  - Document management tab (upload, list, search, status tags, delete)
  - Q&A tab (question input, structured answer display, citations with relevance scores, disclaimer)
  - Stats cards (total docs, completed, chunks, upload button)
- `frontend/src/pages/AuditLogs/index.tsx` — Audit Logs page:
  - Filterable log table (action type, risk level, date range)
  - Risk level tags (green/orange/red)
  - Detail modal with full log info
  - High-risk operation count badges
- Routes: `/knowledge`, `/audit-logs`

### Testing
- `backend/tests/test_quant.py` — 26 tests:
  - TestFactorCalculations (6 tests): momentum, volatility, max_drawdown, turnover, empty data
  - TestStandardization (5 tests): winsorize, z-score, direction adjust, composite score
  - TestBacktestMetrics (4 tests): annualized return, max drawdown, Sharpe ratio, VaR
  - TestRiskEngine (6 tests): HHI concentration, risk alerts, stress test, correlation matrix
  - TestDocumentChunking (5 tests): basic, short, empty, whitespace, overlap
- `frontend/src/tests/utils.test.ts` — 7 tests: file size formatting, risk levels, status map
- All tests passing ✅

### Verification
- 59 Python files all pass py_compile ✅
- Frontend Vite build passes ✅
- pytest: 26 passed ✅
- vitest: 7 passed ✅

### Key Design Decisions
- pgvector column uses `Vector(1536)` for OpenAI text-embedding-3-small embeddings
- Graceful degradation: if pgvector unavailable, RAG falls back to keyword search
- Document processing is two-phase: parse (Celery task) → embed (follow-up Celery task)
- RAG always includes disclaimer and never fabricates — returns "未找到足够依据" when no relevant chunks found
- File dedup via SHA-256 content hash
- Max file upload size: 50MB

---

## Architecture Patterns (follow these)

### Backend
- **DB models**: UUID primary keys, SQLAlchemy 2.0 `Mapped[]` style, async sessions
- **quant/**: Pure computation, zero HTTP dependency, independently testable
- **services/**: Orchestration only — call quant for computation + db for persistence + audit for logging
- **API**: `ResponseBase(success, data, error)` envelope, all auth-required except login
- **Celery tasks**: For factor calc, backtest, document parsing (async, return task_id)
- **Permission**: `require_permission` decorator on write endpoints, 403 + audit log on deny

### Frontend
- React + TypeScript + Ant Design + ECharts (echarts-for-react) + Zustand + Axios
- `services/*.ts` — API clients with typed responses
- `components/PermissionGuard.tsx` — frontend visibility control
- `components/Layout/Sidebar.tsx` — role-based menu

### Verification
- Frontend: `npx vite build` (must pass)
- Backend quant: `python -c "from app.quant import factors, backtest, metrics"` (must import OK)
- All .py files: syntax check with `python -m py_compile`

---

## Known Issues (do not fix, not blocking)
- `frontend/tsconfig.json` has `composite: true` pre-existing error — not blocking (Vite build works)
- `asyncpg` not installed locally — models can't be imported outside Docker (expected)
