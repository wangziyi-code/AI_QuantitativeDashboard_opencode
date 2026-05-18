import { Result, Button } from 'antd';
import useAuthStore from '@/store/authStore';

interface PermissionGuardProps {
  module: string;
  children: React.ReactNode;
}

export default function PermissionGuard({ module, children }: PermissionGuardProps) {
  const menus = useAuthStore((s) => s.menus);

  if (menus.length === 0) {
    return <>{children}</>;
  }

  const hasPermission = menus.some((m) => m.module === module);

  if (!hasPermission) {
    return (
      <Result
        status="403"
        title="403"
        subTitle="抱歉，您没有权限访问此页面"
        extra={
          <Button type="primary" href="/dashboard">
            返回首页
          </Button>
        }
      />
    );
  }

  return <>{children}</>;
}
