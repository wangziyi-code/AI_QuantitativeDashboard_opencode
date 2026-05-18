import React, { useEffect, useState } from 'react';
import { Card, Table, Tag, Space, Select, DatePicker, Button, Input, Modal, Descriptions, message } from 'antd';
import {
  SearchOutlined, ReloadOutlined, SafetyOutlined, ExclamationCircleOutlined,
  InfoCircleOutlined, WarningOutlined,
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import dayjs from 'dayjs';
import { auditLogApi, type AuditLogItem } from '../../services/knowledge';

const { RangePicker } = DatePicker;

const riskLevelMap: Record<string, { color: string; icon: React.ReactNode; label: string }> = {
  low: { color: 'green', icon: <InfoCircleOutlined />, label: '低风险' },
  medium: { color: 'orange', icon: <WarningOutlined />, label: '中风险' },
  high: { color: 'red', icon: <ExclamationCircleOutlined />, label: '高风险' },
};

const actionTypeLabels: Record<string, string> = {
  login: '登录',
  logout: '登出',
  query_assets: '查询资产',
  query_positions: '查询持仓',
  view_backtest_result: '查看回测结果',
  run_backtest: '运行回测',
  create_strategy: '创建策略',
  delete_strategy: '删除策略',
  run_ai_agent: '调用AI Agent',
  upload_document: '上传文档',
  delete_document: '删除文档',
  update_document: '更新文档',
  knowledge_qa: '知识库问答',
  export_positions: '导出持仓',
  update_risk_thresholds: '更新风险阈值',
  modify_permissions: '修改权限',
  resolve_risk_alert: '处理风险预警',
  compute_risk: '计算风险指标',
};

export default function AuditLogsPage() {
  const [logs, setLogs] = useState<AuditLogItem[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [detailModal, setDetailModal] = useState<Record<string, unknown> | null>(null);

  // Filters
  const [actionType, setActionType] = useState<string | undefined>();
  const [riskLevel, setRiskLevel] = useState<string | undefined>();
  const [dateRange, setDateRange] = useState<[dayjs.Dayjs | null, dayjs.Dayjs | null] | null>(null);
  const [offset, setOffset] = useState(0);
  const pageSize = 20;

  useEffect(() => {
    loadLogs();
  }, [actionType, riskLevel, dateRange, offset]);

  const loadLogs = async () => {
    setLoading(true);
    try {
      const params: Record<string, unknown> = { offset, limit: pageSize };
      if (actionType) params.action_type = actionType;
      if (riskLevel) params.risk_level = riskLevel;
      if (dateRange && dateRange[0]) params.start_date = dateRange[0].format('YYYY-MM-DD');
      if (dateRange && dateRange[1]) params.end_date = dateRange[1].format('YYYY-MM-DD');

      const result = await auditLogApi.list(params as Parameters<typeof auditLogApi.list>[0]);
      setLogs(result.logs);
      setTotal(result.total);
    } catch {
      message.error('加载审计日志失败');
    } finally {
      setLoading(false);
    }
  };

  const handleViewDetail = async (logId: string) => {
    try {
      const detail = await auditLogApi.get(logId);
      setDetailModal(detail);
    } catch {
      message.error('加载详情失败');
    }
  };

  const columns: ColumnsType<AuditLogItem> = [
    {
      title: '时间',
      dataIndex: 'created_at',
      key: 'created_at',
      width: 170,
      render: (dt: string) => dt?.slice(0, 19).replace('T', ' '),
      sorter: (a, b) => a.created_at.localeCompare(b.created_at),
      defaultSortOrder: 'descend',
    },
    {
      title: '操作类型',
      dataIndex: 'action_type',
      key: 'action_type',
      width: 150,
      render: (type: string) => actionTypeLabels[type] || type,
      filters: Object.entries(actionTypeLabels).map(([value, text]) => ({ text, value })),
      onFilter: (value, record) => record.action_type === value,
    },
    {
      title: '对象类型',
      dataIndex: 'object_type',
      key: 'object_type',
      width: 120,
      render: (type: string | null) => type || '-',
    },
    {
      title: '对象ID',
      dataIndex: 'object_id',
      key: 'object_id',
      width: 120,
      ellipsis: true,
      render: (id: string | null) => id ? id.slice(0, 8) + '...' : '-',
    },
    {
      title: '角色',
      dataIndex: 'role_code',
      key: 'role_code',
      width: 100,
      render: (role: string | null) => role || '-',
    },
    {
      title: '风险等级',
      dataIndex: 'risk_level',
      key: 'risk_level',
      width: 100,
      render: (level: string) => {
        const cfg = riskLevelMap[level] || riskLevelMap.low;
        return <Tag color={cfg.color} icon={cfg.icon}>{cfg.label}</Tag>;
      },
    },
    {
      title: '状态',
      dataIndex: 'response_status',
      key: 'response_status',
      width: 80,
      render: (status: string) => (
        <Tag color={status === 'success' ? 'green' : 'red'}>
          {status === 'success' ? '成功' : '失败'}
        </Tag>
      ),
    },
    {
      title: 'IP',
      dataIndex: 'ip_address',
      key: 'ip_address',
      width: 130,
      render: (ip: string | null) => ip || '-',
    },
    {
      title: '操作',
      key: 'actions',
      width: 60,
      render: (_: unknown, record: AuditLogItem) => (
        <Button type="link" size="small" onClick={() => handleViewDetail(record.log_id)}>
          详情
        </Button>
      ),
    },
  ];

  // Risk level summary
  const highCount = logs.filter(l => l.risk_level === 'high').length;
  const mediumCount = logs.filter(l => l.risk_level === 'medium').length;

  return (
    <div style={{ padding: 0 }}>
      <Card>
        <Space style={{ marginBottom: 16 }} wrap>
          <Select
            placeholder="操作类型"
            value={actionType}
            onChange={setActionType}
            allowClear
            style={{ width: 150 }}
            options={Object.entries(actionTypeLabels).map(([value, label]) => ({ value, label }))}
          />
          <Select
            placeholder="风险等级"
            value={riskLevel}
            onChange={setRiskLevel}
            allowClear
            style={{ width: 120 }}
            options={[
              { label: '低风险', value: 'low' },
              { label: '中风险', value: 'medium' },
              { label: '高风险', value: 'high' },
            ]}
          />
          <RangePicker
            value={dateRange}
            onChange={(dates) => setDateRange(dates)}
            placeholder={['开始日期', '结束日期']}
          />
          <Button icon={<ReloadOutlined />} onClick={loadLogs}>刷新</Button>
          {highCount > 0 && <Tag color="red">{highCount} 条高风险操作</Tag>}
          {mediumCount > 0 && <Tag color="orange">{mediumCount} 条中风险操作</Tag>}
        </Space>

        <Table
          columns={columns}
          dataSource={logs}
          rowKey="log_id"
          loading={loading}
          pagination={{
            total,
            pageSize,
            current: Math.floor(offset / pageSize) + 1,
            onChange: (page) => setOffset((page - 1) * pageSize),
            showTotal: (t) => `共 ${t} 条记录`,
          }}
          size="small"
          scroll={{ x: 1100 }}
        />
      </Card>

      <Modal
        title="审计日志详情"
        open={!!detailModal}
        onCancel={() => setDetailModal(null)}
        footer={null}
        width={600}
      >
        {detailModal && (
          <Descriptions column={1} bordered size="small">
            {Object.entries(detailModal).map(([key, value]) => (
              <Descriptions.Item key={key} label={key}>
                {value === null || value === undefined
                  ? '-'
                  : typeof value === 'object'
                  ? JSON.stringify(value, null, 2)
                  : String(value)}
              </Descriptions.Item>
            ))}
          </Descriptions>
        )}
      </Modal>
    </div>
  );
}
