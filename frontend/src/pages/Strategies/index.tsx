import { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { Table, Tag, Button, Space, Select, message, Popconfirm, Modal, Form, Input, InputNumber, Card, Row, Col, Empty } from 'antd';
import { PlusOutlined, DeleteOutlined, PlayCircleOutlined, EyeOutlined } from '@ant-design/icons';
import { getStrategies, deleteStrategy } from '@/services/strategies';

interface StrategyRow {
  strategy_id: string;
  strategy_name: string;
  strategy_type: string;
  description: string | null;
  universe: string | null;
  status: string;
  owner_name: string | null;
  config_json: { factors?: { factor_code: string; weight: number }[]; top_n?: number; rebalance_frequency?: string } | null;
  created_at: string;
  updated_at: string;
}

const STATUS_COLORS: Record<string, string> = {
  draft: 'default',
  backtested: 'blue',
  approved: 'green',
  live: 'gold',
  disabled: 'red',
};

const STATUS_LABELS: Record<string, string> = {
  draft: '草稿',
  backtested: '已回测',
  approved: '已审批',
  live: '运行中',
  disabled: '已停用',
};

export default function StrategyList() {
  const navigate = useNavigate();
  const [data, setData] = useState<StrategyRow[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [statusFilter, setStatusFilter] = useState<string | undefined>(undefined);

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const res: any = await getStrategies({
        status: statusFilter,
        page,
        page_size: pageSize,
      });
      setData(res.data?.items ?? []);
      setTotal(res.data?.total ?? 0);
    } catch {
      message.error('获取策略列表失败');
    } finally {
      setLoading(false);
    }
  }, [statusFilter, page, pageSize]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const handleDelete = async (strategyId: string) => {
    try {
      await deleteStrategy(strategyId);
      message.success('策略已删除');
      fetchData();
    } catch {
      message.error('删除策略失败');
    }
  };

  const columns = [
    {
      title: '策略名称',
      dataIndex: 'strategy_name',
      width: 200,
      render: (v: string, record: StrategyRow) => (
        <Button type="link" size="small" onClick={() => navigate(`/strategies/${record.strategy_id}`)}>
          {v}
        </Button>
      ),
    },
    {
      title: '类型',
      dataIndex: 'strategy_type',
      width: 100,
      render: (v: string) => <Tag>{v === 'multi_factor' ? '多因子' : v}</Tag>,
    },
    {
      title: '投资域',
      dataIndex: 'universe',
      width: 100,
      render: (v: string | null) => v || '-',
    },
    {
      title: '因子数',
      width: 80,
      render: (_: unknown, record: StrategyRow) => record.config_json?.factors?.length ?? 0,
    },
    {
      title: 'Top N',
      width: 70,
      render: (_: unknown, record: StrategyRow) => record.config_json?.top_n ?? '-',
    },
    {
      title: '状态',
      dataIndex: 'status',
      width: 90,
      render: (v: string) => <Tag color={STATUS_COLORS[v] || 'default'}>{STATUS_LABELS[v] || v}</Tag>,
    },
    {
      title: '负责人',
      dataIndex: 'owner_name',
      width: 100,
      render: (v: string | null) => v || '-',
    },
    {
      title: '更新时间',
      dataIndex: 'updated_at',
      width: 160,
      render: (v: string) => v ? new Date(v).toLocaleString('zh-CN') : '-',
    },
    {
      title: '操作',
      width: 200,
      render: (_: unknown, record: StrategyRow) => (
        <Space size="small">
          <Button type="link" size="small" icon={<EyeOutlined />} onClick={() => navigate(`/strategies/${record.strategy_id}`)}>
            详情
          </Button>
          <Button
            type="link"
            size="small"
            icon={<PlayCircleOutlined />}
            onClick={() => navigate(`/strategies/${record.strategy_id}`, { state: { openBacktest: true } })}
          >
            回测
          </Button>
          <Popconfirm title="确定删除此策略？" onConfirm={() => handleDelete(record.strategy_id)} okText="确定" cancelText="取消">
            <Button type="link" size="small" danger icon={<DeleteOutlined />}>删除</Button>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  return (
    <div>
      <Space wrap style={{ marginBottom: 16 }} size="middle">
        <Select
          placeholder="策略状态"
          allowClear
          style={{ width: 120 }}
          value={statusFilter}
          onChange={(v) => { setStatusFilter(v); setPage(1); }}
          options={Object.entries(STATUS_LABELS).map(([value, label]) => ({ value, label }))}
        />
        <Button type="primary" icon={<PlusOutlined />} onClick={() => navigate('/strategies/create')}>
          创建策略
        </Button>
      </Space>

      <Table<StrategyRow>
        rowKey="strategy_id"
        columns={columns}
        dataSource={data}
        loading={loading}
        pagination={{
          current: page,
          pageSize,
          total,
          showSizeChanger: true,
          showTotal: (t) => `共 ${t} 条`,
          onChange: (p, ps) => { setPage(p); setPageSize(ps); },
        }}
        scroll={{ x: 1100 }}
        size="middle"
      />
    </div>
  );
}
