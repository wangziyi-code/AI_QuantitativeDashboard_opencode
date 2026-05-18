import api from './api';

// ── Strategies ──

export const getStrategies = (params?: {
  status?: string;
  page?: number;
  page_size?: number;
}) => api.get('/strategies', { params });

export const getStrategyDetail = (strategyId: string) => api.get(`/strategies/${strategyId}`);

export const createStrategy = (data: {
  strategy_name: string;
  strategy_type?: string;
  description?: string;
  universe?: string;
  factors: { factor_code: string; weight: number }[];
  rebalance_frequency?: string;
  top_n?: number;
  benchmark?: string;
}) => api.post('/strategies', data);

export const updateStrategy = (strategyId: string, data: Record<string, unknown>) =>
  api.put(`/strategies/${strategyId}`, data);

export const deleteStrategy = (strategyId: string) => api.delete(`/strategies/${strategyId}`);

// ── Backtests ──

export const submitBacktest = (data: {
  strategy_id: string;
  start_date: string;
  end_date: string;
  initial_capital?: number;
  transaction_cost?: number;
  slippage?: number;
  benchmark?: string;
}) => api.post('/backtests', data);

export const getBacktestStatus = (backtestId: string) => api.get(`/backtests/${backtestId}/status`);

export const getBacktestResult = (backtestId: string) => api.get(`/backtests/${backtestId}`);

export const getBacktestNav = (backtestId: string) => api.get(`/backtests/${backtestId}/nav`);

export const getBacktestPositions = (backtestId: string, params?: { trade_date?: string }) =>
  api.get(`/backtests/${backtestId}/positions`, { params });
