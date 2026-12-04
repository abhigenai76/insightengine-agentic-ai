/**
 * InsightEngine — Core TypeScript Type Definitions
 *
 * Categorized into:
 * 1. Live Backend Models (Auth, Health, Knowledge Base, Provenance)
 * 2. Provisional Contracts for Future Phases (Decisions, Agents, Simulation, Reports)
 */

/* ─── 1. Live Backend Models ─────────────────────────────────────────── */

export interface User {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  role: "USER" | "ADMIN" | "ANALYST" | "EXECUTIVE" | string;
  is_active: boolean;
  created_at: string;
  last_login_at?: string | null;
}

export interface HealthStatus {
  status: string;
  service: string;
  environment: string;
  version: string;
}

export interface KnowledgeStats {
  total_sources: number;
  total_documents: number;
  total_chunks: number;
  total_sales_records: number;
  total_products: number;
  total_reviews: number;
  total_financial_metrics: number;
  embedding_provider: string;
  embedding_model: string;
  embedding_dimension: number;
  total_qdrant_points: number;
  total_synthetic_records: number;
  qdrant_collection_name: string;
  provenance_breakdown: Record<string, number>;
  ingestion_status: string;
  raw_file_sha256?: string | null;
}

export interface SourceItem {
  source_id: string;
  source_name: string;
  publisher: string;
  source_type: string;
  provenance_class: string;
  status: string;
  source_url: string;
  description?: string | null;
  actually_ingested: boolean;
}

export interface DocumentItem {
  document_id: string;
  source_id: string;
  title: string;
  document_type: string;
  file_format: string;
  page_count: number;
  domain: string;
  provenance_class: string;
  chunk_count: number;
  raw_file_sha256?: string | null;
  raw_file_path?: string | null;
}

export interface ChunkItem {
  chunk_id: string;
  document_id: string;
  source_id: string;
  chunk_index: number;
  page_number?: number | null;
  text_content: string;
  token_count: number;
  provenance_class: string;
  domain: string;
  content_hash?: string | null;
  has_vector: boolean;
}

export interface PaginatedChunks {
  document_id: string;
  page: number;
  page_size: number;
  total_chunks: number;
  total_pages: number;
  chunks: ChunkItem[];
}

export interface IngestionRunItem {
  run_id: string;
  source_id: string;
  status: string;
  records_processed: number;
  chunks_created: number;
  started_at?: string | null;
  completed_at?: string | null;
  error_message?: string | null;
}

export interface EvidenceItem {
  chunk_id: string;
  document_id: string;
  source_id: string;
  text: string;
  page_number?: number | null;
  relevance_score: number;
  provenance_class: string;
  domain: string;
  title?: string | null;
  citation: string;
}

export interface RetrieveResponse {
  query: string;
  role: string;
  count: number;
  evidence: EvidenceItem[];
}

export interface AdminVerifyResponse {
  status: string;
  message: string;
  admin_user: User;
}

/* ─── 2. Provisional Contracts for Future Implementation Stages ───────── */

export type DecisionPriority = "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";

export interface DecisionObjective {
  title: string;
  business_question: string;
  primary_objective: string;
  department: string;
  priority: DecisionPriority;
}

export interface DecisionContext {
  product_category?: string;
  target_market?: string;
  time_horizon?: string;
  target_customer_segment?: string;
  constraints?: string;
}

export interface StrategicOptions {
  current_baseline: string;
  proposed_strategy: string;
  alternative_options?: string;
}

export interface DecisionRequest {
  objective: DecisionObjective;
  context: DecisionContext;
  options: StrategicOptions;
  selected_agents: string[];
}

export type AnalysisStatus = "DRAFT" | "QUEUED" | "IN_PROGRESS" | "COMPLETED" | "FAILED";

export interface AnalysisRecord {
  id: string;
  title: string;
  department: string;
  priority: DecisionPriority;
  status: AnalysisStatus;
  progress_pct: number;
  created_at: string;
  owner_email: string;
}

export type AgentName =
  | "CEO Planning Agent"
  | "Market Intelligence Agent"
  | "Customer Behavior Agent"
  | "Competitor Intelligence Agent"
  | "Finance Analysis Agent"
  | "Recommendation Agent";

export interface AgentWorkstream {
  name: AgentName;
  role: string;
  purpose: string;
  status: "PENDING" | "RUNNING" | "COMPLETED" | "NOT_CONNECTED";
  evidence_count: number;
  last_updated?: string;
  findings_summary?: string;
}

export interface ConfidenceScore {
  overall_score: number; // 0 - 100
  data_quality_factor: number;
  evidence_coverage_factor: number;
  agent_agreement_factor: number;
  uncertainty_deduction: number;
  methodology_notes: string;
}

export interface RecommendationRecord {
  id: string;
  decision_id: string;
  primary_recommendation: string;
  strategic_rationale: string;
  alternative_strategy?: string;
  trade_offs: string[];
  key_risks: string[];
  confidence: ConfidenceScore;
  evidence: EvidenceItem[];
  created_at: string;
}

export interface SimulationInputItem {
  id: string;
  variable_name: string;
  baseline_value?: number | null;
  assumed_value: number;
  unit: string;
  source_type: string;
  rationale?: string | null;
}

export interface SimulationResultItem {
  id: string;
  metric_name: string;
  baseline_value?: number | null;
  simulated_value: number;
  delta_value: number;
  delta_percent?: number | null;
  formula: string;
  provenance: string;
}

export interface SimulationCreateInput {
  variable_name: string;
  assumed_value: number;
  unit: string;
  baseline_value?: number | null;
  source_type?: string;
  rationale?: string | null;
}

export interface SimulationCreateRequest {
  decision_id: string;
  name: string;
  description?: string | null;
  base_currency?: string;
  inputs: SimulationCreateInput[];
}

export interface SimulationSummary {
  id: string;
  decision_id: string;
  user_id: string;
  name: string;
  description?: string | null;
  status: string;
  base_currency: string;
  created_at: string;
  updated_at: string;
  input_count: number;
  result_count: number;
}

export interface SimulationDetail {
  id: string;
  decision_id: string;
  user_id: string;
  name: string;
  description?: string | null;
  status: string;
  base_currency: string;
  created_at: string;
  updated_at: string;
  inputs: SimulationInputItem[];
  results: SimulationResultItem[];
  baseline_citation?: string | null;
  baseline_revenue?: number | null;
  baseline_operating_income?: number | null;
  baseline_operating_expense?: number | null;
  baseline_operating_margin?: number | null;
  validation_notes?: string[];
  disclaimer: string;
}

export interface SimulationParameters {
  price_change_pct: number;
  marketing_spend_pct: number;
  volume_elasticity_factor: number;
  cost_inflation_pct: number;
  expansion_new_stores_count: number;
}

export interface SimulationScenario {
  id: string;
  name: string;
  baseline_name: string;
  parameters: SimulationParameters;
  status: "PENDING" | "CALCULATED";
}

export interface ExecutiveReportSection {
  title: string;
  content: string;
  agent_source?: string;
  provenance_classes?: string[];
}

export interface ExecutiveReport {
  id: string;
  decision_title: string;
  created_at: string;
  generated_by: string;
  status: "DRAFT" | "FINAL";
  confidence: ConfidenceScore;
  sections: ExecutiveReportSection[];
}

/* ─── 3. Phase 3A Live Decision Models ────────────────────────────────── */

export interface AgentExecution {
  id: string;
  agent_name: string;
  status: string;
  started_at?: string | null;
  completed_at?: string | null;
  structured_output?: Record<string, any> | null;
  error_message?: string | null;
}

export interface DecisionSummary {
  id: string;
  user_id: string;
  title: string;
  business_question: string;
  objective: string;
  department: string;
  priority: string;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface DecisionDetail extends DecisionSummary {
  context?: string | null;
  constraints?: string | null;
  execution_records: AgentExecution[];
  citations: string[];
  findings: Record<string, any>;
}

export interface DecisionCreateRequest {
  title: string;
  business_question: string;
  objective: string;
  department?: string;
  priority?: string;
  domain?: string;
  context?: string;
  constraints?: string;
  active_agents?: string[];
  options?: Array<{ id: string; name: string; desc: string }>;
  selected_agents?: string[];
}

/* ─── 4. Phase 5 Recommendation & Decision Synthesis Models ─────────── */

export interface RecommendationCriterionResult {
  id: string;
  criterion_name: string;
  weight: number;
  raw_score: number;
  weighted_score: number;
  calculation: string;
  input_evidence: string;
  provenance: string;
}

export interface RecommendationRisk {
  id: string;
  risk_id: string;
  category: string;
  description: string;
  severity: "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";
  evidence: string;
  mitigation: string;
  evidence_gap?: string | null;
}

export interface RecommendationEvidence {
  id: string;
  chunk_id?: string | null;
  source_id: string;
  citation: string;
  domain: string;
  provenance_class: string;
  relevance_note?: string | null;
}

export interface RecommendationOption {
  id: string;
  option_id: string;
  title: string;
  description: string;
  rationale: string;
  is_recommended: boolean;
  rank: number;
  composite_score: number | null;
  score_status?: string;
  score_reason?: string | null;
  required_actions: string[];
  financial_implications: Record<string, any>;
  customer_implications?: string | null;
  market_implications?: string | null;
  competitor_implications?: string | null;
  operational_risks: string[];
  assumptions: string[];
  evidence_gaps: string[];
  simulation_reference?: Record<string, any> | null;
  criterion_results: RecommendationCriterionResult[];
}

export interface RecommendationDetail {
  id: string;
  decision_id: string;
  user_id: string;
  recommended_option_id?: string | null;
  recommendation_summary: string;
  methodology_version: string;
  confidence_level: string;
  confidence_score: number;
  evidence_coverage_pct: number;
  score_status?: string;
  score_reason?: string | null;
  supporting_factors: string[];
  counterarguments: string[];
  assumptions: string[];
  evidence_gaps: string[];
  uncertainties: string[];
  created_at: string;
  updated_at: string;
  options: RecommendationOption[];
  risks: RecommendationRisk[];
  evidence_items: RecommendationEvidence[];
  disclaimer: string;
}

export interface RecommendationSummary {
  id: string;
  decision_id: string;
  user_id: string;
  status: string;
  confidence_level: string;
  confidence_score: number;
  evidence_coverage_pct: number;
  methodology_version: string;
  created_at: string;
  updated_at: string;
  option_count: number;
  risk_count: number;
  evidence_count: number;
}

/* ─── 4. Executive Decision Reports (Phase 6) ─────────────────────────── */

export interface ReportSection {
  section_number: number;
  title: string;
  provenance_class: string;
  content: string;
  data?: Record<string, any> | null;
  citations?: Array<Record<string, any>> | null;
  disclaimer?: string | null;
}

export interface ReportSummary {
  id: string;
  decision_id: string;
  user_id: string;
  title: string;
  status: string;
  report_version: number;
  generated_at: string;
  created_at: string;
  updated_at: string;
  pdf_available: boolean;
  confidence_score?: number | null;
  evidence_coverage_pct?: number | null;
}

export interface ReportDetail {
  id: string;
  decision_id: string;
  user_id: string;
  title: string;
  status: string;
  report_version: number;
  generated_at: string;
  created_at: string;
  updated_at: string;
  sections: ReportSection[];
  metadata_info: Record<string, any>;
  pdf_available: boolean;
}

export interface ReportMetadata {
  confidence_score: number;
  confidence_level: string;
  evidence_coverage_pct: number;
  methodology_version: string;
  recommended_option_id?: string | null;
}

/* ─── 5. Unified Knowledge Base Explorer (Phase 2F.9) ─────────────────── */

export interface KnowledgeOverviewResponse {
  domain: string;
  configured_industry?: string;
  registered_sources_count?: number;
  registered_source_count?: number;
  registered_source_documents_count?: number;
  registered_document_count?: number;
  documents_with_chunks_count?: number;
  total_document_chunks?: number;
  narrative_source_count?: number;
  structured_only_source_count?: number;
  qdrant_collection_name: string;
  qdrant_points_count?: number | null;
  qdrant_point_count?: number | null;
  qdrant_status: string;
  structured_records: Record<string, number>;
  provenance_breakdown: Record<string, number>;
  source_types_breakdown?: Record<string, number>;
  last_ingestion_time?: string | null;
  last_ingested_at?: string | null;
  ingestion_status?: string;
  architecture_explanation: {
    source_documents: string;
    vectorized_chunks: string;
    qdrant_points: string;
    structured_only_data: string;
  };
}

export interface KnowledgeChunkItem {
  chunk_id: string;
  document_id: string;
  source_id: string;
  source_title: string;
  chunk_index: number;
  page_number?: number | null;
  text_content: string;
  token_count: number;
  provenance_class: string;
  domain: string;
  industry: string;
  qdrant_point_id?: string | null;
  vector_indexed: boolean;
}

export interface PaginatedKnowledgeChunksResponse {
  domain: string;
  page: number;
  page_size: number;
  total_chunks: number;
  total_pages: number;
  chunks: KnowledgeChunkItem[];
}

export interface KnowledgeSearchResultItem {
  chunk_id: string;
  document_id: string;
  source_id: string;
  source_title: string;
  text_content: string;
  citation: string;
  similarity_score: number;
  provenance_class: string;
  page_number?: number | null;
  domain: string;
  industry: string;
  metadata?: Record<string, unknown>;
}

export interface KnowledgeSearchResponse {
  query: string;
  domain: string;
  collection_name: string;
  role: string;
  retrieved_count: number;
  results: KnowledgeSearchResultItem[];
}

export interface AutomotiveModelItem {
  model_id: string;
  make: string;
  model_name: string;
  model_year: number;
  segment: string;
  is_focal_company: boolean;
  powertrain_type: string;
  source_id: string;
  provenance_class: string;
}

export interface PaginatedModelsResponse {
  total_records: number;
  page: number;
  page_size: number;
  total_pages: number;
  records: AutomotiveModelItem[];
}

export interface AutomotiveEpaItem {
  epa_id: string;
  model_id: string;
  configuration_name: string;
  drive_type: string;
  battery_capacity_kwh?: number | null;
  epa_range_miles?: number | null;
  city_mpge?: number | null;
  highway_mpge?: number | null;
  combined_mpge?: number | null;
  source_id: string;
  provenance_class: string;
}

export interface PaginatedEpaResponse {
  total_records: number;
  page: number;
  page_size: number;
  total_pages: number;
  records: AutomotiveEpaItem[];
}

export interface AutomotiveSafetyItem {
  rating_id: string;
  model_id: string;
  source_id: string;
  nhtsa_vehicle_id: number;
  variant_description: string;
  overall_rating?: string | null;
  rollover_rating?: string | null;
  rollover_possibility?: number | null;
  provenance_class: string;
}

export interface PaginatedSafetyResponse {
  total_records: number;
  page: number;
  page_size: number;
  total_pages: number;
  records: AutomotiveSafetyItem[];
}

export interface AutomotiveComplaintItem {
  complaint_id: string;
  odi_number: number;
  model_id: string;
  source_id: string;
  filing_date?: string | null;
  incident_date?: string | null;
  is_cy2023_event: boolean;
  temporal_bracket: string;
  components: string;
  summary: string;
  crash: boolean;
  fire: boolean;
  number_of_injuries: number;
  number_of_deaths: number;
  provenance_class: string;
}

export interface PaginatedComplaintsResponse {
  total_records: number;
  page: number;
  page_size: number;
  total_pages: number;
  cy2023_historical_count: number;
  retrospective_lifecycle_count: number;
  records: AutomotiveComplaintItem[];
}

export interface AutomotiveRecallItem {
  recall_id: string;
  nhtsa_campaign_number: string;
  model_id: string;
  source_id: string;
  report_received_date?: string | null;
  is_cy2023_event: boolean;
  temporal_bracket: string;
  component: string;
  summary: string;
  consequence: string;
  remedy?: string | null;
  park_it: boolean;
  park_outside: boolean;
  over_the_air_update: boolean;
  provenance_class: string;
}

export interface PaginatedRecallsResponse {
  total_records: number;
  page: number;
  page_size: number;
  total_pages: number;
  park_it_count: number;
  records: AutomotiveRecallItem[];
}

export interface AutomotiveSalesItem {
  metric_id: string;
  company_name: string;
  model_id?: string | null;
  reporting_period: string;
  period_type: string;
  calendar_year: number;
  metric_name: string;
  metric_value: number;
  metric_unit: string;
  disclosure_level: string;
  is_model_specific: boolean;
  source_id: string;
  provenance_class: string;
}

export interface PaginatedSalesResponse {
  total_records: number;
  page: number;
  page_size: number;
  total_pages: number;
  records: AutomotiveSalesItem[];
}

export interface AutomotiveFinancialItem {
  metric_id: string;
  company_name: string;
  ticker: string;
  fiscal_year: number;
  reporting_period: string;
  disclosure_scope: string;
  revenue_million_usd?: number | null;
  net_income_million_usd?: number | null;
  ebit_or_operating_income_million_usd?: number | null;
  capital_expenditures_million_usd?: number | null;
  wholesale_units_thousands?: number | null;
  source_id: string;
  provenance_class: string;
}

export interface PaginatedFinancialsResponse {
  total_records: number;
  page: number;
  page_size: number;
  total_pages: number;
  records: AutomotiveFinancialItem[];
}

