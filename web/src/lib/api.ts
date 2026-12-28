import type {
  AskResponse,
  CompareResponse,
  DashboardStats,
  DocumentDetail,
  DocumentSummary,
  DocumentUploadResponse,
  EvalReport,
  HealthResponse,
  QueryHistoryItem,
} from "./types";

export const API_BASE_URL = (
  process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000"
).replace(/\/$/, "");

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function requestJson<T>(
  path: string,
  options: RequestInit = {},
  timeoutMs = 30000
): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const res = await fetch(`${API_BASE_URL}${path}`, {
      ...options,
      signal: controller.signal,
      headers: {
        ...(options.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
        ...options.headers,
      },
    });
    if (!res.ok) {
      let detail = `HTTP ${res.status}`;
      try {
        const err = await res.json();
        detail = err.detail || detail;
      } catch {
        // ignore non-json error body
      }
      throw new ApiError(detail, res.status);
    }
    if (res.status === 204) {
      return undefined as T;
    }
    return (await res.json()) as T;
  } finally {
    clearTimeout(timer);
  }
}

export const api = {
  health: () => requestJson<HealthResponse>("/api/v1/health", {}, 10000),
  dashboardStats: () => requestJson<DashboardStats>("/api/v1/dashboard/stats"),
  listDocuments: () => requestJson<DocumentSummary[]>("/api/v1/documents"),
  getDocument: (id: string) => requestJson<DocumentDetail>(`/api/v1/documents/${id}`),
  pageImageUrl: (id: string, pageNumber: number) =>
    `${API_BASE_URL}/api/v1/documents/${id}/pages/${pageNumber}/image`,
  uploadDocument: (file: File, collection = "default") => {
    const form = new FormData();
    form.append("file", file);
    form.append("collection", collection);
    return requestJson<DocumentUploadResponse>(
      "/api/v1/documents/upload",
      { method: "POST", body: form },
      120000
    );
  },
  reprocessDocument: (id: string) =>
    requestJson<DocumentSummary>(`/api/v1/documents/${id}/reprocess`, { method: "POST" }, 120000),
  deleteDocument: (id: string) =>
    requestJson<void>(`/api/v1/documents/${id}`, { method: "DELETE" }),
  ask: (payload: {
    question: string;
    document_ids?: string[];
    collection?: string | null;
    top_k?: number;
  }) =>
    requestJson<AskResponse>(
      "/api/v1/ask",
      { method: "POST", body: JSON.stringify(payload) },
      60000
    ),
  askHistory: (limit = 20) =>
    requestJson<QueryHistoryItem[]>(`/api/v1/ask/history?limit=${limit}`),
  compare: (payload: { topic: string; document_ids: string[] }) =>
    requestJson<CompareResponse>(
      "/api/v1/compare",
      { method: "POST", body: JSON.stringify(payload) },
      60000
    ),
  runEvaluation: () =>
    requestJson<EvalReport>("/api/v1/evaluation/run", { method: "POST" }, 120000),
  savedEvaluationReports: () =>
    requestJson<{ fixture_report: EvalReport | null; live_report: EvalReport | null }>(
      "/api/v1/evaluation/reports"
    ),
};
