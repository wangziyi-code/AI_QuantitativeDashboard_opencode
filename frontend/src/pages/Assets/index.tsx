import { useState, useEffect, useCallback } from 'react';
import { Table, Input, Select, Tag, Button, Space, Progress, message } from 'antd';
import { SearchOutlined } from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import { searchAssets } from '@/services/assets';

interface AssetRow {
  asset_id: string;
  symbol: string;
  name: string;
  asset_type: string;
  market: string;
  industry: string;
  last_price: number;
  daily_return: number;
  total_score: number;
}

const ASSET_TYPE_COLORS: Record<string, string> = {
  stock: 'blue',
  ETF: 'green',
  bond: 'orange',
  commodity: 'purple',
};

const MARKET_LABELS: Record<string, string> = {
  CN: 'A股',
  HK: '港股',
  US: '美股',
  EU: '欧股',
};

export default function AssetList() {
  const navigate = useNavigate();
  const [data, setData] = useState<AssetRow[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [keyword, setKeyword] = useState('');
  const [market, setMarket] = useState<string | undefined>(undefined);
  const [assetType, setAssetType] = useState<string | undefined>(undefined);
  const [industry, setIndustry] = useState<string | undefined>(undefined);

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const res: any = await searchAssets({
        keyword: keyword || undefined,
        market,
        asset_type: assetType,
        industry,
        page,
        page_size: pageSize,
      });
      setData(res.data?.items ?? []);
      setTotal(res.data?.total ?? 0);
    } catch {
      message.error('查询资产列表失败');
    } finally {
      setLoading(false);
    }
  }, [keyword, market, assetType, industry, page, pageSize]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const columns = [
    {
      title: '资产代码',
      dataIndex: 'symbol',
      width: 120,
    },
    {
      title: '资产名称',
      dataIndex: 'name',
      width: 160,
    },
    {
      title: '类别',
      dataIndex: 'asset_type',
      width: 100,
      render: (v: string) => <Tag color={ASSET_TYPE_COLORS[v] || 'default'}>{v}</Tag>,
    },
    {
      title: '市场',
      dataIndex: 'market',
      width: 100,
      render: (v: string) => <Tag>{MARKET_LABELS[v] || v}</Tag>,
    },
    {
      title: '行业',
      dataIndex: 'industry',
      width: 120,
    },
    {
      title: '最新价',
      dataIndex: 'last_price',
      width: 100,
      render: (v: number) => v != null ? v.toFixed(2) : '-',
    },
    {
      title: '日涨跌',
      dataIndex: 'daily_return',
      width: 100,
      render: (v: number) => {
        if (v == null) return '-';
        const pct = (v * 100).toFixed(2) + '%';
        return <span style={{ color: v > 0 ? '#cf1322' : v < 0 ? '#3f8600' : undefined }}>{v > 0 ? '+' : ''}{pct}</span>;
      },
    },
    {
      title: '综合评分',
      dataIndex: 'total_score',
      width: 140,
      render: (v: number) => <Progress percent={v ?? 0} size="small" />,
    },
    {
      title: '操作',
      width: 100,
      render: (_: unknown, record: AssetRow) => (
        <Button type="link" size="small" onClick={() => navigate(`/assets/${record.asset_id}`)}>
          查看详情
        </Button>
      ),
    },
  ];

  return (
    <div>
      <Space wrap style={{ marginBottom: 16 }} size="middle">
        <Input.Search
          placeholder="搜索资产代码或名称"
          allowClear
          style={{ width: 280 }}
          onSearch={(v) => { setKeyword(v); setPage(1); }}
          prefix={<SearchOutlined />}
        />
        <Select
          placeholder="市场"
          allowClear
          style={{ width: 120 }}
          value={market}
          onChange={(v) => { setMarket(v); setPage(1); }}
          options={[
            { label: 'A股', value: 'CN' },
            { label: '港股', value: 'HK' },
            { label: '美股', value: 'US' },
            { label: '欧股', value: 'EU' },
          ]}
        />
        <Select
          placeholder="资产类别"
          allowClear
          style={{ width: 120 }}
          value={assetType}
          onChange={(v) => { setAssetType(v); setPage(1); }}
          options={[
            { label: '股票', value: 'stock' },
            { label: 'ETF', value: 'ETF' },
            { label: '债券', value: 'bond' },
            { label: '商品', value: 'commodity' },
          ]}
        />
        <Input
          placeholder="行业"
          allowClear
          style={{ width: 140 }}
          value={industry}
          onChange={(e) => setIndustry(e.target.value || undefined)}
          onPressEnter={() => { setPage(1); fetchData(); }}
          onBlur={() => { setPage(1); fetchData(); }}
        />
      </Space>

      <Table<AssetRow>
        rowKey="asset_id"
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
        scroll={{ x: 1060 }}
      />
    </div>
  );
}
