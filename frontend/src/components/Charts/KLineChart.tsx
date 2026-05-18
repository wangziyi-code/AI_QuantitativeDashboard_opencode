import { useMemo } from 'react';
import ReactECharts from 'echarts-for-react';

interface KLineData {
  trade_date: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

interface KLineChartProps {
  data: KLineData[];
}

function computeMA(data: KLineData[], period: number): (number | null)[] {
  return data.map((_, i) => {
    if (i < period - 1) return null;
    let sum = 0;
    for (let j = i - period + 1; j <= i; j++) {
      sum += data[j].close;
    }
    return +(sum / period).toFixed(2);
  });
}

export default function KLineChart({ data }: KLineChartProps) {
  const option = useMemo(() => {
    if (!data || data.length === 0) {
      return { title: { text: '暂无数据', left: 'center', top: 'center', textStyle: { color: '#999', fontSize: 14 } } };
    }

    const dates = data.map((d) => d.trade_date);
    const ohlc = data.map((d) => [d.open, d.close, d.low, d.high]);
    const volumes = data.map((d, i) => ({
      value: d.volume,
      itemStyle: { color: d.close >= d.open ? 'rgba(239,83,80,0.5)' : 'rgba(38,166,154,0.5)' },
    }));
    const ma5 = computeMA(data, 5);
    const ma20 = computeMA(data, 20);

    return {
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'cross' },
        formatter: (params: any) => {
          const idx = params[0]?.dataIndex ?? 0;
          const d = data[idx];
          if (!d) return '';
          const color = d.close >= d.open ? '#ef5350' : '#26a69a';
          return `<div style="font-size:12px">
            <div style="margin-bottom:4px;font-weight:600">${d.trade_date}</div>
            <div>开盘: ${d.open.toFixed(2)}</div>
            <div>收盘: <span style="color:${color}">${d.close.toFixed(2)}</span></div>
            <div>最高: ${d.high.toFixed(2)}</div>
            <div>最低: ${d.low.toFixed(2)}</div>
            <div>成交量: ${(d.volume / 10000).toFixed(2)}万</div>
          </div>`;
        },
      },
      legend: {
        data: ['K线', 'MA5', 'MA20'],
        top: 0,
      },
      grid: [
        { left: 60, right: 30, top: 40, height: '55%' },
        { left: 60, right: 30, top: '72%', height: '18%' },
      ],
      xAxis: [
        {
          type: 'category',
          data: dates,
          axisLine: { lineStyle: { color: '#ddd' } },
          axisLabel: { rotate: 45, fontSize: 10 },
          gridIndex: 0,
        },
        {
          type: 'category',
          data: dates,
          gridIndex: 1,
          axisLabel: { show: false },
          axisLine: { show: false },
          axisTick: { show: false },
        },
      ],
      yAxis: [
        {
          type: 'value',
          scale: true,
          splitLine: { lineStyle: { color: '#f0f0f0' } },
          gridIndex: 0,
        },
        {
          type: 'value',
          scale: true,
          gridIndex: 1,
          splitLine: { show: false },
          axisLabel: { show: false },
        },
      ],
      dataZoom: [
        {
          type: 'slider',
          xAxisIndex: [0, 1],
          bottom: 10,
          height: 20,
        },
        {
          type: 'inside',
          xAxisIndex: [0, 1],
        },
      ],
      series: [
        {
          name: 'K线',
          type: 'candlestick',
          data: ohlc,
          xAxisIndex: 0,
          yAxisIndex: 0,
          itemStyle: {
            color: '#ef5350',
            color0: '#26a69a',
            borderColor: '#ef5350',
            borderColor0: '#26a69a',
          },
        },
        {
          name: 'MA5',
          type: 'line',
          data: ma5,
          xAxisIndex: 0,
          yAxisIndex: 0,
          smooth: true,
          showSymbol: false,
          lineStyle: { width: 1, color: '#e6a23d' },
        },
        {
          name: 'MA20',
          type: 'line',
          data: ma20,
          xAxisIndex: 0,
          yAxisIndex: 0,
          smooth: true,
          showSymbol: false,
          lineStyle: { width: 1, color: '#409eff' },
        },
        {
          name: '成交量',
          type: 'bar',
          data: volumes,
          xAxisIndex: 1,
          yAxisIndex: 1,
        },
      ],
    };
  }, [data]);

  return <ReactECharts option={option} style={{ height: 500, width: '100%' }} notMerge />;
}
