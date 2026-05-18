import api from './api';

// ── Portfolio ──

export interface PortfolioItem {
  portfolio_id: string;
  portfolio_name: string;
  owner_name?: string;
  base_currency: string;
  benchmark?: string;
  status: string;
  created_at: string;
}

export interface PortfolioDetail extends PortfolioItem {
  position_count: number;
  latest_risk_date?: string;
}

export interface PositionItem {
  asset_id: string;
  asset_name?: string;
  symbol?: string;
  industry?: string;
  trade_date: string;
  quantity?: number;
  market_value?: number;
  weight?: number;
  cost_basis?: number;
}

export interface RiskMetricsData {
  portfolio_id: string;
  metric_date: string;
  volatility?: number;
  max_drawdown?: number;
  var_95?: number;
  cvar_95?: number;
  beta?: number;
  sharpe?: number;
  concentration?: number;
  leverage?: number;
}

export interface RiskAlertItem {
  alert_id: string;
  portfolio_id: string;
  portfolio_name?: string;
  alert_type: string;
  severity: string;
  title: string;
  message?: string;
  metric_value?: number;
  threshold?: number;
  status: string;
  resolved_by_name?: string;
  resolved_at?: string;
  created_at: string;
}

export interface StressTestResult {
  scenario: string;
  description?: string;
  equity_shock_per_day?: number;
  duration_days?: number;
  portfolio_impact: number;
  shocked_assets?: string[];
}

export interface CorrelationMatrix {
  portfolio_id: string;
  trade_date?: string;
  asset_ids: string[];
  matrix: (number | null)[][];
}

// ── AI ──

export interface AgentInfo {
  agent_type: string;
  display_name: string;
  description: string;
}

export interface AgentRunResult {
  agent_type: string;
  answer: Record<string, unknown>;
  conversation_id: string;
}

export interface ConversationItem {
  conversation_id: string;
  agent_type: string;
  prompt?: string;
  response_summary?: string;
  confidence?: number;
  created_at: string;
}

// ── Portfolio API ──

export const portfolioApi = {
  list: () => api.get<PortfolioItem[]>('/portfolios').then(r => r.data),
  get: (id: string) => api.get<PortfolioDetail>(`/portfolios/${id}`).then(r => r.data),
  create: (data: Partial<PortfolioItem>) => api.post<PortfolioDetail>('/portfolios', data).then(r => r.data),
  update: (id: string, data: Partial<PortfolioItem>) => api.put<PortfolioDetail>(`/portfolios/${id}`, data).then(r => r.data),
  getPositions: (id: string, tradeDate?: string) =>
    api.get<{ portfolio_id: string; trade_date?: string; positions: PositionItem[] }>(
      `/portfolios/${id}/positions`,
      { params: tradeDate ? { trade_date: tradeDate } : undefined },
    ).then(r => r.data),
  getRiskMetrics: (id: string, startDate?: string, endDate?: string) =>
    api.get<{ portfolio_id: string; metrics: RiskMetricsData[] }>(
      `/portfolios/${id}/risk-metrics`,
      { params: { start_date: startDate, end_date: endDate } },
    ).then(r => r.data),
  computeRisk: (id: string, metricDate: string) =>
    api.post(`/portfolios/${id}/compute-risk`, null, { params: { metric_date: metricDate } }).then(r => r.data),
  runStressTest: (id: string, data: { scenario_type?: string; custom_shocks?: Record<string, number> }) =>
    api.post<StressTestResult>(`/portfolios/${id}/stress-test`, data).then(r => r.data),
  getCorrelation: (id: string, tradeDate?: string) =>
    api.get<CorrelationMatrix>(
      `/portfolios/${id}/correlation`,
      { params: tradeDate ? { trade_date: tradeDate } : undefined },
    ).then(r => r.data),
};

// ── Risk Alerts API ──

export const riskAlertApi = {
  list: (params?: { portfolio_id?: string; severity?: string; status?: string }) =>
    api.get<{ alerts: RiskAlertItem[]; total: number }>('/risk-alerts', { params }).then(r => r.data),
  resolve: (alertId: string, data: { resolution?: string; status: string }) =>
    api.post(`/risk-alerts/${alertId}/resolve`, data).then(r => r.data),
};

// ── AI API ──

export const aiApi = {
  listAgents: () => api.get<AgentInfo[]>('/ai/agents').then(r => r.data),
  runAgent: (agentType: string, data: { input: string; context?: Record<string, unknown>; require_citations?: boolean }) =>
    api.post<AgentRunResult>(`/ai/agents/${agentType}/run`, data).then(r => r.data),
  listConversations: (params?: { agent_type?: string; limit?: number }) =>
    api.get<ConversationItem[]>('/ai/conversations', { params }).then(r => r.data),
  getConversation: (id: string) => api.get(`/ai/conversations/${id}`).then(r => r.data),
};
