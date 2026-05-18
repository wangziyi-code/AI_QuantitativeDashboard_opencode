import { useState, useEffect, useCallback } from 'react';
import { Table, Tag, Button, Select, DatePicker, Modal, message, Space, Tooltip, Descriptions } from 'antd';
import { CalculatorOutlined, EyeOutlined, InfoCircleOutlined } from '@ant-design/icons';
import dayjs from 'dayjs';
import { getFactorList, triggerFactorCalculation, getFactorAnalysis } from '@/services/factors';

interface FactorRow {
  factor_id: string;
  factor_code: string;
  factor_name: string;
  factor_type: string;
  direction: number;
  description: string | null;
  is_active: boolean;
}

interface AnalysisRow {
  asset_id: string;
  symbol: string;
  asset_name: string;
  factor_code: string;
  factor_name: string;
  raw_value: number | null;
  standardized_value: number | null;
  percentile: number | null;
  trade_date: string;
}

const FACTOR_TYPE_LABELS: Record<string, string> = {
  valuation: '估值',
  quality: '质量',
  growth: '成长',
  momentum: '动量',
  risk: '风险',
  liquidity: '流动性',
};

const FACTOR_TYPE_COLORS: Record<string, string> = {
  valuation: 'blue',
  quality: 'green',
  growth: 'orange',
  momentum: 'purple',
  risk: 'red',
  liquidity: 'cyan',
};

export default function FactorList() {
  const [data, setData] = useState<FactorRow[]>([]);
  const [loading, setLoading] = useState(false);
  const [factorType, setFactorType] = useState<string | undefined>(undefined);
  const [calcModalOpen, setCalcModalOpen] = useState(false);
  const [calcDate, setCalcDate] = useState<dayjs.Dayjs>(dayjs());
  const [calcLoading, setCalcLoading] = useState(false);
  const [analysisModalOpen, setAnalysisModalOpen] = useState(false);
  const [analysisData, setAnalysisData] = useState<AnalysisRow[]>([]);
  const [analysisTotal, setAnalysisTotal] = useState(0);
  const [analysisPage, setAnalysisPage] = useState(1);
  const [analysisLoading, setAnalysisLoading] = useState(false);
  const [selectedFactor, setSelectedFactor] = useState<FactorRow | null>(null);
  const [analysisDate, setAnalysisDate] = useState<dayjs.Dayjs>(dayjs());

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const res: any = await getFactorList({
        factor_type: factorType,
        active_only: true,
      });
      setData(res.data ?? []);
    } catch {
      message.error('获取因子列表失败');
    } finally {
      setLoading(false);
    }
  }, [factorType]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const handleCalculate = async () => {
    setCalcLoading(true);
    try {
      const res: any = await triggerFactorCalculation({
        trade_date: calcDate.format('YYYY-MM-DD'),
      });
      message.success(`因子计算已提交，任务ID: ${res.data?.task_id}`);
      setCalcModalOpen(false);
    } catch {
      message.error('触发因子计算失败');
    } finally {
      setCalcLoading(false);
    }
  };

  const handleViewAnalysis = async (factor: FactorRow) => {
    setSelectedFactor(factor);
    setAnalysisPage(1);
    setAnalysisModalOpen(true);
    fetchAnalysisData(factor, 1, analysisDate);
  };

  const fetchAnalysisData = async (factor: FactorRow, page: number, tradeDate: dayjs.Dayjs) => {
    setAnalysisLoading(true);
    try {
      const res: any = await getFactorAnalysis(factor.factor_id, {
        trade_date: tradeDate.format('YYYY-MM-DD'),
        page,
        page_size: 20,
      });
      setAnalysisData(res.data?.items ?? []);
      setAnalysisTotal(res.data?.total ?? 0);
    } catch {
      message.error('获取因子分析数据失败');
    } finally {
      setAnalysisLoading(false);
    }
  };

  const columns = [
    {
      title: '因子代码',
      dataIndex: 'factor_code',
      width: 160,
      render: (v: string) => <code style={{ fontSize: 13 }}>{v}</code>,
    },
    {
      title: '因子名称',
      dataIndex: 'factor_name',
      width: 140,
    },
    {
      title: '类别',
      dataIndex: 'factor_type',
      width: 100,
      render: (v: string) => (
        <Tag color={FACTOR_TYPE_COLORS[v] || 'default'}>
          {FACTOR_TYPE_LABELS[v] || v}
        </Tag>
      ),
    },
    {
      title: '方向',
      dataIndex: 'direction',
      width: 80,
      render: (v: number) => (
        <Tag color={v === 1 ? 'green' : 'red'}>
          {v === 1 ? '正向 ↑' : '反向 ↓'}
        </Tag>
      ),
    },
    {
      title: '说明',
      dataIndex: 'description',
      ellipsis: true,
      render: (v: string | null) => v || '-',
    },
    {
      title: '操作',
      width: 120,
      render: (_: unknown, record: FactorRow) => (
        <Tooltip title="查看分析结果">
          <Button
            type="link"
            size="small"
            icon={<EyeOutlined />}
            onClick={() => handleViewAnalysis(record)}
          >
            分析
          </Button>
        </Tooltip>
      ),
    },
  ];

  const analysisColumns = [
    { title: '资产代码', dataIndex: 'symbol', width: 100 },
    { title: '资产名称', dataIndex: 'asset_name', width: 120 },
    {
      title: '原始值',
      dataIndex: 'raw_value',
      width: 100,
      render: (v: number | null) => v != null ? v.toFixed(4) : '-',
    },
    {
      title: '标准化值',
      dataIndex: 'standardized_value',
      width: 100,
      render: (v: number | null) => {
        if (v == null) return '-';
        const color = v > 0 ? '#cf1322' : v < 0 ? '#3f8600' : '#999';
        return <span style={{ color }}>{v.toFixed(2)}</span>;
      },
    },
    {
      title: '百分位',
      dataIndex: 'percentile',
      width: 100,
      render: (v: number | null) => v != null ? v.toFixed(1) : '-',
    },
  ];

  return (
    <div>
      <Space wrap style={{ marginBottom: 16 }} size="middle">
        <Select
          placeholder="因子类别"
          allowClear
          style={{ width: 140 }}
          value={factorType}
          onChange={(v) => setFactorType(v)}
          options={Object.entries(FACTOR_TYPE_LABELS).map(([value, label]) => ({
            value,
            label,
          }))}
        />
        <Button
          type="primary"
          icon={<CalculatorOutlined />}
          onClick={() => setCalcModalOpen(true)}
        >
          触发因子计算
        </Button>
        <span style={{ color: '#999', fontSize: 12 }}>
          当前共 {data.length} 个活跃因子
        </span>
      </Space>

      <Table<FactorRow>
        rowKey="factor_id"
        columns={columns}
        dataSource={data}
        loading={loading}
        pagination={false}
        scroll={{ x: 800 }}
        size="middle"
      />

      {/* 因子计算弹窗 */}
      <Modal
        title="触发因子计算"
        open={calcModalOpen}
        onOk={handleCalculate}
        onCancel={() => setCalcModalOpen(false)}
        confirmLoading={calcLoading}
        okText="提交计算"
      >
        <Descriptions column={1} size="small" style={{ marginBottom: 16 }}>
          <Descriptions.Item label="说明">
            将对全部活跃资产批量计算因子值，计算结果写入数据库。计算为异步任务，提交后可在后台执行。
          </Descriptions.Item>
        </Descriptions>
        <div style={{ marginBottom: 8 }}>选择计算日期：</div>
        <DatePicker
          value={calcDate}
          onChange={(v) => v && setCalcDate(v)}
          style={{ width: '100%' }}
        />
      </Modal>

      {/* 因子分析弹窗 */}
      <Modal
        title={selectedFactor ? `因子分析 - ${selectedFactor.factor_name} (${selectedFactor.factor_code})` : '因子分析'}
        open={analysisModalOpen}
        onCancel={() => setAnalysisModalOpen(false)}
        footer={null}
        width={800}
      >
        <Space style={{ marginBottom: 12 }}>
          <span>分析日期：</span>
          <DatePicker
            value={analysisDate}
            onChange={(v) => {
              if (v && selectedFactor) {
                setAnalysisDate(v);
                setAnalysisPage(1);
                fetchAnalysisData(selectedFactor, 1, v);
              }
            }}
          />
        </Space>
        <Table<AnalysisRow>
          rowKey="asset_id"
          columns={analysisColumns}
          dataSource={analysisData}
          loading={analysisLoading}
          pagination={{
            current: analysisPage,
            pageSize: 20,
            total: analysisTotal,
            showTotal: (t) => `共 ${t} 条`,
            onChange: (p) => {
              setAnalysisPage(p);
              if (selectedFactor) fetchAnalysisData(selectedFactor, p, analysisDate);
            },
          }}
          size="small"
        />
      </Modal>
    </div>
  );
}
