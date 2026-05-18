import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { ConfigProvider } from 'antd';
import zhCN from 'antd/locale/zh_CN';
import Login from '@/pages/Login';
import Dashboard from '@/pages/Dashboard';
import AssetList from '@/pages/Assets';
import AssetDetail from '@/pages/Assets/Detail';
import FactorList from '@/pages/Factors';
import StrategyList from '@/pages/Strategies';
import StrategyDetail from '@/pages/Strategies/Detail';
import BacktestDetail from '@/pages/Backtests/Detail';
import RiskDashboard from '@/pages/Risk';
import AIWorkbench from '@/pages/AIWorkbench';
import KnowledgePage from '@/pages/Knowledge';
import AuditLogsPage from '@/pages/AuditLogs';
import AppLayout from '@/components/Layout/AppLayout';
import { getToken } from '@/utils/token';

function AuthRoute({ children }: { children: React.ReactNode }) {
  const token = getToken();
  if (!token) {
    return <Navigate to="/login" replace />;
  }
  return <>{children}</>;
}

export default function App() {
  return (
    <ConfigProvider locale={zhCN}>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route
            path="/"
            element={
              <AuthRoute>
                <AppLayout />
              </AuthRoute>
            }
          >
            <Route index element={<Navigate to="/dashboard" replace />} />
            <Route path="dashboard" element={<Dashboard />} />
            <Route path="assets" element={<AssetList />} />
            <Route path="assets/:assetId" element={<AssetDetail />} />
            <Route path="factors" element={<FactorList />} />
            <Route path="strategies" element={<StrategyList />} />
            <Route path="strategies/create" element={<StrategyDetail />} />
            <Route path="strategies/:strategyId" element={<StrategyDetail />} />
            <Route path="backtests/:backtestId" element={<BacktestDetail />} />
            <Route path="risk" element={<RiskDashboard />} />
            <Route path="ai" element={<AIWorkbench />} />
            <Route path="knowledge" element={<KnowledgePage />} />
            <Route path="audit-logs" element={<AuditLogsPage />} />
          </Route>
          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </BrowserRouter>
    </ConfigProvider>
  );
}
