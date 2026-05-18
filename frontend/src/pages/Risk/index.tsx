import React, { useEffect, useState } from 'react';
import { Card, Table, Tag, Button, Select, Row, Col, Statistic, Modal, Space, DatePicker, message, Tooltip } from 'antd';
import {
  AlertOutlined,
  WarningOutlined,
  SafetyCertificateOutlined,
  ThunderboltOutlined,
  ExperimentOutlined,
} from '@ant-design/icons';
import ReactECharts from 'echarts-for-react';
import type { ColumnsType } from 'antd/es/table';
import dayjs from 'dayjs';
import {
  portfolioApi,
  riskAlertApi,
  type PortfolioItem,
  type RiskMetricsData,
  type RiskAlertItem,
  type StressTestResult,
} from '../../services/risk';

echarts.use([LineChart, HeatmapChart, GridComponent, TooltipComponent, VisualMapComponent, LegendComponent, CanvasRenderer]);

const { RangePicker } = DatePicker;

const severityColorMap: Record<string, string> = {
  red: 'red',
  orange: 'orange',
  yellow: 'gold',
  green: 'green',
};

const severityIconMap: Record<string, React.ReactNode> = {
  red: <AlertOutlined style={{ color: '#ff4d4f' }} />,
  orange: <WarningOutlined style={{ color: '#fa8c16' }} />,
  yellow: <WarningOutlined style={{ color: '#fadb14' }} />,
  green: <SafetyCertificateOutlined style={{ color: '#52c41a' }} />,
};

const RiskDashboard: React.FC = () => {
  const [portfolios, setPortfolios] = useState<PortfolioItem[]>([]);
  const [selectedPortfolio, setSelectedPortfolio] = useState<string>('');
  const [riskMetrics, setRiskMetrics] = useState<RiskMetricsData[]>([]);
  const [alerts, setAlerts] = useState<RiskAlertItem[]>([]);
  const [alertTotal, setAlertTotal] = useState(0);
  const [stressModalVisible, setStressModalVisible] = useState(false);
  const [stressResult, setStressResult] = useState<StressTestResult | null>(null);
  const [stressLoading, setStressLoading] = useState(false);
  const [selectedScenario, setSelectedScenario] = useState<string>('2008_financial_crisis');

  useEffect(() => {
    portfolioApi.list().then(data => {
      setPortfolios(data);
      if (data.length > 0) {
        setSelectedPortfolio(data[0].portfolio_id);
      }
    });
    riskAlertApi.list({ status: 'open' }).then(data => {
      setAlerts(data.alerts);
      setAlertTotal(data.total);
    });
  }, []);

  useEffect(() => {
    if (!selectedPortfolio) return;
    portfolioApi.getRiskMetrics(selectedPortfolio).then(data => {
      setRiskMetrics(data.metrics);
    });
  }, [selectedPortfolio]);

  const handleStressTest = async () => {
    if (!selectedPortfolio) return;
    setStressLoading(true);
    try {
      const result = await portfolioApi.runStressTest(selectedPortfolio, {
        scenario_type: selectedScenario,
      });
      setStressResult(result);
      setStressModalVisible(true);
    } catch {
      message.error('压力测试执行失败');
    } finally {
      setStressLoading(false);
    }
  };

  const handleResolveAlert = async (alertId: string) => {
    try {
      await riskAlertApi.resolve(alertId, { status: 'resolved' });
      message.success('预警已处理');
      riskAlertApi.list({ status: 'open' }).then(data => {
        setAlerts(data.alerts);
        setAlertTotal(data.total);
      });
    } catch {
      message.error('处理预警失败');
    }
  };

  // Latest metrics
  const latestMetrics = riskMetrics.length > 0 ? riskMetrics[0] : null;

  // Risk trend chart option
  const riskTrendOption = riskMetrics.length > 0
    ? {
        tooltip: { trigger: 'axis' as const },
        legend: { data: ['波动率', 'VaR(95%)', '最大回撤'] },
        grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
        xAxis: { type: 'category' as const, data: riskMetrics.map(m => m.metric_date).reverse() },
        yAxis: { type: 'value' as const, axisLabel: { formatter: (v: number) => `${(v * 100).toFixed(1)}%` } },
        series: [
          {
            name: '波动率',
            type: 'line',
            data: riskMetrics.map(m => m.volatility).reverse(),
            smooth: true,
          },
          {
            name: 'VaR(95%)',
            type: 'line',
            data: riskMetrics.map(m => m.var_95).reverse(),
            smooth: true,
          },
          {
            name: '最大回撤',
            type: 'line',
            data: riskMetrics.map(m => m.max_drawdown).reverse(),
            smooth: true,
          },
        ],
      }
    : undefined;

  // Alert table columns
  const alertColumns: ColumnsType<RiskAlertItem> = [
    {
      title: '严重程度',
      dataIndex: 'severity',
      key: 'severity',
      width: 100,
      render: (s: string) => (
        <Tag color={severityColorMap[s]} icon={severityIconMap[s]}>{s.toUpperCase()}</Tag>
      ),
    },
    { title: '类型', dataIndex: 'alert_type', key: 'alert_type', width: 140 },
    { title: '标题', dataIndex: 'title', key: 'title' },
    { title: '组合', dataIndex: 'portfolio_name', key: 'portfolio_name', width: 140 },
    {
      title: '当前值',
      dataIndex: 'metric_value',
      key: 'metric_value',
      width: 100,
      render: (v: number) => v != null ? `${(v * 100).toFixed(2)}%` : '-',
    },
    { title: '时间', dataIndex: 'created_at', key: 'created_at', width: 160 },
    {
      title: '操作',
      key: 'action',
      width: 100,
      render: (_: unknown, record: RiskAlertItem) => (
        <Button size="small" type="link" onClick={() => handleResolveAlert(record.alert_id)}>
          处理
        </Button>
      ),
    },
  ];

  return (
    <div style={{ padding: 24 }}>
      <h2 style={{ marginBottom: 24 }}>
        <SafetyCertificateOutlined /> 风险仪表盘
      </h2>

      {/* Portfolio selector */}
      <Row gutter={16} style={{ marginBottom: 24 }}>
        <Col>
          <Select
            style={{ width: 300 }}
            placeholder="选择组合"
            value={selectedPortfolio || undefined}
            onChange={setSelectedPortfolio}
            options={portfolios.map(p => ({ label: p.portfolio_name, value: p.portfolio_id }))}
          />
        </Col>
        <Col>
          <Button icon={<ThunderboltOutlined />} onClick={handleStressTest} loading={stressLoading}>
            压力测试
          </Button>
        </Col>
        <Col>
          <Button icon={<ExperimentOutlined />} onClick={() => {
            if (selectedPortfolio) {
              portfolioApi.computeRisk(selectedPortfolio, dayjs().format('YYYY-MM-DD')).then(() => {
                message.success('风险指标已重新计算');
                portfolioApi.getRiskMetrics(selectedPortfolio).then(data => setRiskMetrics(data.metrics));
              });
            }
          }}>
            重新计算风险
          </Button>
        </Col>
      </Row>

      {/* Risk metrics cards */}
      <Row gutter={16} style={{ marginBottom: 24 }}>
        <Col span={4}>
          <Card size="small">
            <Statistic
              title="年化波动率"
              value={latestMetrics?.volatility ? (latestMetrics.volatility * 100).toFixed(1) : '-'}
              suffix="%"
              valueStyle={{ color: latestMetrics?.volatility && latestMetrics.volatility > 0.22 ? '#fa8c16' : undefined }}
            />
          </Card>
        </Col>
        <Col span={4}>
          <Card size="small">
            <Statistic
              title="最大回撤"
              value={latestMetrics?.max_drawdown ? (latestMetrics.max_drawdown * 100).toFixed(1) : '-'}
              suffix="%"
              valueStyle={{ color: latestMetrics?.max_drawdown && latestMetrics.max_drawdown < -0.12 ? '#ff4d4f' : undefined }}
            />
          </Card>
        </Col>
        <Col span={4}>
          <Card size="small">
            <Statistic
              title="VaR (95%)"
              value={latestMetrics?.var_95 ? (latestMetrics.var_95 * 100).toFixed(2) : '-'}
              suffix="%"
              valueStyle={{ color: latestMetrics?.var_95 && latestMetrics.var_95 < -0.03 ? '#ff4d4f' : undefined }}
            />
          </Card>
        </Col>
        <Col span={4}>
          <Card size="small">
            <Statistic
              title="CVaR (95%)"
              value={latestMetrics?.cvar_95 ? (latestMetrics.cvar_95 * 100).toFixed(2) : '-'}
              suffix="%"
            />
          </Card>
        </Col>
        <Col span={4}>
          <Card size="small">
            <Statistic
              title="Sharpe"
              value={latestMetrics?.sharpe?.toFixed(2) ?? '-'}
              valueStyle={{ color: latestMetrics?.sharpe && latestMetrics.sharpe > 1 ? '#52c41a' : undefined }}
            />
          </Card>
        </Col>
        <Col span={4}>
          <Card size="small">
            <Statistic
              title="集中度 (HHI)"
              value={latestMetrics?.concentration?.toFixed(3) ?? '-'}
            />
          </Card>
        </Col>
      </Row>

      {/* Risk trend chart */}
      <Card title="风险指标趋势" style={{ marginBottom: 24 }}>
        {riskTrendOption ? (
          <ReactECharts option={riskTrendOption} style={{ height: 300 }} />
        ) : (
          <div style={{ textAlign: 'center', padding: 40, color: '#999' }}>暂无风险指标数据</div>
        )}
      </Card>

      {/* Risk alerts */}
      <Card
        title={
          <span>
            <AlertOutlined /> 风险预警
            <Tag color="red" style={{ marginLeft: 8 }}>{alertTotal} 条未处理</Tag>
          </span>
        }
      >
        <Table
          columns={alertColumns}
          dataSource={alerts}
          rowKey="alert_id"
          size="small"
          pagination={{ pageSize: 10 }}
        />
      </Card>

      {/* Stress test modal */}
      <Modal
        title="压力测试结果"
        open={stressModalVisible}
        onCancel={() => setStressModalVisible(false)}
        footer={null}
        width={600}
      >
        {stressResult && (
          <div>
            <p><strong>场景：</strong>{stressResult.description || stressResult.scenario}</p>
            {stressResult.equity_shock_per_day && (
              <p><strong>每日冲击：</strong>{(stressResult.equity_shock_per_day * 100).toFixed(1)}%</p>
            )}
            {stressResult.duration_days && (
              <p><strong>持续天数：</strong>{stressResult.duration_days} 天</p>
            )}
            <Statistic
              title="组合预估影响"
              value={(stressResult.portfolio_impact * 100).toFixed(2)}
              suffix="%"
              valueStyle={{ color: stressResult.portfolio_impact < 0 ? '#ff4d4f' : '#52c41a', fontSize: 28 }}
            />
          </div>
        )}
      </Modal>
    </div>
  );
};

export default RiskDashboard;
