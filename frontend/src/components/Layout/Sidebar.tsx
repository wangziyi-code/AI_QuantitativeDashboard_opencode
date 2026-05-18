import { useMemo } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { Menu } from 'antd';
import type { MenuProps } from 'antd';
import {
  DashboardOutlined,
  StockOutlined,
  SearchOutlined,
  ExperimentOutlined,
  ThunderboltOutlined,
  PieChartOutlined,
  AlertOutlined,
  RobotOutlined,
  BookOutlined,
  FileSearchOutlined,
  SafetyOutlined,
} from '@ant-design/icons';
import useAuthStore from '@/store/authStore';

const MODULE_CONFIG: Record<string, { label: string; icon: React.ReactNode; path: string }> = {
  dashboard: { label: '仪表盘', icon: <DashboardOutlined />, path: '/dashboard' },
  market: { label: '市场监控', icon: <StockOutlined />, path: '/market' },
  assets: { label: '资产研究', icon: <SearchOutlined />, path: '/assets' },
  factors: { label: '因子工厂', icon: <ExperimentOutlined />, path: '/factors' },
  strategies: { label: '策略工厂', icon: <ThunderboltOutlined />, path: '/strategies' },
  portfolios: { label: '组合管理', icon: <PieChartOutlined />, path: '/portfolios' },
  risk: { label: '风险监控', icon: <AlertOutlined />, path: '/risk' },
  ai: { label: 'AI 工作台', icon: <RobotOutlined />, path: '/ai' },
  knowledge: { label: '知识库', icon: <BookOutlined />, path: '/knowledge' },
  audit_logs: { label: '审计日志', icon: <FileSearchOutlined />, path: '/audit-logs' },
  permissions: { label: '权限管理', icon: <SafetyOutlined />, path: '/permissions' },
};

const MODULE_ORDER = [
  'dashboard',
  'market',
  'assets',
  'factors',
  'strategies',
  'portfolios',
  'risk',
  'ai',
  'knowledge',
  'audit_logs',
  'permissions',
];

export default function Sidebar() {
  const menus = useAuthStore((s) => s.menus);
  const navigate = useNavigate();
  const location = useLocation();

  const menuItems: MenuProps['items'] = useMemo(() => {
    if (menus.length === 0) {
      return MODULE_ORDER.map((key) => {
        const cfg = MODULE_CONFIG[key];
        return { key: cfg.path, icon: cfg.icon, label: cfg.label };
      });
    }
    return MODULE_ORDER.filter((key) => menus.some((m) => m.module === key)).map((key) => {
      const cfg = MODULE_CONFIG[key];
      return { key: cfg.path, icon: cfg.icon, label: cfg.label };
    });
  }, [menus]);

  const selectedKey = location.pathname;

  return (
    <Menu
      theme="dark"
      mode="inline"
      selectedKeys={[selectedKey]}
      items={menuItems}
      onClick={({ key }) => navigate(key)}
    />
  );
}
