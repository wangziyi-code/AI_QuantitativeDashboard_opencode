import api from './api';

export const searchAssets = (params: {
  keyword?: string;
  market?: string;
  asset_type?: string;
  industry?: string;
  page?: number;
  page_size?: number;
}) => api.get('/assets', { params });

export const getAssetDetail = (assetId: string) => api.get(`/assets/${assetId}`);

export const getAssetPrices = (assetId: string, params?: { start_date?: string; end_date?: string; frequency?: string }) =>
  api.get(`/assets/${assetId}/prices`, { params });

export const getAssetFinancials = (assetId: string) => api.get(`/assets/${assetId}/financials`);
