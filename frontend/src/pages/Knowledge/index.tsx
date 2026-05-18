import React, { useEffect, useState } from 'react';
import {
  Card, Table, Button, Upload, Modal, Input, Tag, Space, Row, Col, Statistic,
  Tabs, List, Typography, message, Tooltip, Select, Popconfirm, Progress, Empty,
} from 'antd';
import {
  UploadOutlined, DeleteOutlined, SearchOutlined, BookOutlined,
  FileTextOutlined, FilePdfOutlined, FileExcelOutlined, FileWordOutlined,
  QuestionCircleOutlined, SendOutlined, CheckCircleOutlined, ClockCircleOutlined,
  ExclamationCircleOutlined,
} from '@ant-design/icons';
import ReactECharts from 'echarts-for-react';
import type { ColumnsType } from 'antd/es/table';
import {
  knowledgeApi,
  type DocumentItem,
  type DocumentDetail,
  type CitationItem,
  type KnowledgeAnswer,
} from '../../services/knowledge';

const { TextArea } = Input;
const { Text, Paragraph } = Typography;

const fileTypeIcons: Record<string, React.ReactNode> = {
  pdf: <FilePdfOutlined style={{ color: '#f5222d' }} />,
  docx: <FileWordOutlined style={{ color: '#1890ff' }} />,
  doc: <FileWordOutlined style={{ color: '#1890ff' }} />,
  xlsx: <FileExcelOutlined style={{ color: '#52c41a' }} />,
  xls: <FileExcelOutlined style={{ color: '#52c41a' }} />,
  csv: <FileExcelOutlined style={{ color: '#52c41a' }} />,
  html: <FileTextOutlined style={{ color: '#fa8c16' }} />,
  txt: <FileTextOutlined />,
};

const statusMap: Record<string, { color: string; icon: React.ReactNode; label: string }> = {
  pending: { color: 'default', icon: <ClockCircleOutlined />, label: '待处理' },
  processing: { color: 'processing', icon: <ClockCircleOutlined spin />, label: '处理中' },
  completed: { color: 'success', icon: <CheckCircleOutlined />, label: '已完成' },
  failed: { color: 'error', icon: <ExclamationCircleOutlined />, label: '失败' },
};

export default function KnowledgePage() {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState<string | undefined>();
  const [activeTab, setActiveTab] = useState('documents');

  // Q&A state
  const [question, setQuestion] = useState('');
  const [qaLoading, setQaLoading] = useState(false);
  const [qaResult, setQaResult] = useState<KnowledgeAnswer | null>(null);

  // Upload state
  const [uploading, setUploading] = useState(false);

  // Document detail
  const [detailModal, setDetailModal] = useState<DocumentDetail | null>(null);

  useEffect(() => {
    loadDocuments();
  }, [search, statusFilter]);

  const loadDocuments = async () => {
    setLoading(true);
    try {
      const result = await knowledgeApi.listDocuments({
        search: search || undefined,
        status: statusFilter,
        limit: 50,
      });
      setDocuments(result.documents);
      setTotal(result.total);
    } catch {
      message.error('加载文档列表失败');
    } finally {
      setLoading(false);
    }
  };

  const handleUpload = async (file: File) => {
    setUploading(true);
    const formData = new FormData();
    formData.append('file', file);
    formData.append('title', file.name.replace(/\.[^/.]+$/, ''));
    try {
      await knowledgeApi.uploadDocument(formData);
      message.success(`文档 "${file.name}" 上传成功，正在处理...`);
      loadDocuments();
    } catch {
      message.error('上传失败');
    } finally {
      setUploading(false);
    }
    return false; // prevent default upload
  };

  const handleDelete = async (docId: string) => {
    try {
      await knowledgeApi.deleteDocument(docId);
      message.success('文档已删除');
      loadDocuments();
    } catch {
      message.error('删除失败');
    }
  };

  const handleAsk = async () => {
    if (!question.trim()) return;
    setQaLoading(true);
    setQaResult(null);
    try {
      const result = await knowledgeApi.askQuestion({
        question: question.trim(),
        top_k: 5,
        require_citations: true,
      });
      setQaResult(result);
    } catch {
      message.error('查询失败，请稍后重试');
    } finally {
      setQaLoading(false);
    }
  };

  const formatFileSize = (bytes: number) => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  const docColumns: ColumnsType<DocumentItem> = [
    {
      title: '文件名',
      dataIndex: 'file_name',
      key: 'file_name',
      render: (name: string, record: DocumentItem) => (
        <Space>
          {fileTypeIcons[record.file_type] || <FileTextOutlined />}
          <a onClick={() => {
            knowledgeApi.getDocument(record.document_id).then(d => setDetailModal(d));
          }}>{name}</a>
        </Space>
      ),
    },
    {
      title: '标题',
      dataIndex: 'title',
      key: 'title',
      ellipsis: true,
    },
    {
      title: '类型',
      dataIndex: 'file_type',
      key: 'file_type',
      width: 80,
      render: (type: string) => <Tag>{type.toUpperCase()}</Tag>,
    },
    {
      title: '大小',
      dataIndex: 'file_size',
      key: 'file_size',
      width: 100,
      render: (size: number) => formatFileSize(size),
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      width: 100,
      render: (status: string) => {
        const cfg = statusMap[status] || statusMap.pending;
        return <Tag color={cfg.color} icon={cfg.icon}>{cfg.label}</Tag>;
      },
    },
    {
      title: '分块数',
      dataIndex: 'chunk_count',
      key: 'chunk_count',
      width: 80,
      render: (count: number) => count || '-',
    },
    {
      title: '上传时间',
      dataIndex: 'created_at',
      key: 'created_at',
      width: 170,
      render: (dt: string) => dt?.slice(0, 19).replace('T', ' '),
    },
    {
      title: '操作',
      key: 'actions',
      width: 80,
      render: (_: unknown, record: DocumentItem) => (
        <Popconfirm title="确定删除此文档？" onConfirm={() => handleDelete(record.document_id)}>
          <Button type="text" danger size="small" icon={<DeleteOutlined />} />
        </Popconfirm>
      ),
    },
  ];

  // Stats
  const completedCount = documents.filter(d => d.status === 'completed').length;
  const totalChunks = documents.reduce((sum, d) => sum + (d.chunk_count || 0), 0);

  return (
    <div style={{ padding: 0 }}>
      <Row gutter={16} style={{ marginBottom: 16 }}>
        <Col span={6}>
          <Card><Statistic title="文档总数" value={total} prefix={<BookOutlined />} /></Card>
        </Col>
        <Col span={6}>
          <Card><Statistic title="已处理" value={completedCount} prefix={<CheckCircleOutlined />} valueStyle={{ color: '#52c41a' }} /></Card>
        </Col>
        <Col span={6}>
          <Card><Statistic title="文本块总数" value={totalChunks} prefix={<FileTextOutlined />} /></Card>
        </Col>
        <Col span={6}>
          <Card>
            <Upload
              beforeUpload={handleUpload}
              showUploadList={false}
              accept=".pdf,.docx,.doc,.xlsx,.xls,.csv,.html,.htm,.txt"
            >
              <Button type="primary" icon={<UploadOutlined />} loading={uploading} block>
                上传文档
              </Button>
            </Upload>
          </Card>
        </Col>
      </Row>

      <Tabs activeKey={activeTab} onChange={setActiveTab} items={[
        {
          key: 'documents',
          label: '文档管理',
          children: (
            <Card>
              <Space style={{ marginBottom: 16 }}>
                <Input
                  placeholder="搜索文档标题..."
                  prefix={<SearchOutlined />}
                  value={search}
                  onChange={e => setSearch(e.target.value)}
                  style={{ width: 250 }}
                  allowClear
                />
                <Select
                  placeholder="状态筛选"
                  value={statusFilter}
                  onChange={setStatusFilter}
                  allowClear
                  style={{ width: 120 }}
                  options={[
                    { label: '待处理', value: 'pending' },
                    { label: '处理中', value: 'processing' },
                    { label: '已完成', value: 'completed' },
                    { label: '失败', value: 'failed' },
                  ]}
                />
              </Space>
              <Table
                columns={docColumns}
                dataSource={documents}
                rowKey="document_id"
                loading={loading}
                pagination={{ total, pageSize: 20 }}
                size="small"
              />
            </Card>
          ),
        },
        {
          key: 'qa',
          label: '知识问答',
          children: (
            <Row gutter={16}>
              <Col span={16}>
                <Card title="提问">
                  <Space.Compact style={{ width: '100%' }}>
                    <TextArea
                      value={question}
                      onChange={e => setQuestion(e.target.value)}
                      placeholder="输入您的问题，系统将基于知识库文档回答..."
                      autoSize={{ minRows: 2, maxRows: 4 }}
                      onPressEnter={e => {
                        if (!e.shiftKey) { e.preventDefault(); handleAsk(); }
                      }}
                    />
                    <Button
                      type="primary"
                      icon={<SendOutlined />}
                      onClick={handleAsk}
                      loading={qaLoading}
                      style={{ height: 'auto', minHeight: 54 }}
                    >
                      提问
                    </Button>
                  </Space.Compact>

                  {qaResult && (
                    <div style={{ marginTop: 16 }}>
                      <Card
                        size="small"
                        title={<Space><QuestionCircleOutlined /> 回答 <Tag color={qaResult.confidence > 0.7 ? 'green' : qaResult.confidence > 0.4 ? 'orange' : 'red'}>{(qaResult.confidence * 100).toFixed(0)}% 置信度</Tag></Space>}
                      >
                        <Paragraph>{qaResult.answer}</Paragraph>
                        {qaResult.disclaimer && (
                          <Text type="secondary" style={{ fontSize: 12 }}>{qaResult.disclaimer}</Text>
                        )}
                      </Card>

                      {qaResult.citations.length > 0 && (
                        <Card size="small" title="引用来源" style={{ marginTop: 12 }}>
                          <List
                            size="small"
                            dataSource={qaResult.citations}
                            renderItem={(item: CitationItem, idx: number) => (
                              <List.Item>
                                <div style={{ width: '100%' }}>
                                  <Space>
                                    <Tag color="blue">来源 {idx + 1}</Tag>
                                    <Text strong>《{item.document_title}》</Text>
                                    {item.page_number && <Text type="secondary">第{item.page_number}页</Text>}
                                    {item.section_title && <Text type="secondary">{item.section_title}</Text>}
                                    {item.relevance_score != null && (
                                      <Tooltip title="相关性">
                                        <Progress percent={Math.round(item.relevance_score * 100)} size="small" style={{ width: 80 }} />
                                      </Tooltip>
                                    )}
                                  </Space>
                                  <Paragraph
                                    ellipsis={{ rows: 3, expandable: true, symbol: '展开' }}
                                    style={{ marginTop: 4, fontSize: 13, color: '#666' }}
                                  >
                                    {item.content}
                                  </Paragraph>
                                </div>
                              </List.Item>
                            )}
                          />
                        </Card>
                      )}
                    </div>
                  )}
                </Card>
              </Col>
              <Col span={8}>
                <Card title="使用说明" size="small">
                  <ul style={{ paddingLeft: 16, margin: 0 }}>
                    <li>上传 PDF、Word、Excel 等格式的文档</li>
                    <li>系统自动解析文档内容并建立索引</li>
                    <li>在问答区输入问题，系统基于文档内容回答</li>
                    <li>所有回答均附带来源引用</li>
                    <li>如未找到依据，系统将明确告知</li>
                  </ul>
                </Card>
              </Col>
            </Row>
          ),
        },
      ]} />

      {/* Document Detail Modal */}
      <Modal
        title={detailModal?.title || '文档详情'}
        open={!!detailModal}
        onCancel={() => setDetailModal(null)}
        footer={null}
        width={600}
      >
        {detailModal && (
          <Descriptions document={detailModal} />
        )}
      </Modal>
    </div>
  );
}

function Descriptions({ document: doc }: { document: DocumentDetail }) {
  return (
    <div>
      <p><strong>文件名：</strong>{doc.file_name}</p>
      <p><strong>类型：</strong>{doc.file_type.toUpperCase()}</p>
      <p><strong>大小：</strong>{(doc.file_size / 1024).toFixed(1)} KB</p>
      <p><strong>状态：</strong>{statusMap[doc.status]?.label || doc.status}</p>
      <p><strong>分块数：</strong>{doc.chunk_count}</p>
      <p><strong>访问级别：</strong>{doc.access_level}</p>
      {doc.tags && <p><strong>标签：</strong>{doc.tags}</p>}
      {doc.error_message && <p style={{ color: '#f5222d' }}><strong>错误：</strong>{doc.error_message}</p>}
      <p><strong>上传时间：</strong>{doc.created_at?.slice(0, 19).replace('T', ' ')}</p>
    </div>
  );
}
