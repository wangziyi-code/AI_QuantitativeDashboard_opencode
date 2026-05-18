import { useState, useEffect } from 'react';
import { useParams, useNavigate, useLocation } from 'react-router-dom';
import { Card, Form, Input, Select, InputNumber, Button, Space, Table, Tag, Divider, message, Modal, DatePicker, Descriptions, Row, Col, Statistic, Progress, Empty } from 'antd';
import { ArrowLeftOutlined, PlusOutlined, PlayCircleOutlined } from '@ant-design/icons';
import dayjs from 'dayjs';
import { getStrategyDetail, updateStrategy, submitBacktest, getBacktestStatus, getBacktestResult } from '@/services/strategies';
import { getFactorList } from '@/services/factors';

const { TextArea } = Input;

interface FactorOption {
  factor_code: string;
  factor_name: string;
  factor_type: string;
  direction: number;
}

interface FactorWeightRow {
  key: string;
  factor_code: string;
  factor_name: string;
  weight: number;
  direction: number;
}

const REBALANCE_OPTIONS = [
  { label: '每日', value: 'daily' },
  { label: '每周', value: 'weekly' },
  { label: '每月', value: 'monthly' },
];

export default function StrategyDetail() {
  const { strategyId } = useParams<{ strategyId: string }>();
  const navigate = useNavigate();
  const location = useLocation();
  const isCreate = strategyId === 'create';

  const [strategy, setStrategy] = useState<any>(null);
  const [factors, setFactors] = useState<FactorOption[]>([]);
  const [factorWeights, setFactorWeights] = useState<FactorWeightRow[]>([]);
  const [loading, setLoading] = useState(!isCreate);
  const [backtestModalOpen, setBacktestModalOpen] = useState(location.state?.openBacktest || false);
  const [backtestLoading, setBacktestLoading] = useState(false);
  const [latestBacktest, setLatestBacktest] = useState<any>(null);

  // Form state
  const [formStrategyName, setFormStrategyName] = useState('');
  const [formDescription, setFormDescription] = useState('');
  const [formUniverse, setFormUniverse] = useState<string | undefined>(undefined);
  const [formTopN, setFormTopN] = useState(30);
  const [formRebalance, setFormRebalance] = useState('monthly');
  const [formStatus, setFormStatus] = useState<string>('draft');

  // Backtest form
  const [btStartDate, setBtStartDate] = useState<dayjs.Dayjs>(dayjs().subtract(3, 'year'));
  const [btEndDate, setBtEndDate] = useState<dayjs.Dayjs>(dayjs());
  const [btCapital, setBtCapital] = useState(10000000);
  const [btCost, setBtCost] = useState(0.001);
  const [btSlippage, setBtSlippage] = useState(0.0005);

  useEffect(() => {
    getFactorList({ active_only: true }).then((res: any) => {
      setFactors(res.data ?? []);
    }).catch(() => {});
  }, []);

  useEffect(() => {
    if (isCreate || !strategyId) return;
    setLoading(true);
    getStrategyDetail(strategyId).then((res: any) => {
      const d = res.data;
      setStrategy(d);
      setFormStrategyName(d.strategy_name);
      setFormDescription(d.description || '');
      setFormUniverse(d.universe);
      setFormTopN(d.config_json?.top_n ?? 30);
      setFormRebalance(d.config_json?.rebalance_frequency ?? 'monthly');
      setFormStatus(d.status);
      if (d.config_json?.factors) {
        setFactorWeights(
          d.config_json.factors.map((f: any, i: number) => {
            const factorDef = factors.length > 0
              ? factors.find((fd) => fd.factor_code === f.factor_code)
              : null;
            return {
              key: f.factor_code,
              factor_code: f.factor_code,
              factor_name: factorDef?.factor_name || f.factor_code,
              weight: f.weight,
              direction: factorDef?.direction ?? 1,
            };
          })
        );
      }
    }).catch(() => message.error('获取策略详情失败')).finally(() => setLoading(false));
  }, [strategyId, isCreate, factors.length]);

  const addFactor = () => {
    const usedCodes = new Set(factorWeights.map((f) => f.factor_code));
    const available = factors.filter((f) => !usedCodes.has(f.factor_code));
    if (available.length === 0) {
      message.warning('所有因子已添加');
      return;
    }
    const f = available[0];
    setFactorWeights([...factorWeights, {
      key: f.factor_code,
      factor_code: f.factor_code,
      factor_name: f.factor_name,
      weight: 0,
      direction: f.direction,
    }]);
  };

  const removeFactor = (factorCode: string) => {
    setFactorWeights(factorWeights.filter((f) => f.factor_code !== factorCode));
  };

  const updateWeight = (factorCode: string, weight: number | null) => {
    setFactorWeights(factorWeights.map((f) => f.factor_code === factorCode ? { ...f, weight: weight ?? 0 } : f));
  };

  const totalWeight = factorWeights.reduce((sum, f) => sum + f.weight, 0);
  const weightValid = Math.abs(totalWeight - 1.0) < 1e-6;

  const handleSave = async () => {
    if (!formStrategyName) { message.error('请输入策略名称'); return; }
    if (!weightValid) { message.error(`因子权重之和必须为1.0，当前为 ${totalWeight.toFixed(4)}`); return; }
    if (factorWeights.length === 0) { message.error('请至少添加一个因子'); return; }

    try {
      if (isCreate) {
        // TODO: call createStrategy
        message.success('策略创建成功');
        navigate('/strategies');
      } else if (strategyId) {
        await updateStrategy(strategyId, {
          strategy_name: formStrategyName,
          description: formDescription,
          universe: formUniverse,
          factors: factorWeights.map((f) => ({ factor_code: f.factor_code, weight: f.weight })),
          rebalance_frequency: formRebalance,
          top_n: formTopN,
        });
        message.success('策略已更新');
      }
    } catch {
      message.error('保存策略失败');
    }
  };

  const handleRunBacktest = async () => {
    if (!strategyId || strategyId === 'create') return;
    setBacktestLoading(true);
    try {
      const res: any = await submitBacktest({
        strategy_id: strategyId,
        start_date: btStartDate.format('YYYY-MM-DD'),
        end_date: btEndDate.format('YYYY-MM-DD'),
        initial_capital: btCapital,
        transaction_cost: btCost,
        slippage: btSlippage,
      });
      message.success(`回测已提交，ID: ${res.data?.backtest_id}`);
      setBacktestModalOpen(false);
      // Poll for completion
      const btId = res.data?.backtest_id;
      if (btId) {
        const poll = setInterval(async () => {
          const statusRes: any = await getBacktestStatus(btId);
          if (statusRes.data?.status === 'completed' || statusRes.data?.status === 'failed') {
            clearInterval(poll);
            if (statusRes.data.status === 'completed') {
              const resultRes: any = await getBacktestResult(btId);
              setLatestBacktest(resultRes.data);
              message.success('回测完成');
            } else {
              message.error(`回测失败: ${statusRes.data?.error_message || '未知错误'}`);
            }
          }
        }, 3000);
      }
    } catch {
      message.error('提交回测失败');
    } finally {
      setBacktestLoading(false);
    }
  };

  const factorColumns = [
    { title: '因子代码', dataIndex: 'factor_code', width: 140 },
    { title: '因子名称', dataIndex: 'factor_name', width: 120 },
    {
      title: '方向', dataIndex: 'direction', width: 80,
      render: (v: number) => <Tag color={v === 1 ? 'green' : 'red'}>{v === 1 ? '正向' : '反向'}</Tag>,
    },
    {
      title: '权重', dataIndex: 'weight', width: 150,
      render: (v: number, record: FactorWeightRow) => (
        <InputNumber
          min={-1} max={1} step={0.05} value={v}
          onChange={(val) => updateWeight(record.factor_code, val)}
          style={{ width: 100 }}
        />
      ),
    },
    {
      title: '', width: 60,
      render: (_: unknown, record: FactorWeightRow) => (
        <Button type="link" danger size="small" onClick={() => removeFactor(record.factor_code)}>移除</Button>
      ),
    },
  ];

  const metrics = latestBacktest?.metrics;

  return (
    <div>
      <Button icon={<ArrowLeftOutlined />} style={{ marginBottom: 16 }} onClick={() => navigate('/strategies')}>
        返回列表
      </Button>

      <Card title={isCreate ? '创建策略' : `策略: ${formStrategyName}`} style={{ marginBottom: 16 }}>
        <Row gutter={24}>
          <Col span={12}>
            <div style={{ marginBottom: 12 }}><label>策略名称</label></div>
            <Input value={formStrategyName} onChange={(e) => setFormStrategyName(e.target.value)} placeholder="输入策略名称" />
          </Col>
          <Col span={12}>
            <div style={{ marginBottom: 12 }}><label>投资域</label></div>
            <Select
              style={{ width: '100%' }}
              value={formUniverse}
              onChange={setFormUniverse}
              placeholder="选择投资域"
              allowClear
              options={[
                { label: '沪深300', value: 'CSI300' },
                { label: '中证500', value: 'CSI500' },
                { label: '中证1000', value: 'CSI1000' },
                { label: '全A股', value: 'ALL_A' },
              ]}
            />
          </Col>
        </Row>
        <Row gutter={24} style={{ marginTop: 12 }}>
          <Col span={12}>
            <div style={{ marginBottom: 12 }}><label>Top N 选股数量</label></div>
            <InputNumber min={1} max={500} value={formTopN} onChange={(v) => setFormTopN(v ?? 30)} style={{ width: '100%' }} />
          </Col>
          <Col span={12}>
            <div style={{ marginBottom: 12 }}><label>调仓频率</label></div>
            <Select style={{ width: '100%' }} value={formRebalance} onChange={setFormRebalance} options={REBALANCE_OPTIONS} />
          </Col>
        </Row>
        <div style={{ marginTop: 12 }}><label>描述</label></div>
        <TextArea rows={2} value={formDescription} onChange={(e) => setFormDescription(e.target.value)} placeholder="策略描述" style={{ marginTop: 4 }} />
      </Card>

      <Card
        title={
          <Space>
            <span>因子权重配置</span>
            <Tag color={weightValid ? 'green' : 'red'}>
              权重合计: {totalWeight.toFixed(4)} {weightValid ? '✓' : '✗ (须为1.0)'}
            </Tag>
          </Space>
        }
        extra={<Button icon={<PlusOutlined />} onClick={addFactor}>添加因子</Button>}
        style={{ marginBottom: 16 }}
      >
        <Table<FactorWeightRow>
          rowKey="factor_code"
          columns={factorColumns}
          dataSource={factorWeights}
          pagination={false}
          size="small"
        />
      </Card>

      <Space style={{ marginBottom: 16 }}>
        <Button type="primary" onClick={handleSave}>保存策略</Button>
        {!isCreate && (
          <Button icon={<PlayCircleOutlined />} onClick={() => setBacktestModalOpen(true)}>运行回测</Button>
        )}
      </Space>

      {/* Latest backtest result summary */}
      {latestBacktest && metrics && (
        <Card title="最近回测结果" style={{ marginTop: 16 }}>
          <Row gutter={16}>
            <Col span={4}><Statistic title="年化收益" value={(metrics.annual_return ?? 0) * 100} precision={2} suffix="%" valueStyle={{ color: (metrics.annual_return ?? 0) > 0 ? '#cf1322' : '#3f8600' }} /></Col>
            <Col span={4}><Statistic title="累计收益" value={(metrics.cumulative_return ?? 0) * 100} precision={2} suffix="%" /></Col>
            <Col span={4}><Statistic title="最大回撤" value={(metrics.max_drawdown ?? 0) * 100} precision={2} suffix="%" valueStyle={{ color: '#cf1322' }} /></Col>
            <Col span={3}><Statistic title="Sharpe" value={metrics.sharpe} precision={2} /></Col>
            <Col span={3}><Statistic title="波动率" value={(metrics.volatility ?? 0) * 100} precision={2} suffix="%" /></Col>
            <Col span={3}><Statistic title="胜率" value={(metrics.win_rate ?? 0) * 100} precision={1} suffix="%" /></Col>
            <Col span={3}><Statistic title="换手率" value={metrics.turnover} precision={2} /></Col>
          </Row>
          <div style={{ marginTop: 16, textAlign: 'center' }}>
            <Button type="link" onClick={() => navigate(`/backtests/${latestBacktest.backtest_id}`)}>
              查看完整回测报告 →
            </Button>
          </div>
        </Card>
      )}

      {/* Backtest modal */}
      <Modal
        title="运行回测"
        open={backtestModalOpen}
        onOk={handleRunBacktest}
        onCancel={() => setBacktestModalOpen(false)}
        confirmLoading={backtestLoading}
        okText="提交回测"
      >
        <Row gutter={16}>
          <Col span={12}>
            <div style={{ marginBottom: 8 }}>开始日期</div>
            <DatePicker value={btStartDate} onChange={(v) => v && setBtStartDate(v)} style={{ width: '100%' }} />
          </Col>
          <Col span={12}>
            <div style={{ marginBottom: 8 }}>结束日期</div>
            <DatePicker value={btEndDate} onChange={(v) => v && setBtEndDate(v)} style={{ width: '100%' }} />
          </Col>
        </Row>
        <Row gutter={16} style={{ marginTop: 12 }}>
          <Col span={8}>
            <div style={{ marginBottom: 8 }}>初始资金</div>
            <InputNumber min={1} value={btCapital} onChange={(v) => setBtCapital(v ?? 10000000)} style={{ width: '100%' }} />
          </Col>
          <Col span={8}>
            <div style={{ marginBottom: 8 }}>交易成本</div>
            <InputNumber min={0} max={0.01} step={0.0001} value={btCost} onChange={(v) => setBtCost(v ?? 0.001)} style={{ width: '100%' }} />
          </Col>
          <Col span={8}>
            <div style={{ marginBottom: 8 }}>滑点</div>
            <InputNumber min={0} max={0.01} step={0.0001} value={btSlippage} onChange={(v) => setBtSlippage(v ?? 0.0005)} style={{ width: '100%' }} />
          </Col>
        </Row>
      </Modal>
    </div>
  );
}
