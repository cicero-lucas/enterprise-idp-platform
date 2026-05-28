export type DocumentStatus =
  | "UPLOADED" | "PROCESSING" | "OCR_COMPLETED" | "CLASSIFIED"
  | "EXTRACTED" | "VALIDATED" | "ENRICHED" | "COMPLETED" | "FAILED";

export type DocumentType = "PDF" | "IMAGE" | "SPREADSHEET" | "UNKNOWN";

export type DocumentCategory =
  | "INVOICE" | "CONTRACT" | "REPORT" | "RECEIPT" | "FORM" | "LETTER" | "OTHER";

export interface ExtractedEntity {
  type: string;
  value: string;
  confidence: number;
  page?: number;
}

export interface DocumentMetadata {
  page_count: number;
  file_size_bytes: number;
  language: string;
  has_tables: boolean;
  has_forms: boolean;
}

export interface AIInsights {
  key_points?: string[];
  action_items?: string[];
  risk_indicators?: string[];
  sentiment?: string;
  key_phrases?: string[];
  sentiment_analysis?: { sentiment: string; scores: Record<string, number> };
  validation?: { is_valid: boolean; issues: string[]; validated_at: string };
}

export interface Document {
  id: string;
  tenant_id: string;
  user_id: string;
  file_name: string;
  file_type: DocumentType;
  s3_key: string;
  status: DocumentStatus;
  category: DocumentCategory;
  metadata: DocumentMetadata;
  extracted_text?: string;
  extracted_entities: ExtractedEntity[];
  ai_summary?: string;
  ai_insights?: AIInsights;
  confidence_score: number;
  error_message?: string;
  created_at: string;
  updated_at: string;
  processing_duration_ms?: number;
}

export interface UploadRequest {
  file_name: string;
  content_type: string;
  file_size: number;
}

export interface UploadResponse {
  document_id: string;
  upload_url: string;
  s3_key: string;
  expires_in: number;
}

export interface DocumentListResponse {
  items: Document[];
  last_key?: Record<string, unknown>;
}

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  timestamp: string;
}

export interface ChatRequest {
  question: string;
  history: ChatMessage[];
}

export interface ChatResponse {
  document_id: string;
  question: string;
  answer: string;
  document_category: string;
}

export interface DashboardStats {
  total_documents: number;
  processing: number;
  completed: number;
  failed: number;
  avg_processing_time_ms: number;
  documents_by_category: Record<DocumentCategory, number>;
  documents_by_status: Record<DocumentStatus, number>;
}
