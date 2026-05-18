import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Row, Col, Card, Tag, Descriptions, DatePicker, Select, Tabs, Table, Skeleton, Button, Statistic, message, Result, Progress } from 'antd';
import { ArrowLeftOutlined, ArrowUpOutlined, ArrowDownOutlined } from '@ant-design/icons';
import dayjs from 'dayjs';
import ReactECharts from 'echarts-for-react';
import { getAssetDetail, getAssetPrices, getAssetFinancials } from '@/services/assets';
import { getAssetFactorScores } from '@/services/factors';
import KLineChart from '@/components/Charts/KLineChart';

const { RangePicker } = DatePicker;

interface AssetInfo {
  asset_id: string;
  symbol: string;
  name: string;
  asset_type: string;
  market: string;
  industry: string;
  status: string;
  listing_date: string;
  last_price: number;
  daily_return: number;
  market_cap: number;
  pe_ratio: number;
}

interface PriceRow {
  trade_date: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

interface FinancialRow {
  report_date: string;
  revenue: number;
  net_income: number;
  gross_margin: number;
  roe: number;
  operating_cash_flow: number;
}

interface FactorScoreItem {
  factor_code: string;
  factor_name: string;
  raw_value: number | null;
  standardized_value: number | null;
  percentile: number | null;
}

const ASSET_TYPE_COLORS: Record<string, string> = { stock: 'blue', ETF: 'green', bond: 'orange', commodity: 'purple' };
const MARKET_LABELS: Record<string, string> = { CN: 'A股', HK: '港股', US: '美股', EU: '欧股' };
const STATUS_COLORS: Record<string, string> = { active: 'green', suspended: 'orange', delisted: 'red' };
const STATUS_LABELS: Record<string, string> = { active: '交易中', suspended: '停牌', delisted: '已退市' };

function formatNum(v: number | null | undefined, decimals = 2): string {
  if (v == null) return '-';
  return v.toLocaleString('zh-CN', { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
}

function formatBigNum(v: number | null | undefined): string {
  if (v == null) return '-';
  if (Math.abs(v) >= 1e12) return (v / 1e12).toFixed(2) + '万亿';
  if (Math.abs(v) >= 1e8) return (v / 1e8).toFixed(2) + '亿';
  if (Math.abs(v) >= 1e4) return (v / 1e4).toFixed(2) + '万';
  return v.toFixed(2);
}

export default function AssetDetail() {
  const { assetId } = useParams<{ assetId: string }>();
  const navigate = useNavigate();
  const [asset, setAsset] = useState<AssetInfo | null>(null);
  const [prices, setPrices] = useState<PriceRow[]>([]);
  const [financials, setFinancials] = useState<FinancialRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [notFound, setNotFound] = useState(false);
  const [dateRange, setDateRange] = useState<[dayjs.Dayjs | null, dayjs.Dayjs | null]>([
    dayjs().subtract(1, 'year'),
    dayjs(),
  ]);
  const [frequency, setFrequency] = useState<string>('daily');
  const [pricesLoading, setPricesLoading] = useState(false);
  const [factorScores, setFactorScores] = useState<FactorScoreItem[]>([]);
  const [totalScore, setTotalScore] = useState<number | null>(null);
  const [factorLoading, setFactorLoading] = useState(false);

  useEffect(() => {
    if (!assetId) return;
    setLoading(true);
    setNotFound(false);
    Promise.all([
      getAssetDetail(assetId).catch(() => null),
      getAssetPrices(assetId, {
        start_date: dayjs().subtract(1, 'year').format('YYYY-MM-DD'),
        end_date: dayjs().format('YYYY-MM-DD'),
        frequency: 'daily',
      }).catch(() => ({ data: [] })),
      getAssetFinancials(assetId).catch(() => ({ data: [] })),
    ])
      .then(([detailRes, pricesRes, finRes]: any[]) => {
        if (!detailRes?.data) {
          setNotFound(true);
          return;
        }
        setAsset(detailRes.data);
        setPrices(pricesRes?.data ?? []);
        setFinancials(finRes?.data ?? []);
      })
      .finally(() => setLoading(false));
  }, [assetId]);

  useEffect(() => {
    if (!assetId) return;
    setFactorLoading(true);
    getAssetFactorScores(assetId)
      .then((res: any) => {
        setFactorScores(res.data?.factor_scores ?? []);
        setTotalScore(res.data?.total_score ?? null);
      })
      .catch(() => {
        setFactorScores([]);
        setTotalScore(null);
      })
      .finally(() => setFactorLoading(false));
  }, [assetId]);

  const fetchPrices = async () => {
    if (!assetId || !dateRange[0] || !dateRange[1]) return;
    setPricesLoading(true);
    try {
      const res: any = await getAssetPrices(assetId, {
        start_date: dateRange[0].format('YYYY-MM-DD'),
        end_date: dateRange[1].format('YYYY-MM-DD'),
        frequency,
      });
      setPrices(res?.data ?? []);
    } catch {
      message.error('获取行情数据失败');
    } finally {
      setPricesLoading(false);
    }
  };

  useEffect(() => {
    if (asset) fetchPrices();
  }, [dateRange, frequency]);

  if (loading) {
    return (
      <div>
        <Skeleton active paragraph={{ rows: 2 }} style={{ marginBottom: 16 }} />
        <Skeleton active paragraph={{ rows: 6 }} />
      </div>
    );
  }

  if (notFound) {
    return <Result status="404" title="资产未找到" subTitle="该资产不存在或已被删除" extra={<Button onClick={() => navigate('/assets')}>返回列表</Button>} />;
  }

  if (!asset) return null;

  const financialColumns = [
    { title: '报告期', dataIndex: 'report_date', width: 120 },
    { title: '营业收入', dataIndex: 'revenue', width: 140, render: (v: number) => formatBigNum(v) },
    { title: '净利润', dataIndex: 'net_income', width: 140, render: (v: number) => formatBigNum(v) },
    { title: '毛利率', dataIndex: 'gross_margin', width: 100, render: (v: number) => v != null ? (v * 100).toFixed(2) + '%' : '-' },
    { title: 'ROE', dataIndex: 'roe', width: 100, render: (v: number) => v != null ? (v * 100).toFixed(2) + '%' : '-' },
    { title: '经营现金流', dataIndex: 'operating_cash_flow', width: 140, render: (v: number) => formatBigNum(v) },
  ];

  return (
    <div>
      <Button icon={<ArrowLeftOutlined />} style={{ marginBottom: 16 }} onClick={() => navigate('/assets')}>
        返回列表
      </Button>

      <Row gutter={16} style={{ marginBottom: 16 }}>
        <Col span={14}>
          <Card>
            <div style={{ marginBottom: 12 }}>
              <span style={{ fontSize: 24, fontWeight: 700, marginRight: 12 }}>{asset.name}</span>
              <span style={{ fontSize: 16, color: '#999', marginRight: 12 }}>{asset.symbol}</span>
              <Tag color={ASSET_TYPE_COLORS[asset.asset_type] || 'default'}>{asset.asset_type}</Tag>
              <Tag>{MARKET_LABELS[asset.market] || asset.market}</Tag>
              {asset.industry && <Tag color="geekblue">{asset.industry}</Tag>}
            </div>
            <Descriptions column={2} size="small">
              <Descriptions.Item label="状态">
                <Tag color={STATUS_COLORS[asset.status] || 'default'}>{STATUS_LABELS[asset.status] || asset.status}</Tag>
              </Descriptions.Item>
              <Descriptions.Item label="上市日期">{asset.listing_date || '-'}</Descriptions.Item>
            </Descriptions>
          </Card>
        </Col>
        <Col span={10}>
          <Card>
            <Row gutter={16}>
              <Col span={12}>
                <Statistic
                  title="最新价"
                  value={asset.last_price}
                  precision={2}
                  suffix={asset.daily_return != null ? (
                    <span style={{ fontSize: 14, color: asset.daily_return > 0 ? '#cf1322' : asset.daily_return < 0 ? '#3f8600' : '#999' }}>
                      {asset.daily_return > 0 ? '+' : ''}{(asset.daily_return * 100).toFixed(2)}%
                    </span>
                  ) : null}
                />
              </Col>
              <Col span={12}>
                <Statistic
                  title="日涨跌"
                  value={asset.daily_return != null ? asset.daily_return * 100 : undefined}
                  precision={2}
                  suffix="%"
                  valueStyle={{ color: asset.daily_return > 0 ? '#cf1322' : asset.daily_return < 0 ? '#3f8600' : undefined }}
                  prefix={asset.daily_return > 0 ? <ArrowUpOutlined /> : asset.daily_return < 0 ? <ArrowDownOutlined /> : null}
                />
              </Col>
              <Col span={12} style={{ marginTop: 16 }}>
                <Statistic title="市值" value={asset.market_cap} formatter={(v) => formatBigNum(v as number)} />
              </Col>
              <Col span={12} style={{ marginTop: 16 }}>
                <Statistic title="PE" value={asset.pe_ratio} precision={2} />
              </Col>
            </Row>
          </Card>
        </Col>
      </Row>

      <Card>
        <Tabs
          defaultActiveKey="kline"
          items={[
            {
              key: 'kline',
              label: '行情走势',
              children: (
                <div>
                  <Row gutter={16} style={{ marginBottom: 12 }}>
                    <Col>
                      <RangePicker
                        value={dateRange}
                        onChange={(v) => setDateRange(v as [dayjs.Dayjs | null, dayjs.Dayjs | null])}
                      />
                    </Col>
                    <Col>
                      <Select
                        value={frequency}
                        onChange={setFrequency}
                        style={{ width: 100 }}
                        options={[
                          { label: '日线', value: 'daily' },
                          { label: '周线', value: 'weekly' },
                          { label: '月线', value: 'monthly' },
                        ]}
                      />
                    </Col>
                  </Row>
                  {pricesLoading ? <Skeleton active paragraph={{ rows: 8 }} /> : <KLineChart data={prices} />}
                </div>
              ),
            },
            {
              key: 'financials',
              label: '财务摘要',
              children: (
                <Table<FinancialRow>
                  rowKey="report_date"
                  columns={financialColumns}
                  dataSource={financials}
                  pagination={{ pageSize: 10 }}
                  size="small"
                />
              ),
            },
            {
              key: 'factors',
              label: '因子评分',
              children: factorLoading ? (
                <Skeleton active paragraph={{ rows: 6 }} />
              ) : factorScores.length === 0 ? (
                <div style={{ padding: 40, textAlign: 'center', color: '#999' }}>
                  暂无因子评分数据，请先在因子工厂页面触发因子计算
                </div>
              ) : (
                <Row gutter={24}>
                  <Col span={10}>
                    <div style={{ textAlign: 'center', marginBottom: 16 }}>
                      <span style={{ fontSize: 14, color: '#666' }}>综合评分</span>
                      <div style={{ marginTop: 8 }}>
                        <Progress
                          type="dashboard"
                          percent={totalScore ?? 0}
                          format={(p) => `${p?.toFixed(1)}`}
                          strokeColor={{
                            '0%': '#108ee9',
                            '100%': '#87d068',
                          }}
                          size={120}
                        />
                      </div>
                    </div>
                    <ReactECharts
                      option={{
                        tooltip: { trigger: 'item' },
                        radar: {
                          indicator: factorScores.map((f) => ({
                            name: f.factor_name,
                            max: 100,
                          })),
                          shape: 'circle',
                          splitNumber: 5,
                          axisName: { color: '#666', fontSize: 11 },
                        },
                        series: [
                          {
                            type: 'radar',
                            data: [
                              {
                                value: factorScores.map((f) => f.percentile ?? 0),
                                name: '百分位',
                                areaStyle: { opacity: 0.25, color: '#1890ff' },
                                lineStyle: { color: '#1890ff' },
                                itemStyle: { color: '#1890ff' },
                              },
                            ],
                          },
                        ],
                      }}
                      style={{ height: 320, width: '100%' }}
                      notMerge
                    />
                  </Col>
                  <Col span={14}>
                    <Table<FactorScoreItem>
                      rowKey="factor_code"
                      columns={[
                        {
                          title: '因子',
                          dataIndex: 'factor_name',
                          width: 120,
                        },
                        {
                          title: '原始值',
                          dataIndex: 'raw_value',
                          width: 100,
                          render: (v: number | null) => v != null ? v.toFixed(4) : '-',
                        },
                        {
                          title: '标准化',
                          dataIndex: 'standardized_value',
                          width: 90,
                          render: (v: number | null) => {
                            if (v == null) return '-';
                            const color = v > 0 ? '#cf1322' : v < 0 ? '#3f8600' : '#999';
                            return <span style={{ color }}>{v.toFixed(2)}</span>;
                          },
                        },
                        {
                          title: '百分位',
                          dataIndex: 'percentile',
                          width: 140,
                          render: (v: number | null) =>
                            v != null ? <Progress percent={v} size="small" format={(p) => `${p?.toFixed(1)}`} /> : '-',
                        },
                      ]}
                      dataSource={factorScores}
                      pagination={false}
                      size="small"
                    />
                  </Col>
                </Row>
              ),
            },
            {
              key: 'ai',
              label: 'AI 摘要',
              children: (
                <div style={{ padding: 40, textAlign: 'center', color: '#999' }}>
                  AI 资产摘要功能将在后续版本上线
                </div>
              ),
            },
          ]}
        />
      </Card>
    </div>
  );
}
