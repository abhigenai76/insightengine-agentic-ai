/**
 * InsightEngine — Centralized Frontend API Client
 *
 * Encapsulates all interactions with live backend endpoints.
 * Automatically attaches credentials (HTTP-only cookies) and enforces type safety.
 */

import {
  AdminVerifyResponse,
  DecisionCreateRequest,
  DecisionDetail,
  DecisionSummary,
  DocumentItem,
  HealthStatus,
  IngestionRunItem,
  KnowledgeStats,
  PaginatedChunks,
  RetrieveResponse,
  RecommendationDetail,
  RecommendationSummary,
  ReportDetail,
  ReportSummary,
  SimulationCreateRequest,
  SimulationDetail,
  SimulationSummary,
  SourceItem,
  User,
  KnowledgeOverviewResponse,
  PaginatedKnowledgeChunksResponse,
  KnowledgeSearchResponse,
  PaginatedModelsResponse,
  PaginatedEpaResponse,
  PaginatedSafetyResponse,
  PaginatedComplaintsResponse,
  PaginatedRecallsResponse,
  PaginatedSalesResponse,
  PaginatedFinancialsResponse,
} from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

class ApiClient {
  private base: string;

  constructor(baseUrl: string) {
    this.base = baseUrl;
  }

  private async request<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<T> {
    const url = `${this.base}${endpoint}`;
    const headers = new Headers(options.headers || {});
    if (!headers.has("Accept")) {
      headers.set("Accept", "application/json");
    }

    const config: RequestInit = {
      ...options,
      headers,
      credentials: "include", // Transport HTTP-only cookies
      cache: "no-store",
    };

    const response = await fetch(url, config);

    if (!response.ok) {
      let detail = `HTTP ${response.status} ${response.statusText}`;
      try {
        const errorData = await response.json();
        if (errorData.detail) {
          detail = typeof errorData.detail === "string"
            ? errorData.detail
            : JSON.stringify(errorData.detail);
        }
      } catch {
        // Fallback to text status
      }
      throw new Error(detail);
    }

    return response.json();
  }

  /* ─── Health ───────────────────────────────────────────────────────── */
  async getHealth(): Promise<HealthStatus> {
    return this.request<HealthStatus>("/api/health");
  }

  /* ─── Auth ─────────────────────────────────────────────────────────── */
  async getCurrentUser(): Promise<User | null> {
    try {
      return await this.request<User>("/api/auth/me");
    } catch {
      return null;
    }
  }

  async verifyAdmin(): Promise<AdminVerifyResponse> {
    return this.request<AdminVerifyResponse>("/api/admin/verify");
  }

  /* ─── Knowledge Base ───────────────────────────────────────────────── */
  async getKnowledgeStats(): Promise<KnowledgeStats> {
    return this.request<KnowledgeStats>("/api/knowledge/stats");
  }

  async getKnowledgeSources(): Promise<SourceItem[]> {
    return this.request<SourceItem[]>("/api/knowledge/sources");
  }

  async getKnowledgeDocuments(): Promise<DocumentItem[]> {
    return this.request<DocumentItem[]>("/api/knowledge/documents");
  }

  async getKnowledgeChunks(
    documentId: string,
    page = 1,
    pageSize = 10
  ): Promise<PaginatedChunks> {
    const encodedId = encodeURIComponent(documentId);
    return this.request<PaginatedChunks>(
      `/api/knowledge/documents/${encodedId}/chunks?page=${page}&page_size=${pageSize}`
    );
  }

  async getIngestionRuns(): Promise<IngestionRunItem[]> {
    return this.request<IngestionRunItem[]>("/api/knowledge/runs");
  }

  async retrieveEvidence(
    query: string,
    role = "general",
    limit = 5
  ): Promise<RetrieveResponse> {
    return this.request<RetrieveResponse>("/api/knowledge/retrieve", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ query, role, limit }),
    });
  }
  async getKnowledgeRuns(): Promise<IngestionRunItem[]> {
    return this.getIngestionRuns();
  }

  /* ─── Phase 2F.9 Unified Knowledge Base Explorer ─────────────────────── */
  async getKnowledgeOverview(domain = "automotive_bev"): Promise<KnowledgeOverviewResponse> {
    return this.request<KnowledgeOverviewResponse>(
      `/api/knowledge/overview?domain=${encodeURIComponent(domain)}`
    );
  }

  async browseKnowledgeChunks(params: {
    domain?: string;
    page?: number;
    pageSize?: number;
    sourceId?: string;
    documentId?: string;
    provenance?: string;
    pageNumber?: number;
    q?: string;
  }): Promise<PaginatedKnowledgeChunksResponse> {
    const searchParams = new URLSearchParams();
    if (params.domain) searchParams.set("domain", params.domain);
    if (params.page) searchParams.set("page", params.page.toString());
    if (params.pageSize) searchParams.set("page_size", params.pageSize.toString());
    if (params.sourceId) searchParams.set("source_id", params.sourceId);
    if (params.documentId) searchParams.set("document_id", params.documentId);
    if (params.provenance) searchParams.set("provenance", params.provenance);
    if (params.pageNumber !== undefined && params.pageNumber !== null) {
      searchParams.set("page_number", params.pageNumber.toString());
    }
    if (params.q) searchParams.set("q", params.q);

    return this.request<PaginatedKnowledgeChunksResponse>(
      `/api/knowledge/chunks?${searchParams.toString()}`
    );
  }

  async searchKnowledge(
    domain: string,
    query: string,
    limit = 5,
    role = "general"
  ): Promise<KnowledgeSearchResponse> {
    const searchParams = new URLSearchParams({
      domain,
      q: query,
      limit: limit.toString(),
      role,
    });
    return this.request<KnowledgeSearchResponse>(
      `/api/knowledge/search?${searchParams.toString()}`
    );
  }

  async getAutomotiveModels(params?: {
    make?: string;
    segment?: string;
    isFocalCompany?: boolean;
    page?: number;
    pageSize?: number;
  }): Promise<PaginatedModelsResponse> {
    const sp = new URLSearchParams();
    if (params?.make) sp.set("make", params.make);
    if (params?.segment) sp.set("segment", params.segment);
    if (params?.isFocalCompany !== undefined) sp.set("is_focal_company", String(params.isFocalCompany));
    if (params?.page) sp.set("page", params.page.toString());
    if (params?.pageSize) sp.set("page_size", params.pageSize.toString());
    return this.request<PaginatedModelsResponse>(
      `/api/knowledge/automotive/models?${sp.toString()}`
    );
  }

  async getAutomotiveEpaConfigurations(params?: {
    modelId?: string;
    driveType?: string;
    page?: number;
    pageSize?: number;
  }): Promise<PaginatedEpaResponse> {
    const sp = new URLSearchParams();
    if (params?.modelId) sp.set("model_id", params.modelId);
    if (params?.driveType) sp.set("drive_type", params.driveType);
    if (params?.page) sp.set("page", params.page.toString());
    if (params?.pageSize) sp.set("page_size", params.pageSize.toString());
    return this.request<PaginatedEpaResponse>(
      `/api/knowledge/automotive/epa-configurations?${sp.toString()}`
    );
  }

  async getAutomotiveSafetyRatings(params?: {
    modelId?: string;
    page?: number;
    pageSize?: number;
  }): Promise<PaginatedSafetyResponse> {
    const sp = new URLSearchParams();
    if (params?.modelId) sp.set("model_id", params.modelId);
    if (params?.page) sp.set("page", params.page.toString());
    if (params?.pageSize) sp.set("page_size", params.pageSize.toString());
    return this.request<PaginatedSafetyResponse>(
      `/api/knowledge/automotive/safety-ratings?${sp.toString()}`
    );
  }

  async getAutomotiveComplaints(params?: {
    modelId?: string;
    temporalBracket?: string;
    isCy2023?: boolean;
    crash?: boolean;
    fire?: boolean;
    page?: number;
    pageSize?: number;
  }): Promise<PaginatedComplaintsResponse> {
    const sp = new URLSearchParams();
    if (params?.modelId) sp.set("model_id", params.modelId);
    if (params?.temporalBracket) sp.set("temporal_bracket", params.temporalBracket);
    if (params?.isCy2023 !== undefined) sp.set("is_cy2023", String(params.isCy2023));
    if (params?.crash !== undefined) sp.set("crash", String(params.crash));
    if (params?.fire !== undefined) sp.set("fire", String(params.fire));
    if (params?.page) sp.set("page", params.page.toString());
    if (params?.pageSize) sp.set("page_size", params.pageSize.toString());
    return this.request<PaginatedComplaintsResponse>(
      `/api/knowledge/automotive/complaints?${sp.toString()}`
    );
  }

  async getAutomotiveRecalls(params?: {
    modelId?: string;
    temporalBracket?: string;
    isCy2023?: boolean;
    parkIt?: boolean;
    ota?: boolean;
    page?: number;
    pageSize?: number;
  }): Promise<PaginatedRecallsResponse> {
    const sp = new URLSearchParams();
    if (params?.modelId) sp.set("model_id", params.modelId);
    if (params?.temporalBracket) sp.set("temporal_bracket", params.temporalBracket);
    if (params?.isCy2023 !== undefined) sp.set("is_cy2023", String(params.isCy2023));
    if (params?.parkIt !== undefined) sp.set("park_it", String(params.parkIt));
    if (params?.ota !== undefined) sp.set("over_the_air_update", String(params.ota));
    if (params?.page) sp.set("page", params.page.toString());
    if (params?.pageSize) sp.set("page_size", params.pageSize.toString());
    return this.request<PaginatedRecallsResponse>(
      `/api/knowledge/automotive/recalls?${sp.toString()}`
    );
  }

  async getAutomotiveSales(params?: {
    companyName?: string;
    modelId?: string;
    calendarYear?: number;
    periodType?: string;
    page?: number;
    pageSize?: number;
  }): Promise<PaginatedSalesResponse> {
    const sp = new URLSearchParams();
    if (params?.companyName) sp.set("company_name", params.companyName);
    if (params?.modelId) sp.set("model_id", params.modelId);
    if (params?.calendarYear) sp.set("calendar_year", params.calendarYear.toString());
    if (params?.periodType) sp.set("period_type", params.periodType);
    if (params?.page) sp.set("page", params.page.toString());
    if (params?.pageSize) sp.set("page_size", params.pageSize.toString());
    return this.request<PaginatedSalesResponse>(
      `/api/knowledge/automotive/sales?${sp.toString()}`
    );
  }

  async getAutomotiveFinancials(params?: {
    companyName?: string;
    ticker?: string;
    fiscalYear?: number;
    disclosureScope?: string;
    page?: number;
    pageSize?: number;
  }): Promise<PaginatedFinancialsResponse> {
    const sp = new URLSearchParams();
    if (params?.companyName) sp.set("company_name", params.companyName);
    if (params?.ticker) sp.set("ticker", params.ticker);
    if (params?.fiscalYear) sp.set("fiscal_year", params.fiscalYear.toString());
    if (params?.disclosureScope) sp.set("disclosure_scope", params.disclosureScope);
    if (params?.page) sp.set("page", params.page.toString());
    if (params?.pageSize) sp.set("page_size", params.pageSize.toString());
    return this.request<PaginatedFinancialsResponse>(
      `/api/knowledge/automotive/financials?${sp.toString()}`
    );
  }

  /* ─── Decisions (Phase 3A) ─────────────────────────────────────────── */
  async createDecision(
    payload: DecisionCreateRequest
  ): Promise<DecisionSummary> {
    return this.request<DecisionSummary>("/api/decisions", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    });
  }

  async getDecisions(): Promise<DecisionSummary[]> {
    return this.request<DecisionSummary[]>("/api/decisions");
  }

  async getDecision(id: string): Promise<DecisionDetail> {
    const encodedId = encodeURIComponent(id);
    return this.request<DecisionDetail>(`/api/decisions/${encodedId}`);
  }

  /* ─── Simulations (Phase 4) ───────────────────────────────────────── */
  async createSimulation(
    payload: SimulationCreateRequest
  ): Promise<SimulationDetail> {
    return this.request<SimulationDetail>("/api/simulations", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    });
  }

  async getSimulations(decisionId?: string): Promise<SimulationSummary[]> {
    const query = decisionId ? `?decision_id=${encodeURIComponent(decisionId)}` : "";
    return this.request<SimulationSummary[]>(`/api/simulations${query}`);
  }

  async getSimulation(id: string): Promise<SimulationDetail> {
    const encodedId = encodeURIComponent(id);
    return this.request<SimulationDetail>(`/api/simulations/${encodedId}`);
  }

  async runSimulation(id: string): Promise<SimulationDetail> {
    const encodedId = encodeURIComponent(id);
    return this.request<SimulationDetail>(`/api/simulations/${encodedId}/run`, {
      method: "POST",
    });
  }

  async deleteSimulation(id: string): Promise<{ status: string; message: string; simulation_id: string }> {
    const encodedId = encodeURIComponent(id);
    return this.request<{ status: string; message: string; simulation_id: string }>(
      `/api/simulations/${encodedId}`,
      {
        method: "DELETE",
      }
    );
  }

  /* ─── Recommendations (Phase 5) ───────────────────────────────────── */
  async synthesizeRecommendation(
    decisionId: string,
    modelVersion = "v1.0-deterministic"
  ): Promise<RecommendationDetail> {
    const encodedId = encodeURIComponent(decisionId);
    return this.request<RecommendationDetail>(
      `/api/decisions/${encodedId}/recommendation`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ model_version: modelVersion }),
      }
    );
  }

  async getRecommendation(decisionId: string): Promise<RecommendationDetail> {
    const encodedId = encodeURIComponent(decisionId);
    return this.request<RecommendationDetail>(
      `/api/decisions/${encodedId}/recommendation`
    );
  }

  /* ─── Executive Decision Reports (Phase 6) ────────────────────────── */
  async generateReport(decisionId: string, title?: string): Promise<ReportDetail> {
    const encodedId = encodeURIComponent(decisionId);
    return this.request<ReportDetail>(`/api/decisions/${encodedId}/reports`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(title ? { title } : {}),
    });
  }

  async getReports(decisionId?: string): Promise<ReportSummary[]> {
    const query = decisionId ? `?decision_id=${encodeURIComponent(decisionId)}` : "";
    return this.request<ReportSummary[]>(`/api/reports${query}`);
  }

  async getDecisionReports(decisionId: string): Promise<ReportSummary[]> {
    const encodedId = encodeURIComponent(decisionId);
    return this.request<ReportSummary[]>(`/api/decisions/${encodedId}/reports`);
  }

  async getReport(reportId: string): Promise<ReportDetail> {
    const encodedId = encodeURIComponent(reportId);
    return this.request<ReportDetail>(`/api/reports/${encodedId}`);
  }

  async downloadReportPdf(reportId: string): Promise<Blob> {
    const encodedId = encodeURIComponent(reportId);
    const url = `${this.base}/api/reports/${encodedId}/pdf`;
    const response = await fetch(url, {
      credentials: "include",
      cache: "no-store",
    });
    if (!response.ok) {
      throw new Error(`Failed to download PDF: HTTP ${response.status} ${response.statusText}`);
    }
    return response.blob();
  }

  async deleteReport(reportId: string): Promise<{ status: string; message: string }> {
    const encodedId = encodeURIComponent(reportId);
    return this.request<{ status: string; message: string }>(`/api/reports/${encodedId}`, {
      method: "DELETE",
    });
  }
}

export const api = new ApiClient(API_BASE);

