import { Typography } from 'antd';

const { Title, Paragraph } = Typography;

export default function Dashboard() {
  return (
    <div>
      <Title level={4}>仪表盘</Title>
      <Paragraph type="secondary">欢迎进入 AI 量化分析平台，此处将展示关键指标概览。</Paragraph>
    </div>
  );
}
