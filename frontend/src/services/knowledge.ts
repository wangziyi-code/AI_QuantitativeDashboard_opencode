import api from './api';

// ── Knowledge / Documents ──

export interface DocumentItem {
  document_id: string;
  title: string;
  file_name: string;
  file_type: string;
  file_size: number;
  status: string;
  chunk_count: number;
  tags?: string;
  access_level: string;
  uploaded_by?: string;
  created_at: string;
  updated_at?: string;
}

export interface DocumentDetail extends DocumentItem {
  error_message?: string;
  metadata_json?: Record<string, unknown>;
}

export interface CitationItem {
  document_id: string;
  document_title: string;
  chunk_id: string;
  content: string;
  page_number?: number;
  section_title?: string;
  relevance_score?: number;
}

export interface KnowledgeAnswer {
  answer: string;
  citations: CitationItem[];
  confidence: number;
  disclaimer: string;
  model_used?: string;
}

// ── Audit Logs ──

export interface AuditLogItem {
  log_id: string;
  user_id?: string;
  role_code?: string;
  action_type: string;
  object_type?: string;
  object_id?: string;
  response_status: string;
  risk_level: string;
  ip_address?: string;
  created_at: string;
}

// ── Document API ──

export const knowledgeApi = {
  listDocuments: (params?: { status?: string; file_type?: string; search?: string; offset?: number; limit?: number }) =>
    api.get<{ documents: DocumentItem[]; total: number }>('/knowledge/documents', { params }).then(r => r.data),
  uploadDocument: (formData: FormData) =>
    api.post<DocumentDetail>('/knowledge/documents/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }).then(r => r.data),
  getDocument: (id: string) =>
    api.get<DocumentDetail>(`/knowledge/documents/${id}`).then(r => r.data),
  updateDocument: (id: string, data: { title?: string; tags?: string; access_level?: string }) =>
    api.put<DocumentDetail>(`/knowledge/documents/${id}`, data).then(r => r.data),
  deleteDocument: (id: string) =>
    api.delete(`/knowledge/documents/${id}`).then(r => r.data),
  listChunks: (documentId: string, params?: { offset?: number; limit?: number }) =>
    api.get(`/knowledge/documents/${documentId}/chunks`, { params }).then(r => r.data),
  askQuestion: (data: { question: string; document_ids?: string[]; top_k?: number; require_citations?: boolean }) =>
    api.post<KnowledgeAnswer>('/knowledge/ask', data).then(r => r.data),
};

// ── Audit Log API ──

export const auditLogApi = {
  list: (params?: { user_id?: string; action_type?: string; object_type?: string; risk_level?: string; start_date?: string; end_date?: string; offset?: number; limit?: number }) =>
    api.get<{ logs: AuditLogItem[]; total: number }>('/audit-logs', { params }).then(r => r.data),
  get: (id: string) =>
    api.get(`/audit-logs/${id}`).then(r => r.data),
};
