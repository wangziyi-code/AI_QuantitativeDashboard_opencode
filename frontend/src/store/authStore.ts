import { create } from 'zustand';
import * as authService from '@/services/auth';
import { getToken, setToken, removeToken, setRefreshToken } from '@/utils/token';

interface MenuItem {
  module: string;
  permission_level: string;
}

interface Role {
  role_code: string;
  role_name: string;
}

interface User {
  id: string;
  email: string;
  name: string;
  roles: Role[];
}

interface AuthState {
  user: User | null;
  token: string | null;
  menus: MenuItem[];
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  fetchUser: () => Promise<void>;
  fetchMenus: () => Promise<void>;
  logout: () => Promise<void>;
  setTokenFromStorage: () => void;
}

const useAuthStore = create<AuthState>((set, get) => ({
  user: null,
  token: null,
  menus: [],
  loading: false,

  setTokenFromStorage: () => {
    const token = getToken();
    if (token) {
      set({ token });
    }
  },

  login: async (email: string, password: string) => {
    set({ loading: true });
    try {
      // API interceptor returns ResponseBase: { success, data, error, request_id }
      const res: any = await authService.login({ email, password });
      const payload = res.data || res;
      const { access_token, refresh_token } = payload;
      setToken(access_token);
      if (refresh_token) setRefreshToken(refresh_token);
      set({ token: access_token });
      await Promise.all([get().fetchUser(), get().fetchMenus()]);
    } finally {
      set({ loading: false });
    }
  },

  fetchUser: async () => {
    try {
      const res: any = await authService.getMe();
      // ResponseBase.data contains the user object
      const user = res.data || res;
      set({ user });
    } catch {
      removeToken();
      set({ token: null, user: null });
    }
  },

  fetchMenus: async () => {
    try {
      const res: any = await authService.getMenus();
      // ResponseBase.data = { modules: [{ module, permission_level }] }
      const data = res.data || res;
      const modules = data?.modules || data;
      set({ menus: Array.isArray(modules) ? modules : [] });
    } catch {
      set({ menus: [] });
    }
  },

  logout: async () => {
    try {
      await authService.logout();
    } catch {
      // ignore
    }
    removeToken();
    set({ token: null, user: null, menus: [] });
    window.location.href = '/login';
  },
}));

export default useAuthStore;
