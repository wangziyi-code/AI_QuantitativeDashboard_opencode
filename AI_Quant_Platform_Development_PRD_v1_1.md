# 企业级 AI 量化投研与风险控制平台 PRD v1.1（AI 开发版）

> 文档定位：本文件用于指导 AI 编程工具、研发团队、产品团队和技术负责人开发企业内部使用的 AI 驱动量化投资研究与风险控制平台。
>
> 本版本在产品蓝图基础上补充了：MVP 闭环、页面需求、API 规格、数据库设计、量化计算规则、AI Agent 规范、权限审计、异常场景、测试用例和开发任务拆分。

---

## 0. 文档信息

| 项目 | 内容 |
|---|---|
| 产品名称 | AI Quant Research & Risk Platform |
| 中文名称 | 企业级 AI 量化投研与风险控制平台 |
| 文档版本 | v1.1 AI 开发版 |
| 文档类型 | PRD + 开发需求说明 + 技术规格初稿 |
| 适用对象 | AI 编程工具、产品经理、架构师、前端、后端、数据工程师、量化研究员、AI 工程师、测试工程师 |
| 产品形态 | 企业内部 Web 平台 + 后端 API + 数据服务 + AI Agent + 量化计算引擎 |
| 第一阶段目标 | 打通投研、因子、回测、组合风控、AI 摘要、RAG、权限审计的最小闭环 |
| 重要声明 | 本平台仅用于企业内部投研、量化研究和风险控制辅助，不面向个人投资者，不作为自动投资建议系统，不直接生成或执行交易指令 |

---

## 1. 产品目标

### 1.1 一句话定位

建设一个企业内部使用的 **AI 驱动量化投研与风险控制平台**，将市场数据、财务数据、内部研究资料、因子模型、策略回测、组合风险、AI Agent 和审计权限统一到一个系统中。

### 1.2 核心目标

1. 统一企业内部投研数据和量化数据。
2. 建立可复用、可追溯的因子工厂。
3. 支持多因子策略创建、回测和结果解释。
4. 支持组合风险指标计算、预警和 AI 风险归因。
5. 支持企业内部文档 RAG 问答和报告生成。
6. 所有关键操作有权限控制和审计日志。
7. 为后续自动化投研、模型治理和策略生命周期管理打好基础。

### 1.3 产品边界

#### v1.1 包含

- 用户登录与角色权限
- 管理层首页驾驶舱
- 市场监控
- 资产搜索与资产详情
- 因子定义、因子计算、因子评分
- 多因子策略创建与回测
- 回测报告与 AI 策略解释
- 组合持仓、风险指标、风险预警
- AI 财报摘要、新闻摘要、风险解释
- 企业文档 RAG 知识库
- 审计日志
- 基础后台管理

#### v1.1 不包含

- 自动交易执行
- 高频交易系统
- 强化学习自动调仓
- 复杂衍生品定价
- 外部客户投顾服务
- 无人工审核的自动买卖建议
- 完整模型风险管理平台 MRM
- 完整投委会审批流系统

---

## 2. MVP 闭环

v1.1 的核心闭环必须可以完整跑通：

```text
用户登录
  ↓
查看管理层首页 / 市场状态
  ↓
搜索资产并查看资产详情
  ↓
查看或创建因子
  ↓
配置多因子策略
  ↓
运行回测
  ↓
查看收益、回撤、风险、持仓变化
  ↓
AI 生成策略解释和风险提示
  ↓
保存策略报告
  ↓
组合风控模块监控风险
  ↓
所有关键操作进入审计日志
```

### 2.1 MVP 成功标准

| 指标 | 目标 |
|---|---|
| 用户登录 | 支持账号密码登录和角色权限 |
| 资产数据 | 至少支持股票 / ETF 日频行情导入与展示 |
| 因子数量 | 至少内置 10 个基础因子 |
| 策略回测 | 至少支持一个多因子选股策略模板 |
| 风险指标 | 至少支持收益率、波动率、最大回撤、Sharpe、VaR |
| AI 摘要 | 支持市场摘要、资产摘要、策略解释、风险解释 |
| 审计日志 | 登录、查询、回测、AI 问答、导出均有记录 |
| 页面可用性 | P0 页面能正常访问和交互 |

---

## 3. 用户角色与权限

### 3.1 用户角色

| 角色 | 描述 | 核心诉求 |
|---|---|---|
| CIO / 投资负责人 | 管理层用户 | 看整体收益、风险、策略表现 |
| 基金经理 | 组合负责人 | 看持仓、风险、调仓建议 |
| 基本面研究员 | 研究资产和行业 | 看财报、新闻、估值、行业对比 |
| 量化研究员 | 研究因子和策略 | 建因子、跑回测、看归因 |
| 风控人员 | 风险控制 | 看风险指标、限额、预警 |
| 合规人员 | 合规审计 | 看审计日志、模型和 AI 输出留痕 |
| 数据工程师 | 数据维护 | 管数据接入、质量和任务 |
| 系统管理员 | 系统配置 | 管用户、角色、权限、系统参数 |

### 3.2 权限矩阵

| 功能 | CIO | 基金经理 | 研究员 | 量化 | 风控 | 合规 | 管理员 |
|---|---|---|---|---|---|---|---|
| 首页驾驶舱 | 读 | 读 | 部分读 | 部分读 | 读 | 读 | 管理 |
| 市场监控 | 读 | 读 | 读 | 读 | 读 | 读 | 管理 |
| 资产研究 | 读 | 读 | 写 | 读 | 读 | 读 | 管理 |
| 因子工厂 | 读 | 读 | 读 | 写 | 读 | 读 | 管理 |
| 策略工厂 | 审批 | 读 | 读 | 写 | 审核 | 读 | 管理 |
| 组合管理 | 读 | 写 | 部分读 | 读 | 读 | 读 | 管理 |
| 风控模块 | 读 | 读 | 部分读 | 读 | 写 | 读 | 管理 |
| AI Agent | 读 | 读 | 写 | 写 | 写 | 读 | 管理 |
| RAG 知识库 | 权限读 | 权限读 | 权限写 | 权限读 | 权限读 | 权限读 | 管理 |
| 审计日志 | 读 | 无 | 无 | 无 | 读 | 写 | 管理 |
| 权限管理 | 无 | 无 | 无 | 无 | 无 | 读 | 写 |

### 3.3 权限规则

1. 前端菜单按角色显示。
2. 后端 API 必须做权限校验，不能只依赖前端隐藏。
3. AI RAG 检索必须继承用户文档权限。
4. 用户无权限访问时返回 403，并记录审计日志。
5. 高风险操作需要二次确认，例如删除策略、修改风险阈值、导出敏感数据。

---

## 4. 产品模块总览

| 模块 | 优先级 | v1.1 是否实现 |
|---|---|---|
| 登录与权限 | P0 | 是 |
| 首页驾驶舱 | P0 | 是 |
| 市场监控 | P0 | 是 |
| 资产搜索与资产详情 | P0 | 是 |
| 因子工厂 | P0 | 是，基础版 |
| 策略工厂与回测 | P0 | 是，基础版 |
| 组合风险 | P0 | 是，基础版 |
| AI Agent 工作台 | P0 | 是，基础版 |
| RAG 知识库 | P1 | 是，基础版 |
| 审计日志 | P0 | 是 |
| 模型工厂 | P1 | 仅模型注册雏形 |
| 组合优化 | P1 | 简化版，可选 |
| 审批中心 | P2 | 预留 |
| 自动交易 | P3 | 不做 |

---

## 5. 页面需求

### 5.1 登录页

#### 路径

```text
/login
```

#### 页面元素

| 元素 | 类型 | 必填 | 说明 |
|---|---|---|---|
| 用户名 / 邮箱 | 输入框 | 是 | 登录账号 |
| 密码 | 输入框 | 是 | 密码 |
| 登录按钮 | 按钮 | 是 | 提交登录 |
| 错误提示 | 文本 | 否 | 登录失败提示 |

#### 交互规则

1. 登录成功后跳转到 `/dashboard`。
2. 登录失败展示错误原因。
3. 连续失败 5 次后可触发临时锁定或验证码。
4. 登录事件写入审计日志。

---

### 5.2 首页驾驶舱

#### 路径

```text
/dashboard
```

#### 用户

CIO、基金经理、风控、管理员。

#### 核心卡片

| 卡片 | 字段 |
|---|---|
| 资产总览 | AUM、今日收益、YTD 收益、现金比例 |
| 风险总览 | 最大回撤、年化波动率、VaR、CVaR、风险等级 |
| 策略表现 | 策略数量、上线策略、今日最佳策略、今日最差策略 |
| 市场状态 | 当前市场状态、风险偏好、波动率、主要指数涨跌 |
| 风险预警 | 最新预警、红色预警数量、待处理数量 |
| AI 简报 | 今日市场摘要、组合风险摘要 |

#### 图表

1. 组合净值曲线
2. 收益归因柱状图
3. 风险贡献图
4. 策略收益排名
5. 市场指数热力图

#### 筛选条件

| 筛选项 | 类型 |
|---|---|
| 组合 | 下拉选择 |
| 时间区间 | 日期范围 |
| 策略 | 多选 |
| 资产类别 | 多选 |

#### 按钮

| 按钮 | 行为 |
|---|---|
| 生成日报 | 调用 AI Report Agent |
| 导出 PDF | 导出当前驾驶舱 |
| 查看风险详情 | 跳转 `/risk/dashboard` |
| 查看策略详情 | 跳转 `/strategies` |

---

### 5.3 市场监控页

#### 路径

```text
/market
```

#### 功能

展示全球市场、指数、行业、宏观、波动率、商品、汇率等信息。

#### 页面模块

| 模块 | 内容 |
|---|---|
| 指数监控 | 指数名称、最新价、涨跌幅、成交额 |
| 行业热力图 | 行业涨跌幅、资金流、相对强弱 |
| 宏观指标 | 利率、通胀、PMI、就业、信用利差 |
| 波动率监控 | VIX、历史波动率、隐含波动率 |
| 商品外汇 | 黄金、原油、美元指数、主要货币对 |
| AI 市场摘要 | 市场状态、核心驱动、风险提示 |

#### AI 输出格式

```json
{
  "market_regime": "risk_on | risk_off | neutral | high_volatility | low_volatility",
  "summary": "今日市场摘要",
  "key_drivers": ["驱动因素1", "驱动因素2"],
  "risk_events": ["风险事件1"],
  "affected_assets": ["资产1", "资产2"],
  "confidence": 0.75,
  "citations": []
}
```

---

### 5.4 资产搜索页

#### 路径

```text
/assets
```

#### 功能

资产检索、筛选、排序和快速查看。

#### 表格字段

| 字段 | 说明 |
|---|---|
| 资产代码 | ticker / symbol |
| 资产名称 | name |
| 资产类别 | stock / ETF / bond / commodity |
| 市场 | CN / HK / US / EU |
| 行业 | industry |
| 最新价 | last_price |
| 涨跌幅 | daily_return |
| 市值 | market_cap |
| PE | pe_ratio |
| PB | pb_ratio |
| ROE | roe |
| 动量得分 | momentum_score |
| 综合得分 | total_score |
| 风险等级 | risk_level |

#### 筛选项

- 市场
- 行业
- 资产类别
- 市值区间
- PE 区间
- ROE 区间
- 综合评分区间
- 风险等级

---

### 5.5 资产详情页

#### 路径

```text
/assets/{asset_id}
```

#### 页面模块

| 模块 | 内容 |
|---|---|
| 基本信息 | 代码、名称、市场、行业、市值、交易状态 |
| 行情图 | K 线、成交量、均线 |
| 财务摘要 | 营收、净利润、毛利率、ROE、现金流 |
| 估值指标 | PE、PB、PS、EV/EBITDA、估值分位 |
| 因子评分 | 估值、成长、质量、动量、风险、综合得分 |
| 新闻与公告 | 新闻列表、公告列表、情绪分数 |
| AI 资产摘要 | 投资亮点、风险点、近期事件 |
| 研究笔记 | 内部研究笔记，可选 |

#### AI 资产摘要输出格式

```json
{
  "asset_id": "AAPL.US",
  "summary": "资产摘要",
  "bull_points": ["亮点1", "亮点2"],
  "bear_points": ["风险1", "风险2"],
  "recent_events": ["事件1"],
  "factor_explanation": "因子贡献解释",
  "risk_warning": "风险提示",
  "citations": []
}
```

---

### 5.6 因子列表页

#### 路径

```text
/factors
```

#### 表格字段

| 字段 | 说明 |
|---|---|
| 因子名称 | factor_name |
| 因子编码 | factor_code |
| 因子类型 | valuation / growth / quality / momentum / risk |
| 更新频率 | daily / weekly / monthly / quarterly |
| 数据来源 | data_source |
| 状态 | draft / active / disabled |
| 最近 IC | latest_ic |
| 平均 IC | avg_ic |
| Rank IC | rank_ic |
| 创建人 | created_by |
| 更新时间 | updated_at |

#### 按钮

- 新建因子
- 批量计算
- 查看因子详情
- 启用 / 停用

---

### 5.7 因子详情页

#### 路径

```text
/factors/{factor_id}
```

#### 页面模块

1. 因子基础信息
2. 因子公式
3. 数据来源
4. 历史 IC 曲线
5. 分组收益图
6. 多空组合收益图
7. 因子相关性
8. 因子覆盖率
9. 因子版本记录

---

### 5.8 策略列表页

#### 路径

```text
/strategies
```

#### 表格字段

| 字段 | 说明 |
|---|---|
| 策略名称 | strategy_name |
| 策略类型 | multi_factor / trend / mean_reversion |
| 负责人 | owner |
| 状态 | draft / backtested / approved / live / disabled |
| 年化收益 | annual_return |
| 最大回撤 | max_drawdown |
| Sharpe | sharpe |
| 胜率 | win_rate |
| 最近回测时间 | last_backtest_at |
| 创建时间 | created_at |

#### 按钮

- 新建策略
- 复制策略
- 运行回测
- 查看报告
- 删除策略

---

### 5.9 策略创建 / 编辑页

#### 路径

```text
/strategies/new
/strategies/{strategy_id}/edit
```

#### 表单字段

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| 策略名称 | 输入框 | 是 | 不可重复 |
| 策略类型 | 下拉 | 是 | v1.1 默认多因子选股 |
| 投资宇宙 | 多选 | 是 | 如沪深300、中证500、自定义资产池 |
| 回测开始日期 | 日期 | 是 | start_date |
| 回测结束日期 | 日期 | 是 | end_date |
| 初始资金 | 数字 | 是 | initial_capital |
| 调仓频率 | 下拉 | 是 | weekly / monthly / quarterly |
| 持仓数量 | 数字 | 是 | top_n |
| 因子选择 | 多选 | 是 | 至少 1 个因子 |
| 因子权重 | 数字 | 是 | 权重和必须等于 1 |
| 交易成本 | 数字 | 是 | 例如 0.001 |
| 滑点 | 数字 | 否 | 例如 0.0005 |
| 单票最大仓位 | 数字 | 否 | 例如 0.1 |
| 行业最大权重 | 数字 | 否 | 例如 0.3 |

#### 校验规则

1. 因子权重之和必须等于 1。
2. 回测开始日期必须早于结束日期。
3. 初始资金必须大于 0。
4. 持仓数量必须大于 0。
5. 交易成本不能小于 0。

---

### 5.10 回测结果页

#### 路径

```text
/backtests/{backtest_id}
```

#### 页面模块

| 模块 | 内容 |
|---|---|
| 回测摘要 | 年化收益、最大回撤、Sharpe、波动率、胜率 |
| 净值曲线 | 策略净值 vs 基准净值 |
| 回撤曲线 | 历史回撤 |
| 月度收益 | 月度收益热力图 |
| 持仓变化 | 每期持仓明细 |
| 交易记录 | 买入、卖出、费用、滑点 |
| 风险指标 | VaR、CVaR、Beta、波动率 |
| 因子贡献 | 各因子对收益贡献 |
| AI 策略解释 | 策略表现解释、风险、改进建议 |

#### AI 策略解释输出格式

```json
{
  "backtest_id": "bt_001",
  "summary": "策略表现总结",
  "performance_drivers": ["收益来源1", "收益来源2"],
  "risk_drivers": ["风险来源1"],
  "weak_periods": ["表现较差时期"],
  "improvement_suggestions": ["建议1", "建议2"],
  "warnings": ["过拟合风险", "换手率过高"],
  "confidence": 0.7,
  "citations": []
}
```

---

### 5.11 组合风险页

#### 路径

```text
/risk/dashboard
```

#### 页面模块

| 模块 | 内容 |
|---|---|
| 组合概览 | 组合名称、净值、收益、现金、杠杆 |
| 风险指标 | VaR、CVaR、最大回撤、波动率、Beta |
| 风险贡献 | 按资产、行业、策略拆分 |
| 暴露分析 | 行业、国家、币种、因子暴露 |
| 相关性矩阵 | 持仓资产相关性 |
| 压力测试 | 历史场景、自定义场景 |
| 预警中心 | 当前预警、历史预警、处理状态 |
| AI 风险解释 | 当前主要风险来源和建议动作 |

---

### 5.12 AI Agent 工作台

#### 路径

```text
/ai/workbench
```

#### 页面模块

1. Agent 选择器
2. 输入框
3. 参数选择区
4. 对话结果区
5. 引用来源区
6. 操作按钮：保存、导出、反馈、重新生成

#### 支持 Agent

- Market Agent
- Asset Research Agent
- Earnings Agent
- Strategy Agent
- Risk Agent
- Report Agent
- Compliance Agent

---

### 5.13 RAG 知识库页

#### 路径

```text
/knowledge
```

#### 功能

1. 上传文档
2. 文档解析
3. 文档检索
4. 文档问答
5. 引用定位
6. 权限管理

#### 支持文件类型

- PDF
- DOCX
- PPTX
- XLSX
- CSV
- TXT
- HTML

---

### 5.14 审计日志页

#### 路径

```text
/audit-logs
```

#### 表格字段

| 字段 | 说明 |
|---|---|
| 日志 ID | audit_id |
| 用户 | user_id / username |
| 角色 | role |
| 操作类型 | action_type |
| 操作对象 | object_type / object_id |
| 请求参数 | request_payload |
| 结果 | success / failed |
| IP | ip_address |
| 时间 | created_at |
| 风险等级 | risk_level |

#### 筛选项

- 用户
- 操作类型
- 时间范围
- 风险等级
- 成功 / 失败

---

## 6. API 规格

### 6.1 通用规范

#### Base URL

```text
/api/v1
```

#### 认证方式

```text
Authorization: Bearer <access_token>
```

#### 通用响应格式

```json
{
  "success": true,
  "data": {},
  "error": null,
  "request_id": "req_xxx"
}
```

#### 错误响应格式

```json
{
  "success": false,
  "data": null,
  "error": {
    "code": "PERMISSION_DENIED",
    "message": "无权限访问该资源"
  },
  "request_id": "req_xxx"
}
```

### 6.2 用户与权限 API

#### 登录

```http
POST /api/v1/auth/login
```

请求：

```json
{
  "email": "user@example.com",
  "password": "password"
}
```

响应：

```json
{
  "access_token": "jwt_token",
  "refresh_token": "refresh_token",
  "user": {
    "id": "user_001",
    "name": "张三",
    "role": "quant_researcher"
  }
}
```

#### 获取当前用户

```http
GET /api/v1/auth/me
```

#### 获取权限菜单

```http
GET /api/v1/auth/menus
```

---

### 6.3 资产 API

#### 获取资产列表

```http
GET /api/v1/assets
```

查询参数：

| 参数 | 类型 | 说明 |
|---|---|---|
| keyword | string | 搜索关键词 |
| market | string | 市场 |
| asset_type | string | 资产类型 |
| industry | string | 行业 |
| page | number | 页码 |
| page_size | number | 每页数量 |

响应：

```json
{
  "items": [
    {
      "asset_id": "AAPL.US",
      "symbol": "AAPL",
      "name": "Apple Inc.",
      "market": "US",
      "asset_type": "stock",
      "industry": "Technology",
      "last_price": 190.12,
      "daily_return": 0.012,
      "market_cap": 2900000000000
    }
  ],
  "total": 1
}
```

#### 获取资产详情

```http
GET /api/v1/assets/{asset_id}
```

#### 获取资产行情

```http
GET /api/v1/assets/{asset_id}/prices
```

查询参数：

| 参数 | 类型 | 说明 |
|---|---|---|
| start_date | string | 开始日期 |
| end_date | string | 结束日期 |
| frequency | string | daily / weekly / monthly |

#### 获取资产因子评分

```http
GET /api/v1/assets/{asset_id}/factor-scores
```

#### 获取 AI 资产摘要

```http
POST /api/v1/assets/{asset_id}/ai-summary
```

---

### 6.4 因子 API

#### 获取因子列表

```http
GET /api/v1/factors
```

#### 创建因子

```http
POST /api/v1/factors
```

请求：

```json
{
  "factor_code": "roe_ttm",
  "factor_name": "ROE TTM",
  "factor_type": "quality",
  "formula": "net_income_ttm / avg_equity",
  "data_source": "financial_statements",
  "frequency": "quarterly",
  "description": "过去十二个月净资产收益率"
}
```

#### 获取因子详情

```http
GET /api/v1/factors/{factor_id}
```

#### 计算因子

```http
POST /api/v1/factors/{factor_id}/calculate
```

请求：

```json
{
  "start_date": "2020-01-01",
  "end_date": "2025-12-31",
  "universe": "CSI300"
}
```

#### 获取因子检验结果

```http
GET /api/v1/factors/{factor_id}/analysis
```

---

### 6.5 策略 API

#### 获取策略列表

```http
GET /api/v1/strategies
```

#### 创建策略

```http
POST /api/v1/strategies
```

请求：

```json
{
  "strategy_name": "多因子质量动量策略",
  "strategy_type": "multi_factor",
  "universe": "CSI300",
  "factors": [
    {"factor_code": "roe_ttm", "weight": 0.3},
    {"factor_code": "momentum_60d", "weight": 0.3},
    {"factor_code": "pe_percentile", "weight": 0.2},
    {"factor_code": "volatility_60d", "weight": -0.2}
  ],
  "rebalance_frequency": "monthly",
  "top_n": 30,
  "benchmark": "CSI300"
}
```

#### 获取策略详情

```http
GET /api/v1/strategies/{strategy_id}
```

#### 更新策略

```http
PUT /api/v1/strategies/{strategy_id}
```

#### 删除策略

```http
DELETE /api/v1/strategies/{strategy_id}
```

---

### 6.6 回测 API

#### 运行回测

```http
POST /api/v1/backtests
```

请求：

```json
{
  "strategy_id": "strategy_001",
  "start_date": "2020-01-01",
  "end_date": "2025-12-31",
  "initial_capital": 10000000,
  "transaction_cost": 0.001,
  "slippage": 0.0005,
  "benchmark": "CSI300"
}
```

响应：

```json
{
  "backtest_id": "bt_001",
  "status": "queued"
}
```

#### 获取回测状态

```http
GET /api/v1/backtests/{backtest_id}/status
```

响应：

```json
{
  "backtest_id": "bt_001",
  "status": "running",
  "progress": 0.65
}
```

#### 获取回测结果

```http
GET /api/v1/backtests/{backtest_id}
```

响应：

```json
{
  "backtest_id": "bt_001",
  "strategy_id": "strategy_001",
  "annual_return": 0.128,
  "cumulative_return": 0.82,
  "max_drawdown": -0.18,
  "volatility": 0.16,
  "sharpe": 1.35,
  "sortino": 1.72,
  "win_rate": 0.56,
  "turnover": 2.1,
  "var_95": -0.025,
  "cvar_95": -0.041
}
```

#### 生成 AI 回测解释

```http
POST /api/v1/backtests/{backtest_id}/ai-explanation
```

---

### 6.7 组合与风控 API

#### 获取组合列表

```http
GET /api/v1/portfolios
```

#### 获取组合详情

```http
GET /api/v1/portfolios/{portfolio_id}
```

#### 获取组合持仓

```http
GET /api/v1/portfolios/{portfolio_id}/positions
```

#### 获取组合风险指标

```http
GET /api/v1/portfolios/{portfolio_id}/risk-metrics
```

#### 运行压力测试

```http
POST /api/v1/portfolios/{portfolio_id}/stress-test
```

请求：

```json
{
  "scenario_type": "market_crash",
  "shock": {
    "equity_market": -0.1,
    "interest_rate": 0.005,
    "fx": 0.02
  }
}
```

#### 获取风险预警

```http
GET /api/v1/risk-alerts
```

#### 处理风险预警

```http
POST /api/v1/risk-alerts/{alert_id}/resolve
```

请求：

```json
{
  "resolution": "已通知基金经理降低单一资产暴露",
  "status": "resolved"
}
```

#### 生成 AI 风险解释

```http
POST /api/v1/portfolios/{portfolio_id}/ai-risk-explanation
```

---

### 6.8 AI Agent API

#### 调用 Agent

```http
POST /api/v1/ai/agents/{agent_type}/run
```

请求：

```json
{
  "input": "请分析当前组合的主要风险来源",
  "context": {
    "portfolio_id": "pf_001",
    "date": "2026-05-16"
  },
  "require_citations": true
}
```

响应：

```json
{
  "agent_type": "risk_agent",
  "answer": "当前组合主要风险来自科技行业集中度和高波动资产暴露。",
  "confidence": 0.78,
  "citations": [
    {
      "source_type": "risk_metric",
      "source_id": "risk_001",
      "title": "组合风险指标",
      "snippet": "科技行业暴露为 42%"
    }
  ],
  "actions": [
    {
      "label": "查看风险详情",
      "url": "/risk/dashboard?portfolio_id=pf_001"
    }
  ]
}
```

---

### 6.9 RAG 知识库 API

#### 上传文档

```http
POST /api/v1/knowledge/documents
```

#### 获取文档列表

```http
GET /api/v1/knowledge/documents
```

#### 文档问答

```http
POST /api/v1/knowledge/query
```

请求：

```json
{
  "question": "这份研究报告对新能源行业的核心观点是什么？",
  "filters": {
    "asset_id": "新能源",
    "document_type": "research_report"
  },
  "require_citations": true
}
```

---

### 6.10 审计日志 API

#### 获取审计日志

```http
GET /api/v1/audit-logs
```

查询参数：

| 参数 | 类型 | 说明 |
|---|---|---|
| user_id | string | 用户 ID |
| action_type | string | 操作类型 |
| start_time | string | 开始时间 |
| end_time | string | 结束时间 |
| risk_level | string | 风险等级 |
| page | number | 页码 |
| page_size | number | 每页数量 |

---

## 7. 数据库设计

### 7.1 users

| 字段 | 类型 | 说明 |
|---|---|---|
| id | uuid | 用户 ID |
| email | varchar | 邮箱，唯一 |
| name | varchar | 姓名 |
| password_hash | varchar | 密码哈希 |
| status | varchar | active / disabled |
| created_at | timestamp | 创建时间 |
| updated_at | timestamp | 更新时间 |

### 7.2 roles

| 字段 | 类型 | 说明 |
|---|---|---|
| id | uuid | 角色 ID |
| role_code | varchar | 角色编码 |
| role_name | varchar | 角色名称 |
| description | text | 描述 |
| created_at | timestamp | 创建时间 |

### 7.3 user_roles

| 字段 | 类型 | 说明 |
|---|---|---|
| user_id | uuid | 用户 ID |
| role_id | uuid | 角色 ID |

### 7.4 assets

| 字段 | 类型 | 说明 |
|---|---|---|
| id | uuid | 资产 ID |
| symbol | varchar | 资产代码 |
| name | varchar | 资产名称 |
| asset_type | varchar | stock / ETF / bond / commodity |
| market | varchar | 市场 |
| currency | varchar | 币种 |
| industry | varchar | 行业 |
| sector | varchar | 板块 |
| listing_date | date | 上市日期 |
| status | varchar | active / suspended / delisted |
| created_at | timestamp | 创建时间 |
| updated_at | timestamp | 更新时间 |

### 7.5 market_prices

| 字段 | 类型 | 说明 |
|---|---|---|
| id | uuid | 价格记录 ID |
| asset_id | uuid | 资产 ID |
| trade_date | date | 交易日期 |
| open | numeric | 开盘价 |
| high | numeric | 最高价 |
| low | numeric | 最低价 |
| close | numeric | 收盘价 |
| adj_close | numeric | 复权收盘价 |
| volume | numeric | 成交量 |
| amount | numeric | 成交额 |
| source | varchar | 数据来源 |
| created_at | timestamp | 创建时间 |

索引：

```text
(asset_id, trade_date) unique
trade_date index
```

### 7.6 financial_statements

| 字段 | 类型 | 说明 |
|---|---|---|
| id | uuid | 财务记录 ID |
| asset_id | uuid | 资产 ID |
| report_date | date | 报告期 |
| fiscal_year | integer | 财年 |
| fiscal_quarter | integer | 季度 |
| revenue | numeric | 营收 |
| net_income | numeric | 净利润 |
| total_assets | numeric | 总资产 |
| total_liabilities | numeric | 总负债 |
| total_equity | numeric | 净资产 |
| operating_cash_flow | numeric | 经营现金流 |
| free_cash_flow | numeric | 自由现金流 |
| gross_margin | numeric | 毛利率 |
| roe | numeric | ROE |
| source | varchar | 数据来源 |
| created_at | timestamp | 创建时间 |

### 7.7 factor_definitions

| 字段 | 类型 | 说明 |
|---|---|---|
| id | uuid | 因子 ID |
| factor_code | varchar | 因子编码，唯一 |
| factor_name | varchar | 因子名称 |
| factor_type | varchar | valuation / growth / quality / momentum / risk / liquidity / nlp |
| formula | text | 计算公式 |
| description | text | 描述 |
| data_source | varchar | 数据来源 |
| frequency | varchar | daily / weekly / monthly / quarterly |
| direction | integer | 1 表示越大越好，-1 表示越小越好 |
| status | varchar | draft / active / disabled |
| created_by | uuid | 创建人 |
| created_at | timestamp | 创建时间 |
| updated_at | timestamp | 更新时间 |

### 7.8 factor_values

| 字段 | 类型 | 说明 |
|---|---|---|
| id | uuid | 因子值 ID |
| factor_id | uuid | 因子 ID |
| asset_id | uuid | 资产 ID |
| trade_date | date | 日期 |
| raw_value | numeric | 原始值 |
| standardized_value | numeric | 标准化值 |
| percentile | numeric | 分位数 |
| source | varchar | 来源 |
| created_at | timestamp | 创建时间 |

索引：

```text
(factor_id, asset_id, trade_date) unique
(asset_id, trade_date) index
```

### 7.9 strategy_definitions

| 字段 | 类型 | 说明 |
|---|---|---|
| id | uuid | 策略 ID |
| strategy_name | varchar | 策略名称 |
| strategy_type | varchar | 策略类型 |
| description | text | 描述 |
| owner_id | uuid | 负责人 |
| universe | varchar | 投资宇宙 |
| config_json | jsonb | 策略配置 |
| status | varchar | draft / backtested / approved / live / disabled |
| created_at | timestamp | 创建时间 |
| updated_at | timestamp | 更新时间 |

### 7.10 backtest_results

| 字段 | 类型 | 说明 |
|---|---|---|
| id | uuid | 回测 ID |
| strategy_id | uuid | 策略 ID |
| start_date | date | 开始日期 |
| end_date | date | 结束日期 |
| initial_capital | numeric | 初始资金 |
| config_json | jsonb | 回测配置 |
| annual_return | numeric | 年化收益 |
| cumulative_return | numeric | 累计收益 |
| max_drawdown | numeric | 最大回撤 |
| volatility | numeric | 年化波动 |
| sharpe | numeric | Sharpe |
| sortino | numeric | Sortino |
| win_rate | numeric | 胜率 |
| turnover | numeric | 换手率 |
| var_95 | numeric | 95% VaR |
| cvar_95 | numeric | 95% CVaR |
| status | varchar | queued / running / completed / failed |
| error_message | text | 错误信息 |
| created_by | uuid | 创建人 |
| created_at | timestamp | 创建时间 |

### 7.11 backtest_nav

| 字段 | 类型 | 说明 |
|---|---|---|
| id | uuid | ID |
| backtest_id | uuid | 回测 ID |
| trade_date | date | 日期 |
| nav | numeric | 策略净值 |
| benchmark_nav | numeric | 基准净值 |
| daily_return | numeric | 日收益 |
| benchmark_return | numeric | 基准收益 |
| drawdown | numeric | 回撤 |

### 7.12 backtest_positions

| 字段 | 类型 | 说明 |
|---|---|---|
| id | uuid | ID |
| backtest_id | uuid | 回测 ID |
| trade_date | date | 日期 |
| asset_id | uuid | 资产 ID |
| weight | numeric | 权重 |
| quantity | numeric | 数量 |
| market_value | numeric | 市值 |

### 7.13 portfolios

| 字段 | 类型 | 说明 |
|---|---|---|
| id | uuid | 组合 ID |
| portfolio_name | varchar | 组合名称 |
| owner_id | uuid | 负责人 |
| base_currency | varchar | 基础币种 |
| benchmark | varchar | 基准 |
| status | varchar | active / disabled |
| created_at | timestamp | 创建时间 |

### 7.14 portfolio_positions

| 字段 | 类型 | 说明 |
|---|---|---|
| id | uuid | ID |
| portfolio_id | uuid | 组合 ID |
| asset_id | uuid | 资产 ID |
| trade_date | date | 日期 |
| quantity | numeric | 数量 |
| market_value | numeric | 市值 |
| weight | numeric | 权重 |
| cost_basis | numeric | 成本 |

### 7.15 risk_metrics

| 字段 | 类型 | 说明 |
|---|---|---|
| id | uuid | ID |
| portfolio_id | uuid | 组合 ID |
| metric_date | date | 日期 |
| volatility | numeric | 波动率 |
| max_drawdown | numeric | 最大回撤 |
| var_95 | numeric | VaR |
| cvar_95 | numeric | CVaR |
| beta | numeric | Beta |
| sharpe | numeric | Sharpe |
| concentration | numeric | 集中度 |
| leverage | numeric | 杠杆率 |
| created_at | timestamp | 创建时间 |

### 7.16 risk_alerts

| 字段 | 类型 | 说明 |
|---|---|---|
| id | uuid | 预警 ID |
| portfolio_id | uuid | 组合 ID |
| alert_type | varchar | 预警类型 |
| severity | varchar | green / yellow / orange / red |
| title | varchar | 标题 |
| message | text | 预警内容 |
| metric_value | numeric | 当前指标值 |
| threshold | numeric | 阈值 |
| status | varchar | open / acknowledged / resolved |
| resolved_by | uuid | 处理人 |
| resolved_at | timestamp | 处理时间 |
| created_at | timestamp | 创建时间 |

### 7.17 documents

| 字段 | 类型 | 说明 |
|---|---|---|
| id | uuid | 文档 ID |
| title | varchar | 标题 |
| document_type | varchar | research_report / filing / meeting_note / risk_report |
| file_path | varchar | 文件路径 |
| owner_id | uuid | 上传人 |
| permission_level | varchar | 权限等级 |
| status | varchar | uploaded / parsed / indexed / failed |
| created_at | timestamp | 创建时间 |

### 7.18 document_chunks

| 字段 | 类型 | 说明 |
|---|---|---|
| id | uuid | chunk ID |
| document_id | uuid | 文档 ID |
| chunk_index | integer | 分片序号 |
| content | text | 文本内容 |
| embedding_id | varchar | 向量 ID |
| metadata_json | jsonb | 元数据 |
| created_at | timestamp | 创建时间 |

### 7.19 ai_conversations

| 字段 | 类型 | 说明 |
|---|---|---|
| id | uuid | 对话 ID |
| user_id | uuid | 用户 ID |
| agent_type | varchar | Agent 类型 |
| prompt | text | 用户输入 |
| response | text | AI 输出 |
| citations_json | jsonb | 引用 |
| confidence | numeric | 置信度 |
| created_at | timestamp | 创建时间 |

### 7.20 audit_logs

| 字段 | 类型 | 说明 |
|---|---|---|
| id | uuid | 日志 ID |
| user_id | uuid | 用户 ID |
| role_code | varchar | 用户角色 |
| action_type | varchar | 操作类型 |
| object_type | varchar | 对象类型 |
| object_id | varchar | 对象 ID |
| request_payload | jsonb | 请求参数 |
| response_status | varchar | success / failed |
| ip_address | varchar | IP 地址 |
| user_agent | text | 设备信息 |
| risk_level | varchar | low / medium / high |
| created_at | timestamp | 创建时间 |

---

## 8. 量化计算规则

### 8.1 行情数据规则

1. 默认使用复权收盘价 `adj_close` 计算收益率。
2. 日收益率计算：

```text
return_t = adj_close_t / adj_close_{t-1} - 1
```

3. 缺失行情处理：
   - 单日缺失：允许前值填充，但标记数据质量。
   - 连续缺失超过 5 个交易日：该资产从当期可交易池剔除。
4. 停牌处理：
   - 停牌期间不允许买入。
   - 已持仓资产按最近可用价格估值。
5. 退市处理：
   - 回测中必须保留退市资产历史，避免幸存者偏差。

### 8.2 财务数据规则

1. 财务因子必须使用公告日期后的数据，避免未来函数。
2. 若只有报告期没有公告日期，v1.1 默认使用报告期后 45 天作为可用日期。
3. 财务数据缺失时：
   - 单个字段缺失：该因子值为空。
   - 评分时空值用行业中位数或全市场中位数填充，并标记。

### 8.3 因子标准化规则

1. 所有因子先做 winsorize 去极值。
2. 默认去极值范围：1% 和 99% 分位。
3. 标准化方式默认使用 z-score：

```text
z = (x - mean) / std
```

4. 对方向为负的因子，例如波动率、PE，在评分时乘以 -1。
5. 可选支持行业中性化、市值中性化。

### 8.4 综合评分规则

多因子综合得分：

```text
score_i = Σ standardized_factor_i,k × weight_k
```

再转换为 0-100 分：

```text
score_0_100 = percentile_rank(score_i) × 100
```

### 8.5 内置基础因子

| 因子编码 | 名称 | 类型 | 方向 | 公式说明 |
|---|---|---|---|---|
| pe_percentile | PE 分位 | valuation | -1 | 当前 PE 在历史和横截面中的分位 |
| pb_percentile | PB 分位 | valuation | -1 | 当前 PB 分位 |
| ps_percentile | PS 分位 | valuation | -1 | 当前 PS 分位 |
| roe_ttm | ROE TTM | quality | 1 | 净利润 TTM / 平均净资产 |
| gross_margin | 毛利率 | quality | 1 | 毛利 / 营收 |
| revenue_growth_yoy | 营收同比增速 | growth | 1 | 本期营收 / 去年同期营收 - 1 |
| net_income_growth_yoy | 净利润同比增速 | growth | 1 | 本期净利润 / 去年同期净利润 - 1 |
| momentum_20d | 20 日动量 | momentum | 1 | 过去 20 日收益率 |
| momentum_60d | 60 日动量 | momentum | 1 | 过去 60 日收益率 |
| volatility_60d | 60 日波动率 | risk | -1 | 过去 60 日收益率标准差年化 |
| max_drawdown_120d | 120 日最大回撤 | risk | -1 | 过去 120 日最大回撤 |
| turnover_20d | 20 日换手活跃度 | liquidity | 1 | 过去 20 日平均换手率 |

### 8.6 回测规则

#### v1.1 支持的策略类型

多因子 Top N 选股策略。

#### 策略逻辑

1. 每个调仓日计算投资宇宙内资产综合评分。
2. 按得分从高到低排序。
3. 选择 Top N 资产。
4. 默认等权配置。
5. 调仓时卖出不在 Top N 的资产，买入新进入 Top N 的资产。
6. 扣除交易成本和滑点。

#### 调仓频率

- weekly
- monthly
- quarterly

#### 交易成本

```text
cost = turnover_amount × transaction_cost_rate
```

#### 滑点

```text
slippage_cost = turnover_amount × slippage_rate
```

#### 组合日收益

```text
portfolio_return_t = Σ weight_{i,t-1} × return_{i,t} - cost_t - slippage_t
```

#### 年化收益

```text
annual_return = (ending_nav / beginning_nav) ^ (252 / trading_days) - 1
```

#### 年化波动率

```text
annual_volatility = std(daily_returns) × sqrt(252)
```

#### Sharpe Ratio

```text
sharpe = (annual_return - risk_free_rate) / annual_volatility
```

v1.1 默认 `risk_free_rate = 0`，后续可配置。

#### 最大回撤

```text
max_drawdown = min(nav_t / max(nav_0...nav_t) - 1)
```

#### VaR

v1.1 默认使用历史模拟法：

```text
VaR_95 = daily_return 的 5% 分位数
```

#### CVaR

```text
CVaR_95 = 所有低于 VaR_95 的收益率平均值
```

### 8.7 回测反作弊规则

1. 不能使用未来价格。
2. 财务数据按可用日期处理。
3. 调仓信号在 T 日收盘后生成，T+1 执行。
4. 退市资产不能从历史样本中删除。
5. 回测报告必须展示交易成本、换手率和样本区间。

---

## 9. AI Agent 规范

### 9.1 通用规则

所有 AI Agent 必须遵守：

1. 不能直接生成交易指令。
2. 不能绕过权限访问数据。
3. 重要结论必须带引用或数据来源。
4. 输出必须包含风险提示。
5. 输出必须记录到 `ai_conversations`。
6. 用户反馈需要记录，后续用于优化。

### 9.2 Agent 输出通用结构

```json
{
  "summary": "结论摘要",
  "reasoning": ["理由1", "理由2"],
  "risks": ["风险1", "风险2"],
  "citations": [],
  "confidence": 0.75,
  "disclaimer": "本内容仅供内部研究和风险管理参考，不构成交易指令。"
}
```

### 9.3 Market Agent

#### 输入

- 市场行情
- 指数涨跌
- 行业表现
- 宏观指标
- 新闻事件

#### 允许调用

- 市场数据查询
- 新闻查询
- 宏观数据查询

#### 禁止调用

- 修改策略
- 修改持仓
- 生成交易指令

#### 输出

- 当前市场状态
- 核心驱动因素
- 风险事件
- 受影响资产
- 今日关注点

### 9.4 Asset Research Agent

#### 输入

- 资产 ID
- 行情数据
- 财务数据
- 因子评分
- 新闻公告
- 内部研究资料

#### 输出

- 资产摘要
- 投资亮点
- 风险点
- 估值状态
- 因子贡献解释
- 近期事件

### 9.5 Earnings Agent

#### 输入

- 财报文本
- 财务三表
- 历史财报
- 电话会纪要

#### 输出

- 收入变化
- 利润变化
- 现金流变化
- 管理层表述变化
- 风险披露变化
- 与历史对比

### 9.6 Strategy Agent

#### 输入

- 策略配置
- 回测结果
- 因子贡献
- 风险指标

#### 输出

- 策略表现总结
- 收益来源
- 风险来源
- 失效区间
- 过拟合风险
- 改进建议

### 9.7 Risk Agent

#### 输入

- 组合持仓
- 风险指标
- 市场数据
- 风险限额
- 历史预警

#### 输出

- 当前风险等级
- 主要风险来源
- 受影响资产
- 是否超限
- 建议处理动作
- 数据证据

### 9.8 Compliance Agent

#### 输入

- 用户操作日志
- AI 输出记录
- 策略变更记录
- 权限配置

#### 输出

- 可疑操作
- 越权访问风险
- AI 无引用输出
- 高风险导出行为
- 审计报告摘要

---

## 10. RAG 知识库设计

### 10.1 文档处理流程

```text
上传文档
  ↓
保存原文件
  ↓
识别文档类型和权限
  ↓
解析文本 / 表格
  ↓
切分 Chunk
  ↓
生成 Embedding
  ↓
写入向量库和全文索引
  ↓
用户检索或问答
  ↓
返回答案和引用
```

### 10.2 Chunk 规则

| 项目 | 规则 |
|---|---|
| chunk_size | 800-1200 tokens |
| overlap | 100-200 tokens |
| metadata | document_id、page、section、asset_id、industry、date、permission_level |

### 10.3 检索规则

1. 默认使用混合检索：关键词 + 向量检索。
2. 检索结果必须经过权限过滤。
3. 重要回答必须至少返回 1 条引用。
4. 若无相关资料，AI 必须说明“未找到足够依据”，不能编造。

---

## 11. 风控规则

### 11.1 风险指标

| 指标 | v1.1 是否支持 |
|---|---|
| 最大回撤 | 是 |
| 年化波动率 | 是 |
| VaR | 是 |
| CVaR | 是 |
| Beta | 是，可选 |
| Sharpe | 是 |
| 集中度 | 是 |
| 行业暴露 | 是 |
| 相关性矩阵 | 是 |
| 压力测试 | 基础版 |
| 流动性风险 | 简化版 |

### 11.2 预警等级

| 等级 | 条件示例 | 行为 |
|---|---|---|
| green | 风险正常 | 无需处理 |
| yellow | 指标接近阈值 80% | 发送提醒 |
| orange | 指标接近阈值 100% | 风控复核 |
| red | 指标超过阈值 | 强制处理并记录 |

### 11.3 默认阈值

| 指标 | 黄色 | 橙色 | 红色 |
|---|---:|---:|---:|
| 最大回撤 | -8% | -12% | -15% |
| 单一资产权重 | 8% | 10% | 12% |
| 单一行业权重 | 25% | 30% | 35% |
| VaR 95 | -2% | -3% | -4% |
| 年化波动率 | 18% | 22% | 25% |

---

## 12. 审计要求

### 12.1 必须记录的操作

- 用户登录 / 登出
- 查询资产
- 查询持仓
- 创建因子
- 修改因子
- 创建策略
- 修改策略
- 运行回测
- 查看回测结果
- 调用 AI Agent
- 上传文档
- 文档问答
- 导出报告
- 修改权限
- 处理风险预警

### 12.2 高风险操作

| 操作 | 风险等级 |
|---|---|
| 导出持仓 | high |
| 修改风险阈值 | high |
| 删除策略 | high |
| 修改权限 | high |
| 查看敏感文档 | medium |
| 调用 AI 生成投资报告 | medium |
| 普通查询 | low |

---

## 13. 异常场景与处理

| 场景 | 处理方式 |
|---|---|
| 用户无权限 | 返回 403，记录审计 |
| 行情数据缺失 | 前端提示数据缺失，后端标记数据质量 |
| 回测任务失败 | 状态置为 failed，保存错误信息 |
| AI 服务超时 | 返回降级提示，不影响核心功能 |
| RAG 无结果 | 明确提示未找到足够依据 |
| 因子计算失败 | 记录失败资产和错误原因 |
| 数据库连接失败 | 返回系统繁忙，记录错误日志 |
| 文件解析失败 | 文档状态置为 failed，允许重试 |
| 风险指标异常 | 标记异常，不生成误导性预警 |
| 导出失败 | 提示失败原因，支持重试 |

---

## 14. 非功能需求

### 14.1 性能要求

| 场景 | 要求 |
|---|---|
| 首页加载 | ≤ 3 秒 |
| 资产列表查询 | ≤ 2 秒 |
| 资产详情页 | ≤ 3 秒 |
| 回测任务提交 | ≤ 2 秒返回任务 ID |
| 回测任务执行 | 异步执行 |
| AI 首字响应 | ≤ 5 秒，允许流式输出 |
| 风险指标刷新 | 日频数据 T+0，实时数据 ≤ 1 分钟 |

### 14.2 安全要求

1. 密码必须哈希存储。
2. API 必须鉴权。
3. 敏感数据导出需要记录审计。
4. 支持 RBAC。
5. 支持后续接入 SSO。
6. RAG 检索必须做权限过滤。
7. 防止 Prompt Injection 获取无权限数据。

### 14.3 可用性要求

1. 核心服务可用性目标 ≥ 99.5%。
2. 回测和 AI 服务失败不能影响登录、查看和风控核心功能。
3. 关键任务支持重试。
4. 重要数据定期备份。

---

## 15. 测试用例

### 15.1 登录权限测试

| 用例 | 前置条件 | 操作 | 预期结果 |
|---|---|---|---|
| 正常登录 | 用户存在 | 输入正确账号密码 | 登录成功 |
| 错误密码 | 用户存在 | 输入错误密码 | 登录失败 |
| 无权限访问 | 研究员角色 | 访问审计日志页 | 返回 403 |
| 权限菜单 | 风控角色 | 登录系统 | 只显示授权菜单 |

### 15.2 资产模块测试

| 用例 | 操作 | 预期结果 |
|---|---|---|
| 搜索资产 | 输入代码或名称 | 返回匹配资产 |
| 查看详情 | 点击资产 | 展示行情、财务、因子 |
| 缺失行情 | 查询无行情资产 | 展示缺失提示 |

### 15.3 因子模块测试

| 用例 | 操作 | 预期结果 |
|---|---|---|
| 创建因子 | 填写因子表单 | 创建成功 |
| 因子公式为空 | 提交空公式 | 校验失败 |
| 计算因子 | 选择时间区间 | 生成 factor_values |
| 因子评分 | 查看资产评分 | 展示分项和综合得分 |

### 15.4 回测模块测试

| 用例 | 操作 | 预期结果 |
|---|---|---|
| 创建策略 | 配置多因子策略 | 创建成功 |
| 因子权重不等于 1 | 提交策略 | 校验失败 |
| 运行回测 | 点击运行 | 返回 backtest_id |
| 查看结果 | 回测完成后打开结果页 | 展示指标和图表 |
| 回测失败 | 人为缺失数据 | 状态 failed，展示错误 |

### 15.5 风控模块测试

| 用例 | 操作 | 预期结果 |
|---|---|---|
| 计算风险 | 查询组合风险 | 返回风险指标 |
| 超限预警 | 设置超限数据 | 生成红色预警 |
| 处理预警 | 填写处理结果 | 状态变 resolved |

### 15.6 AI 模块测试

| 用例 | 操作 | 预期结果 |
|---|---|---|
| 市场摘要 | 调用 Market Agent | 返回摘要和引用 |
| RAG 无结果 | 问无资料问题 | 提示无足够依据 |
| 权限过滤 | 用户问无权限文档 | 不返回无权限内容 |
| AI 留痕 | 调用任意 Agent | 写入 ai_conversations |

### 15.7 审计测试

| 用例 | 操作 | 预期结果 |
|---|---|---|
| 登录审计 | 用户登录 | 生成登录日志 |
| 回测审计 | 用户运行回测 | 生成回测日志 |
| 导出审计 | 用户导出报告 | 生成高风险日志 |

---

## 16. 开发任务拆分

### Sprint 1：项目基础与权限

#### 目标

搭建前后端项目、数据库、登录和基础权限。

#### 任务

1. 创建前端项目。
2. 创建后端 API 项目。
3. 创建数据库 Schema 初版。
4. 实现用户表、角色表、权限表。
5. 实现登录 API。
6. 实现 JWT 鉴权。
7. 实现前端登录页。
8. 实现权限菜单。
9. 实现审计日志基础写入。

#### 验收

用户可以登录，不同角色看到不同菜单。

---

### Sprint 2：资产与行情

#### 目标

实现资产列表、资产详情和行情展示。

#### 任务

1. 实现 assets 表和 market_prices 表。
2. 实现资产导入脚本。
3. 实现资产列表 API。
4. 实现资产详情 API。
5. 实现行情 API。
6. 实现资产搜索页。
7. 实现资产详情页。
8. 实现 K 线或净值图。

#### 验收

用户可以搜索资产并查看历史行情。

---

### Sprint 3：因子工厂基础版

#### 目标

实现基础因子定义、计算和评分。

#### 任务

1. 实现 factor_definitions 表。
2. 实现 factor_values 表。
3. 内置基础因子。
4. 实现因子列表 API。
5. 实现因子计算任务。
6. 实现因子标准化和综合评分。
7. 实现因子列表页。
8. 实现资产详情页因子评分模块。

#### 验收

资产详情页可以展示因子分项和综合得分。

---

### Sprint 4：策略与回测

#### 目标

实现多因子策略创建和回测。

#### 任务

1. 实现 strategy_definitions 表。
2. 实现 backtest_results 表。
3. 实现 backtest_nav 表。
4. 实现 backtest_positions 表。
5. 实现策略创建 API。
6. 实现回测任务 API。
7. 实现多因子 Top N 回测逻辑。
8. 实现策略列表页。
9. 实现策略创建页。
10. 实现回测结果页。

#### 验收

用户可以创建多因子策略并运行回测，查看收益、回撤和风险指标。

---

### Sprint 5：组合风险

#### 目标

实现组合持仓和风险监控基础版。

#### 任务

1. 实现 portfolios 表。
2. 实现 portfolio_positions 表。
3. 实现 risk_metrics 表。
4. 实现 risk_alerts 表。
5. 实现组合详情 API。
6. 实现风险指标计算。
7. 实现风险预警规则。
8. 实现风险看板。
9. 实现预警处理功能。

#### 验收

用户可以查看组合风险，系统可以生成并处理风险预警。

---

### Sprint 6：AI Agent 基础版

#### 目标

实现 AI 市场摘要、资产摘要、策略解释和风险解释。

#### 任务

1. 实现 ai_conversations 表。
2. 实现 AI Agent 通用调用接口。
3. 实现 Market Agent。
4. 实现 Asset Research Agent。
5. 实现 Strategy Agent。
6. 实现 Risk Agent。
7. 实现 AI 工作台页面。
8. 在回测结果页接入 AI 策略解释。
9. 在风控页接入 AI 风险解释。

#### 验收

用户可以在关键页面调用 AI，并且 AI 输出被留痕。

---

### Sprint 7：RAG 知识库

#### 目标

实现文档上传、解析、检索和问答。

#### 任务

1. 实现 documents 表。
2. 实现 document_chunks 表。
3. 实现文档上传接口。
4. 实现文档解析任务。
5. 实现向量化和索引。
6. 实现知识库问答 API。
7. 实现知识库页面。
8. 实现引用展示。
9. 实现文档权限过滤。

#### 验收

用户可以上传文档并基于权限进行问答，回答展示引用。

---

### Sprint 8：审计、测试与部署

#### 目标

完成审计、测试、部署和系统打磨。

#### 任务

1. 补齐所有关键操作审计。
2. 实现审计日志页面。
3. 编写单元测试。
4. 编写 API 测试。
5. 编写回测正确性测试。
6. 编写权限测试。
7. 编写 AI 输出测试。
8. 完成 Docker 部署。
9. 完成环境变量配置。
10. 完成 README 和运维文档。

#### 验收

系统可以在测试环境部署并完整跑通 MVP 闭环。

---

## 17. 推荐技术栈

### 17.1 快速开发版

| 层级 | 技术 |
|---|---|
| 前端 | React + TypeScript + Ant Design + ECharts |
| 后端 | Python FastAPI |
| 数据库 | PostgreSQL |
| 缓存 | Redis |
| 任务队列 | Celery / RQ |
| 量化计算 | Pandas + NumPy |
| 图表 | ECharts / Plotly |
| AI | OpenAI API 或企业私有大模型接口 |
| RAG | pgvector / Milvus + LangChain / LlamaIndex |
| 鉴权 | JWT，后续接 Keycloak / SSO |
| 部署 | Docker Compose，后续 Kubernetes |

### 17.2 企业增强版

| 层级 | 技术 |
|---|---|
| 湖仓 | S3 / MinIO + Iceberg / Delta Lake |
| OLAP | ClickHouse |
| 流处理 | Kafka + Flink |
| 调度 | Airflow / Dagster |
| 模型管理 | MLflow |
| 模型服务 | BentoML / KServe |
| 监控 | Prometheus + Grafana + OpenTelemetry |
| 权限 | Keycloak / LDAP / SAML |
| 搜索 | OpenSearch |

---

## 18. 目录结构建议

### 18.1 后端目录

```text
backend/
  app/
    api/
      v1/
        auth.py
        assets.py
        factors.py
        strategies.py
        backtests.py
        portfolios.py
        risk.py
        ai.py
        knowledge.py
        audit.py
    core/
      config.py
      security.py
      permissions.py
    db/
      session.py
      models.py
      migrations/
    services/
      asset_service.py
      factor_service.py
      backtest_service.py
      risk_service.py
      ai_service.py
      rag_service.py
      audit_service.py
    quant/
      factors.py
      backtest.py
      metrics.py
      risk.py
    schemas/
      auth.py
      assets.py
      factors.py
      strategies.py
      backtests.py
      risk.py
      ai.py
    tasks/
      factor_tasks.py
      backtest_tasks.py
      document_tasks.py
  tests/
  Dockerfile
  requirements.txt
```

### 18.2 前端目录

```text
frontend/
  src/
    pages/
      Login/
      Dashboard/
      Market/
      Assets/
      Factors/
      Strategies/
      Backtests/
      Risk/
      AIWorkbench/
      Knowledge/
      AuditLogs/
    components/
      Layout/
      Charts/
      Tables/
      PermissionGuard/
      AIResponse/
    services/
      auth.ts
      assets.ts
      factors.ts
      strategies.ts
      backtests.ts
      risk.ts
      ai.ts
      knowledge.ts
    store/
    utils/
  package.json
  Dockerfile
```

---

## 19. 环境变量建议

```text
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

---

## 20. 验收标准总表

| 模块 | 验收标准 |
|---|---|
| 登录权限 | 用户可登录，不同角色菜单不同，无权限返回 403 |
| 资产模块 | 可搜索资产、查看详情、展示行情 |
| 因子模块 | 可查看因子、计算因子、展示资产评分 |
| 策略模块 | 可创建多因子策略、运行回测 |
| 回测模块 | 可展示净值、回撤、指标、持仓、交易记录 |
| 风控模块 | 可计算风险指标、生成预警、处理预警 |
| AI 模块 | 可生成市场、资产、策略、风险解释，并留痕 |
| RAG 模块 | 可上传文档、问答、展示引用、按权限过滤 |
| 审计模块 | 关键操作均有审计日志 |
| 部署 | 可通过 Docker Compose 在测试环境运行 |

---

## 21. AI 编程工具执行建议

如果使用 AI 编程工具开发，不建议一次性让 AI “开发整个平台”。建议按以下顺序下发任务：

```text
1. 根据本文档创建项目骨架
2. 实现数据库模型和迁移脚本
3. 实现登录、JWT 和权限中间件
4. 实现资产与行情 API
5. 实现前端基础布局和资产页面
6. 实现因子定义、因子计算和评分
7. 实现策略创建和回测引擎
8. 实现回测结果页
9. 实现组合风险和预警
10. 实现 AI Agent 基础接口
11. 实现 RAG 文档问答
12. 实现审计日志
13. 编写测试用例
14. Docker 化部署
```

每次让 AI 只完成一个 Sprint 或一个模块，并要求：

1. 先说明设计。
2. 再生成代码。
3. 再补充测试。
4. 再运行检查。
5. 不要跨模块随意修改。
6. 所有接口和数据结构必须遵守本文档。

---

## 22. 后续版本规划

### v1.2

- 完整策略审批流
- 模型注册和模型验证报告
- 更多策略模板
- 更多因子检验工具
- 压力测试增强

### v1.3

- 组合优化
- Black-Litterman
- Risk Parity
- 模型漂移监控
- AI 投研报告自动生成

### v2.0

- 多 Agent 协作投研系统
- 完整模型风险管理 MRM
- 实时风控中心
- 与交易系统的只读或审批后联动
- 企业级 SSO 与组织权限体系

---

## 23. 最终说明

本 PRD v1.1 的目标不是一次性实现所有企业级能力，而是让 AI 编程工具和研发团队能够开发出一个结构清晰、可运行、可扩展、可审计的第一版平台。

第一版必须坚持：

```text
小闭环优先
数据可信优先
风控优先
审计优先
AI 可追溯优先
不自动交易
不绕过人工审核
```

当 v1.1 跑通后，再逐步升级为完整的企业级 AI QuantOS。
