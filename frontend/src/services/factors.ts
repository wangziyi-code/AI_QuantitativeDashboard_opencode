import api from './api';

export const getFactorList = (params?: {
  factor_type?: string;
  active_only?: boolean;
}) => api.get('/factors', { params });

export const getFactorDetail = (factorId: string) => api.get(`/factors/${factorId}`);

export const triggerFactorCalculation = (data: {
  trade_date: string;
  factor_codes?: string[];
}) => api.post('/factors/calculate', data);

export const getFactorAnalysis = (factorId: string, params: {
  trade_date: string;
  page?: number;
  page_size?: number;
}) => api.get(`/factors/${factorId}/analysis`, { params });

export const getAssetFactorScores = (assetId: string, params?: {
  trade_date?: string;
}) => api.get(`/assets/${assetId}/factor-scores`, { params });
