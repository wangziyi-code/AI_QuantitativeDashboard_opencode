import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Card, Row, Col, Statistic, Table, Tag, Select, DatePicker, Skeleton, Button, Result, message, Spin } from 'antd';
import { ArrowLeftOutlined } from '@ant-design/icons';
import ReactECharts from 'echarts-for-react';
import dayjs from 'dayjs';
import { getBacktestResult, getBacktestNav, getBacktestPositions } from '@/services/strategies';

function fmt(v: number | null | undefined, decimals = 2, pct = false): string {
  if (v == null) return '-';
  const val = pct ? v * 100 : v;
  return val.toFixed(decimals) + (pct ? '%' : '');
}

export default function BacktestDetail() {
  const { backtestId } = useParams<{ backtestId: string }>();
  const navigate = useNavigate();
  const [result, setResult] = useState<any>(null);
  const [navData, setNavData] = useState<any[]>([]);
  const [positions, setPositions] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedDate, setSelectedDate] = useState<string | null>(null);

  useEffect(() => {
    if (!backtestId) return;
    setLoading(true);
    Promise.all([
      getBacktestResult(backtestId).catch(() => null),
      getBacktestNav(backtestId).catch(() => ({ data: [] })),
      getBacktestPositions(backtestId).catch(() => ({ data: [] })),
    ]).then(([res, navRes, posRes]: any[]) => {
      if (res?.data) setResult(res.data);
      const nav = navRes?.data ?? [];
      setNavData(nav);
      setPositions(posRes?.data ?? []);
      if (nav.length > 0) {
        setSelectedDate(nav[nav.length - 1].trade_date);
      }
    }).finally(() => setLoading(false));
  }, [backtestId]);

  if (loading) return <Skeleton active paragraph={{ rows: 8 }} />;

  if (!result) return <Result status="404" title="回测未找到" extra={<Button onClick={() => navigate('/strategies')}>返回策略列表</Button>} />;

  const m = result.metrics || {};
  const status = result.status;

  // Filter positions for selected date
  const datePositions = selectedDate
    ? positions.filter((p: any) => p.trade_date === selectedDate)
    : positions;

  // Unique dates for position date selector
  const positionDates = [...new Set(positions.map((p: any) => p.trade_date))].sort();

  // ── NAV chart option ──
  const navChartOption = navData.length > 0 ? {
    tooltip: { trigger: 'axis', axisPointer: { type: 'cross' } },
    legend: { data: ['策略净值', '基准净值'], top: 0 },
    grid: { left: 60, right: 30, top: 40, bottom: 60 },
    xAxis: {
      type: 'category',
      data: navData.map((n: any) => n.trade_date),
      axisLabel: { rotate: 45, fontSize: 10 },
    },
    yAxis: { type: 'value', scale: true },
    dataZoom: [
      { type: 'slider', bottom: 10 },
      { type: 'inside' },
    ],
    series: [
      {
        name: '策略净值',
        type: 'line',
        data: navData.map((n: any) => n.nav),
        smooth: true,
        showSymbol: false,
        lineStyle: { width: 2, color: '#1890ff' },
      },
      {
        name: '基准净值',
        type: 'line',
        data: navData.map((n: any) => n.benchmark_nav),
        smooth: true,
        showSymbol: false,
        lineStyle: { width: 1, color: '#999', type: 'dashed' },
      },
    ],
  } : {};

  // ── Drawdown chart option ──
  const drawdownChartOption = navData.length > 0 ? {
    tooltip: { trigger: 'axis' },
    grid: { left: 60, right: 30, top: 20, bottom: 60 },
    xAxis: {
      type: 'category',
      data: navData.map((n: any) => n.trade_date),
      axisLabel: { rotate: 45, fontSize: 10 },
    },
    yAxis: { type: 'value', scale: true, axisLabel: { formatter: (v: number) => (v * 100).toFixed(1) + '%' } },
    dataZoom: [
      { type: 'slider', bottom: 10 },
      { type: 'inside' },
    ],
    series: [{
      type: 'line',
      data: navData.map((n: any) => n.drawdown),
      areaStyle: { color: 'rgba(255,77,79,0.3)' },
      lineStyle: { color: '#ff4d4f', width: 1 },
      showSymbol: false,
    }],
  } : {};

  const positionColumns = [
    { title: '资产代码', dataIndex: 'symbol', width: 100 },
    { title: '资产名称', dataIndex: 'asset_name', width: 120 },
    {
      title: '权重',
      dataIndex: 'weight',
      width: 100,
      render: (v: number) => v != null ? (v * 100).toFixed(2) + '%' : '-',
    },
    { title: '数量', dataIndex: 'quantity', width: 100, render: (v: number) => v != null ? v.toFixed(0) : '-' },
    {
      title: '市值',
      dataIndex: 'market_value',
      width: 120,
      render: (v: number) => v != null ? (v / 10000).toFixed(2) + '万' : '-',
    },
  ];

  return (
    <div>
      <Button icon={<ArrowLeftOutlined />} style={{ marginBottom: 16 }} onClick={() => navigate('/strategies')}>
        返回策略列表
      </Button>

      {/* Status banner */}
      {status === 'queued' || status === 'running' ? (
        <Card><Spin tip={`回测${status === 'queued' ? '排队中' : '运行中'}...`} size="large" /></Card>
      ) : status === 'failed' ? (
        <Result status="error" title="回测失败" subTitle={result.error_message || '未知错误'} />
      ) : null}

      {/* Metrics overview */}
      {status === 'completed' && (
        <>
          <Card style={{ marginBottom: 16 }}>
            <Row gutter={16}>
              <Col span={4}><Statistic title="年化收益" value={(m.annual_return ?? 0) * 100} precision={2} suffix="%" valueStyle={{ color: (m.annual_return ?? 0) > 0 ? '#cf1322' : '#3f8600' }} /></Col>
              <Col span={4}><Statistic title="累计收益" value={(m.cumulative_return ?? 0) * 100} precision={2} suffix="%" valueStyle={{ color: (m.cumulative_return ?? 0) > 0 ? '#cf1322' : '#3f8600' }} /></Col>
              <Col span={3}><Statistic title="最大回撤" value={(m.max_drawdown ?? 0) * 100} precision={2} suffix="%" valueStyle={{ color: '#cf1322' }} /></Col>
              <Col span={3}><Statistic title="Sharpe" value={m.sharpe} precision={2} /></Col>
              <Col span={3}><Statistic title="Sortino" value={m.sortino} precision={2} /></Col>
              <Col span={3}><Statistic title="波动率" value={(m.volatility ?? 0) * 100} precision={2} suffix="%" /></Col>
              <Col span={4}><Statistic title="胜率" value={(m.win_rate ?? 0) * 100} precision={1} suffix="%" /></Col>
            </Row>
            <Row gutter={16} style={{ marginTop: 12 }}>
              <Col span={4}><Statistic title="VaR 95%" value={(m.var_95 ?? 0) * 100} precision={2} suffix="%" /></Col>
              <Col span={4}><Statistic title="CVaR 95%" value={(m.cvar_95 ?? 0) * 100} precision={2} suffix="%" /></Col>
              <Col span={4}><Statistic title="换手率" value={m.turnover} precision={2} /></Col>
              <Col span={4}><Statistic title="初始资金" value={result.initial_capital / 10000} precision={0} suffix="万" /></Col>
              <Col span={8}>
                <Statistic title="回测区间" value={`${result.start_date} ~ ${result.end_date}`} valueStyle={{ fontSize: 16 }} />
              </Col>
            </Row>
          </Card>

          {/* NAV chart */}
          <Card title="净值曲线" style={{ marginBottom: 16 }}>
            {navData.length > 0 ? (
              <ReactECharts option={navChartOption} style={{ height: 400, width: '100%' }} notMerge />
            ) : <div style={{ textAlign: 'center', padding: 40, color: '#999' }}>暂无净值数据</div>}
          </Card>

          {/* Drawdown chart */}
          <Card title="回撤曲线" style={{ marginBottom: 16 }}>
            {navData.length > 0 ? (
              <ReactECharts option={drawdownChartOption} style={{ height: 250, width: '100%' }} notMerge />
            ) : <div style={{ textAlign: 'center', padding: 40, color: '#999' }}>暂无回撤数据</div>}
          </Card>

          {/* Positions */}
          <Card
            title="持仓明细"
            extra={
              positionDates.length > 0 ? (
                <Select
                  style={{ width: 160 }}
                  value={selectedDate}
                  onChange={setSelectedDate}
                  options={positionDates.map((d) => ({ label: d, value: d }))}
                />
              ) : null
            }
          >
            <Table
              rowKey={(r: any) => `${r.trade_date}-${r.asset_id}`}
              columns={positionColumns}
              dataSource={datePositions}
              pagination={{ pageSize: 20, showTotal: (t) => `共 ${t} 条` }}
              size="small"
            />
          </Card>
        </>
      )}
    </div>
  );
}
