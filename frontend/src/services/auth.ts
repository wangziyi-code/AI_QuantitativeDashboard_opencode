import api from './api';

export const login = (data: { email: string; password: string }) =>
  api.post('/auth/login', data);

export const getMe = () => api.get('/auth/me');

export const getMenus = () => api.get('/auth/menus');

export const refreshToken = (refresh_token: string) =>
  api.post('/auth/refresh', { refresh_token });

export const logout = () => api.post('/auth/logout');
