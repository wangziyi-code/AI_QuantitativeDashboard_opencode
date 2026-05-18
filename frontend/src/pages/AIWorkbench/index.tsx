import React, { useEffect, useState } from 'react';
import { Card, Select, Input, Button, Tabs, List, Tag, Spin, Typography, Space, Empty, message } from 'antd';
import {
  RobotOutlined,
  SendOutlined,
  HistoryOutlined,
  BulbOutlined,
  FundOutlined,
  AlertOutlined,
  LineChartOutlined,
} from '@ant-design/icons';
import { aiApi, type AgentInfo, type ConversationItem } from '../../services/risk';

const { TextArea } = Input;
const { Text, Paragraph } = Typography;

const agentIconMap: Record<string, React.ReactNode> = {
  market_agent: <LineChartOutlined />,
  asset_agent: <FundOutlined />,
  strategy_agent: <BulbOutlined />,
  risk_agent: <AlertOutlined />,
};

const AIWorkbench: React.FC = () => {
  const [agents, setAgents] = useState<AgentInfo[]>([]);
  const [selectedAgent, setSelectedAgent] = useState<string>('');
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<Record<string, unknown> | null>(null);
  const [conversations, setConversations] = useState<ConversationItem[]>([]);

  useEffect(() => {
    aiApi.listAgents().then(data => {
      setAgents(data);
      if (data.length > 0) {
        setSelectedAgent(data[0].agent_type);
      }
    });
    loadConversations();
  }, []);

  const loadConversations = () => {
    aiApi.listConversations({ limit: 20 }).then(setConversations);
  };

  const handleRun = async () => {
    if (!selectedAgent || !input.trim()) {
      message.warning('请选择 Agent 并输入问题');
      return;
    }
    setLoading(true);
    setResult(null);
    try {
      const res = await aiApi.runAgent(selectedAgent, {
        input: input.trim(),
        require_citations: true,
      });
      setResult(res.answer);
      loadConversations();
    } catch {
      message.error('Agent 调用失败');
    } finally {
      setLoading(false);
    }
  };

  const selectedAgentInfo = agents.find(a => a.agent_type === selectedAgent);

  const renderResult = () => {
    if (!result) return <Empty description="请输入问题并运行 Agent" />;
    return (
      <div style={{ padding: 16 }}>
        {/* Summary */}
        {result.summary && (
          <Card size="small" title="结论摘要" style={{ marginBottom: 16 }}>
            <Paragraph>{String(result.summary)}</Paragraph>
          </Card>
        )}

        {/* Reasoning */}
        {Array.isArray(result.reasoning) && result.reasoning.length > 0 && (
          <Card size="small" title="推理过程" style={{ marginBottom: 16 }}>
            <List
              size="small"
              dataSource={result.reasoning as string[]}
              renderItem={(item: string) => <List.Item><Text>{item}</Text></List.Item>}
            />
          </Card>
        )}

        {/* Risks */}
        {Array.isArray(result.risks) && result.risks.length > 0 && (
          <Card size="small" title="风险点" style={{ marginBottom: 16 }}>
            <List
              size="small"
              dataSource={result.risks as string[]}
              renderItem={(item: string) => (
                <List.Item>
                  <Tag color="volcano">风险</Tag> <Text>{item}</Text>
                </List.Item>
              )}
            />
          </Card>
        )}

        {/* Agent-specific fields */}
        {result.market_status && (
          <Card size="small" title="市场状态" style={{ marginBottom: 16 }}>
            <Tag color={result.market_status === 'bull' ? 'green' : result.market_status === 'bear' ? 'red' : 'blue'}>
              {String(result.market_status).toUpperCase()}
            </Tag>
          </Card>
        )}

        {result.risk_level && (
          <Card size="small" title="风险等级" style={{ marginBottom: 16 }}>
            <Tag color={
              result.risk_level === 'critical' ? 'red' :
              result.risk_level === 'high' ? 'orange' :
              result.risk_level === 'medium' ? 'gold' : 'green'
            }>
              {String(result.risk_level).toUpperCase()}
            </Tag>
          </Card>
        )}

        {result.valuation_status && (
          <Card size="small" title="估值状态" style={{ marginBottom: 16 }}>
            <Tag color={
              result.valuation_status === 'undervalued' ? 'green' :
              result.valuation_status === 'overvalued' ? 'red' : 'blue'
            }>
              {String(result.valuation_status)}
            </Tag>
          </Card>
        )}

        {result.overfitting_risk && (
          <Card size="small" title="过拟合风险" style={{ marginBottom: 16 }}>
            <Tag color={result.overfitting_risk === 'high' ? 'red' : result.overfitting_risk === 'medium' ? 'orange' : 'green'}>
              {String(result.overfitting_risk).toUpperCase()}
            </Tag>
          </Card>
        )}

        {/* Array fields (highlights, key_drivers, etc.) */}
        {Array.isArray(result.highlights) && result.highlights.length > 0 && (
          <Card size="small" title="投资亮点" style={{ marginBottom: 16 }}>
            <List size="small" dataSource={result.highlights as string[]}
              renderItem={(item: string) => <List.Item><Tag color="green">亮点</Tag> {item}</List.Item>} />
          </Card>
        )}

        {Array.isArray(result.key_drivers) && result.key_drivers.length > 0 && (
          <Card size="small" title="核心驱动因素" style={{ marginBottom: 16 }}>
            <List size="small" dataSource={result.key_drivers as string[]}
              renderItem={(item: string) => <List.Item><Tag color="blue">驱动</Tag> {item}</List.Item>} />
          </Card>
        )}

        {Array.isArray(result.recommended_actions) && result.recommended_actions.length > 0 && (
          <Card size="small" title="建议处理动作" style={{ marginBottom: 16 }}>
            <List size="small" dataSource={result.recommended_actions as string[]}
              renderItem={(item: string) => <List.Item><Tag color="purple">建议</Tag> {item}</List.Item>} />
          </Card>
        )}

        {Array.isArray(result.improvement_suggestions) && result.improvement_suggestions.length > 0 && (
          <Card size="small" title="改进建议" style={{ marginBottom: 16 }}>
            <List size="small" dataSource={result.improvement_suggestions as string[]}
              renderItem={(item: string) => <List.Item><Tag color="cyan">建议</Tag> {item}</List.Item>} />
          </Card>
        )}

        {/* Citations */}
        {Array.isArray(result.citations) && result.citations.length > 0 && (
          <Card size="small" title="数据引用" style={{ marginBottom: 16 }}>
            <List size="small" dataSource={result.citations as Record<string, string>[]}
              renderItem={(item: Record<string, string>) => (
                <List.Item>
                  <Tag>{item.source_type || '来源'}</Tag>
                  <Text>{item.title || ''}</Text>
                  {item.snippet && <Text type="secondary" style={{ marginLeft: 8 }}>- {item.snippet}</Text>}
                </List.Item>
              )} />
          </Card>
        )}

        {/* Confidence + Disclaimer */}
        <Card size="small" style={{ marginTop: 16, background: '#fafafa' }}>
          <Space>
            <Text type="secondary">置信度: {result.confidence != null ? `${(Number(result.confidence) * 100).toFixed(0)}%` : 'N/A'}</Text>
            <Text type="warning">{String(result.disclaimer || '本内容仅供内部研究和风险管理参考，不构成交易指令。')}</Text>
          </Space>
        </Card>
      </div>
    );
  };

  return (
    <div style={{ padding: 24 }}>
      <h2 style={{ marginBottom: 24 }}>
        <RobotOutlined /> AI 研究工作台
      </h2>

      <Tabs
        items={[
          {
            key: 'agent',
            label: 'Agent 对话',
            children: (
              <Row gutter={24}>
                {/* Left: Input */}
                <Col span={10}>
                  <Card title="选择 Agent 并提问" size="small">
                    <Select
                      style={{ width: '100%', marginBottom: 16 }}
                      value={selectedAgent || undefined}
                      onChange={setSelectedAgent}
                      options={agents.map(a => ({
                        label: (
                          <span>
                            {agentIconMap[a.agent_type]} {a.display_name}
                            <Text type="secondary" style={{ marginLeft: 8, fontSize: 12 }}>
                              {a.description}
                            </Text>
                          </span>
                        ),
                        value: a.agent_type,
                      }))}
                    />
                    {selectedAgentInfo && (
                      <Text type="secondary" style={{ display: 'block', marginBottom: 12 }}>
                        {selectedAgentInfo.description}
                      </Text>
                    )}
                    <TextArea
                      rows={6}
                      value={input}
                      onChange={e => setInput(e.target.value)}
                      placeholder="请输入您的问题，例如：请分析当前组合的主要风险来源"
                      style={{ marginBottom: 12 }}
                    />
                    <Button
                      type="primary"
                      icon={<SendOutlined />}
                      onClick={handleRun}
                      loading={loading}
                      block
                    >
                      运行 Agent
                    </Button>
                  </Card>
                </Col>

                {/* Right: Result */}
                <Col span={14}>
                  <Card title="分析结果" size="small" style={{ minHeight: 500 }}>
                    {loading ? (
                      <div style={{ textAlign: 'center', padding: 80 }}>
                        <Spin size="large" tip="Agent 分析中..." />
                      </div>
                    ) : (
                      renderResult()
                    )}
                  </Card>
                </Col>
              </Row>
            ),
          },
          {
            key: 'history',
            label: (
              <span>
                <HistoryOutlined /> 对话历史
              </span>
            ),
            children: (
              <List
                dataSource={conversations}
                renderItem={(conv) => (
                  <List.Item
                    actions={[
                      <Text type="secondary" key="time">{conv.created_at?.slice(0, 16)}</Text>,
                    ]}
                  >
                    <List.Item.Meta
                      avatar={agentIconMap[conv.agent_type] || <RobotOutlined />}
                      title={
                        <span>
                          <Tag>{conv.agent_type}</Tag>
                          {conv.prompt?.slice(0, 80)}
                        </span>
                      }
                      description={conv.response_summary}
                    />
                    {conv.confidence != null && (
                      <Tag color={conv.confidence > 0.7 ? 'green' : conv.confidence > 0.4 ? 'gold' : 'red'}>
                        置信度 {(conv.confidence * 100).toFixed(0)}%
                      </Tag>
                    )}
                  </List.Item>
                )}
              />
            ),
          },
        ]}
      />
    </div>
  );
};

export default AIWorkbench;
