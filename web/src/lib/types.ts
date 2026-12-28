export interface PatramStatus {
  provider_mode: "vllm_openai" | "huggingface_local" | "fixture";
  model_id: string;
  ready: boolean;
  is_live_patram: boolean;
  message: string;
  details: Record<string, unknown>;
}

export interface HealthResponse {
  status: string;
  database: { healthy: boolean; error: string | null };
  patram: PatramStatus;
  hardware?: {
    cuda_available: boolean;
    gpu_name: string | null;
    torch_version: string | null;
  };
  config: {
    app_name: string;
    app_env: string;
    patram_mode: string;
    patram_model_id: string;
    patram_api_configured: boolean;
    hf_token_configured: boolean;
    embedding_model_name: string;
    answer_generator_mode: string;
    top_k_final: number;
    abstention_min_score: number;
  };
}

export interface DocumentSummary {
  id: string;
  filename: string;
  original_filename: string;
  sha256_hash: string;
  file_size_bytes: number;
  page_count: number;
  status: string;
  collection: string;
  error_message: string | null;
  created_at: string;
  updated_at: string;
}

export interface ExtractedTable {
  title?: string | null;
  headers: string[];
  rows: string[][];
  markdown?: string;
}

export interface DocumentPage {
  id: string;
  document_id: string;
  page_number: number;
  image_path: string;
  provider_mode: string;
  is_simulated: boolean;
  model_id: string;
  headings: string[];
  extracted_text: string;
  tables: ExtractedTable[];
  structured_fields: Record<string, unknown>;
  raw_output: string;
  extraction_status: string;
  latency_ms: number;
  error_message: string | null;
}

export interface ExtractionLog {
  id: string;
  page_number: number | null;
  level: string;
  message: string;
  created_at: string;
}

export interface DocumentDetail extends DocumentSummary {
  pages: DocumentPage[];
  logs: ExtractionLog[];
}

export interface DocumentUploadResponse {
  document: DocumentSummary;
  is_duplicate: boolean;
  message: string;
}

export interface Citation {
  document_id: string;
  document_name: string;
  page_number: number;
  chunk_id: string;
  section_heading: string;
  excerpt: string;
  hybrid_score: number;
  dense_score: number;
  bm25_score: number;
  is_simulated: boolean;
}

export interface AskResponse {
  question: string;
  answer: string;
  abstained: boolean;
  abstention_reason: string | null;
  confidence: number;
  evidence_sufficiency: "sufficient" | "partial" | "insufficient";
  has_conflicts: boolean;
  citations: Citation[];
  retrieval_latency_ms: number;
  total_latency_ms: number;
}

export interface QueryHistoryItem {
  id: string;
  question: string;
  answer: string;
  abstained: boolean;
  confidence: number;
  citations: Citation[];
  latency_ms: number;
  created_at: string;
}

export interface ComparisonRow {
  document_id: string;
  document_name: string;
  page_number: number;
  section_heading: string;
  extracted_evidence: string;
  key_numbers: string[];
  relevance_score: number;
}

export interface CompareResponse {
  topic: string;
  rows: ComparisonRow[];
  conflict_detected: boolean;
  conflict_summary: string;
  repeated_terms: string[];
}

export interface DashboardStats {
  total_documents: number;
  indexed_documents: number;
  failed_documents: number;
  total_pages: number;
  total_chunks: number;
  total_queries: number;
  recent_documents: Array<{
    id: string;
    name: string;
    status: string;
    page_count: number;
    created_at: string;
  }>;
  recent_queries: Array<{
    id: string;
    question: string;
    abstained: boolean;
    confidence: number;
    created_at: string;
  }>;
}

export interface EvalMetrics {
  total_questions: number;
  answerable_questions: number;
  unanswerable_questions: number;
  recall_at_k: number;
  precision_at_k: number;
  mrr: number;
  ndcg_at_k: number;
  answer_accuracy: number;
  exact_match: number;
  token_f1: number;
  citation_precision: number;
  citation_recall: number;
  citation_correctness: number;
  abstention_accuracy: number;
  unanswerable_abstention_accuracy: number;
  false_abstention_rate: number;
  unsupported_answer_rate: number;
  coverage: number;
  selective_risk: number;
  avg_retrieval_latency_ms: number;
  avg_e2e_latency_ms: number;
}

export interface EvalPerQuestion {
  id: string;
  category: string;
  question: string;
  answerable: boolean;
  reference_answer: string;
  predicted_answer: string;
  retrieved_evidence: string[];
  retrieved_pages: Array<{ document: string; page: number; score: number }>;
  abstained: boolean;
  top_score: number;
  answer_correct: boolean;
  citation_correct: boolean;
  latency_ms: number;
  error: string | null;
}

export interface EvalReport {
  dataset_version: string;
  config: Record<string, unknown>;
  hardware_and_provenance?: Record<string, unknown>;
  is_simulated_patram: boolean;
  baseline: {
    pipeline_name: string;
    metrics: EvalMetrics;
    per_question: EvalPerQuestion[];
  };
  patram: {
    pipeline_name: string;
    metrics: EvalMetrics;
    per_question: EvalPerQuestion[];
  };
}
