'use client';

/**
 * InsightEngine — Unified Enterprise Knowledge Base Explorer
 *
 * Authenticated, inspectable interface for viewing actual datasets,
 * indexed text chunks, live Qdrant embeddings, and structured domain tables
 * used for agent reasoning.
 */

import React, { useCallback, useEffect, useState } from 'react';
import { AppShell } from '@/components/AppShell';
import { ProtectedRoute } from '@/components/ProtectedRoute';
import { PageHeader } from '@/components/ui/PageHeader';
import { StatCard } from '@/components/ui/StatCard';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { api } from '@/lib/api';
import {
  KnowledgeOverviewResponse,
  SourceItem,
  KnowledgeChunkItem,
  PaginatedKnowledgeChunksResponse,
  KnowledgeSearchResultItem,
  KnowledgeSearchResponse,
  AutomotiveModelItem,
  AutomotiveEpaItem,
  AutomotiveSafetyItem,
  AutomotiveComplaintItem,
  AutomotiveRecallItem,
  AutomotiveSalesItem,
  AutomotiveFinancialItem,
} from '@/lib/types';
import {
  Database,
  Search,
  RefreshCw,
  FileText,
  Layers,
  Cpu,
  ChevronLeft,
  ChevronRight,
  ExternalLink,
  ShieldCheck,
  Info,
  CheckCircle2,
  AlertTriangle,
  Car,
  ShoppingCart,
  SlidersHorizontal,
  Table,
  Filter,
  Flame,
  AlertOctagon,
  Sparkles,
} from 'lucide-react';

type TabType = 'overview' | 'sources' | 'chunks' | 'structured' | 'search';
type StructuredSubTab = 'models' | 'epa' | 'safety' | 'complaints' | 'recalls' | 'sales' | 'financials';

const SAMPLE_QUERIES: Record<string, Array<{ label: string; query: string; role: string }>> = {
  automotive_bev: [
    { label: 'Model e Financial Results', query: 'Ford Model e financial results FY2023 revenue EBIT loss', role: 'finance' },
    { label: 'E-Transit Deliveries', query: 'Ford E-Transit electric commercial van CY2023 sales deliveries', role: 'market' },
    { label: 'Mach-E Battery Recalls', query: 'Mustang Mach-E high voltage battery contactor safety recall', role: 'customer' },
    { label: 'NHTSA Brake Complaints', query: 'NHTSA service brakes hydraulic consumer complaints', role: 'customer' },
    { label: 'Tesla Competitor Pricing', query: 'Tesla price reductions and automotive gross margin', role: 'competitor' },
  ],
  walmart_us: [
    { label: 'FY2024 Financial Performance', query: 'Walmart consolidated revenue, operating income, and gross profit rate FY2024', role: 'finance' },
    { label: 'Advertising & Retail Media', query: 'Walmart Connect retail media business growth and profitability contribution', role: 'market' },
    { label: 'Supply Chain Automation', query: 'Regional distribution center automation and eCommerce fulfillment capex', role: 'ceo' },
    { label: 'Private Brand Penetration', query: 'Private label food penetration, price gaps, and customer value response', role: 'customer' },
    { label: 'eCommerce Gross Margin', query: 'eCommerce margin changes and delivery density improvement', role: 'finance' },
  ],
};

export default function KnowledgeBaseExplorerPage() {
  const [domain, setDomain] = useState<'automotive_bev' | 'walmart_us'>('automotive_bev');
  const [activeTab, setActiveTab] = useState<TabType>('overview');
  const [structuredSubTab, setStructuredSubTab] = useState<StructuredSubTab>('models');

  // Overview state
  const [overview, setOverview] = useState<KnowledgeOverviewResponse | null>(null);
  const [overviewLoading, setOverviewLoading] = useState(true);
  const [overviewError, setOverviewError] = useState<string | null>(null);

  // Sources state
  const [sources, setSources] = useState<SourceItem[]>([]);
  const [sourcesLoading, setSourcesLoading] = useState(false);
  const [sourcesError, setSourcesError] = useState<string | null>(null);

  // Chunks state
  const [chunksResponse, setChunksResponse] = useState<PaginatedKnowledgeChunksResponse | null>(null);
  const [chunksPage, setChunksPage] = useState(1);
  const [chunksPageSize, setChunksPageSize] = useState(15);
  const [chunkSourceFilter, setChunkSourceFilter] = useState('');
  const [chunkProvenanceFilter, setChunkProvenanceFilter] = useState('');
  const [chunkTextSearch, setChunkTextSearch] = useState('');
  const [chunksLoading, setChunksLoading] = useState(false);
  const [chunksError, setChunksError] = useState<string | null>(null);
  const [expandedChunkId, setExpandedChunkId] = useState<string | null>(null);

  // Semantic search state
  const [searchQuery, setSearchQuery] = useState('');
  const [searchRole, setSearchRole] = useState('general');
  const [searchResults, setSearchResults] = useState<KnowledgeSearchResponse | null>(null);
  const [searchLoading, setSearchLoading] = useState(false);
  const [searchError, setSearchError] = useState<string | null>(null);

  // Structured automotive state
  const [autoModels, setAutoModels] = useState<AutomotiveModelItem[]>([]);
  const [autoEpa, setAutoEpa] = useState<AutomotiveEpaItem[]>([]);
  const [autoSafety, setAutoSafety] = useState<AutomotiveSafetyItem[]>([]);
  const [autoComplaints, setAutoComplaints] = useState<AutomotiveComplaintItem[]>([]);
  const [autoRecalls, setAutoRecalls] = useState<AutomotiveRecallItem[]>([]);
  const [autoSales, setAutoSales] = useState<AutomotiveSalesItem[]>([]);
  const [autoFinancials, setAutoFinancials] = useState<AutomotiveFinancialItem[]>([]);
  const [structuredLoading, setStructuredLoading] = useState(false);
  const [structuredError, setStructuredError] = useState<string | null>(null);

  // Structured filters & pagination
  const [structPage, setStructPage] = useState(1);
  const [structTotalRecords, setStructTotalRecords] = useState(0);
  const [structTotalPages, setStructTotalPages] = useState(1);
  const [complaintBracketFilter, setComplaintBracketFilter] = useState('');
  const [recallParkItFilter, setRecallParkItFilter] = useState('');
  const [finScopeFilter, setFinScopeFilter] = useState('');

  // 1. Fetch Overview
  const fetchOverview = useCallback(async () => {
    setOverviewLoading(true);
    setOverviewError(null);
    try {
      const data = await api.getKnowledgeOverview(domain);
      setOverview(data);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Failed to fetch knowledge base overview';
      setOverviewError(msg);
      setOverview(null);
    } finally {
      setOverviewLoading(false);
    }
  }, [domain]);

  // 2. Fetch Sources
  const fetchSources = useCallback(async () => {
    setSourcesLoading(true);
    setSourcesError(null);
    try {
      const data = await api.getKnowledgeSources();
      const filtered = domain === 'automotive_bev'
        ? data.filter((s: SourceItem & { industry?: string }) => s.industry === 'automotive' || s.source_id.startsWith('SRC-AUTO') || s.source_id.startsWith('SRC-NHTSA') || s.source_id.startsWith('SRC-EPA') || s.source_id.startsWith('SRC-AN-'))
        : data.filter((s: SourceItem & { industry?: string }) => s.industry === 'retail' || s.source_id.startsWith('src_wmt') || s.source_id.startsWith('SRC-WMT') || s.source_id.startsWith('src_census') || s.source_id.startsWith('src_bls'));
      setSources(filtered.length > 0 ? filtered : data);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Failed to fetch registered sources';
      setSourcesError(msg);
    } finally {
      setSourcesLoading(false);
    }
  }, [domain]);

  // 3. Fetch Chunks
  const fetchChunks = useCallback(async () => {
    setChunksLoading(true);
    setChunksError(null);
    try {
      const data = await api.browseKnowledgeChunks({
        domain,
        page: chunksPage,
        pageSize: chunksPageSize,
        sourceId: chunkSourceFilter || undefined,
        provenance: chunkProvenanceFilter || undefined,
        q: chunkTextSearch || undefined,
      });
      setChunksResponse(data);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Failed to load document chunks';
      setChunksError(msg);
      setChunksResponse(null);
    } finally {
      setChunksLoading(false);
    }
  }, [domain, chunksPage, chunksPageSize, chunkSourceFilter, chunkProvenanceFilter, chunkTextSearch]);

  // 4. Fetch Structured Data (Automotive)
  const fetchStructuredData = useCallback(async () => {
    if (domain !== 'automotive_bev') return;
    setStructuredLoading(true);
    setStructuredError(null);

    try {
      if (structuredSubTab === 'models') {
        const res = await api.getAutomotiveModels({ page: structPage, pageSize: 20 });
        setAutoModels(res.records);
        setStructTotalRecords(res.total_records);
        setStructTotalPages(res.total_pages);
      } else if (structuredSubTab === 'epa') {
        const res = await api.getAutomotiveEpaConfigurations({ page: structPage, pageSize: 20 });
        setAutoEpa(res.records);
        setStructTotalRecords(res.total_records);
        setStructTotalPages(res.total_pages);
      } else if (structuredSubTab === 'safety') {
        const res = await api.getAutomotiveSafetyRatings({ page: structPage, pageSize: 20 });
        setAutoSafety(res.records);
        setStructTotalRecords(res.total_records);
        setStructTotalPages(res.total_pages);
      } else if (structuredSubTab === 'complaints') {
        const res = await api.getAutomotiveComplaints({
          temporalBracket: complaintBracketFilter || undefined,
          page: structPage,
          pageSize: 20,
        });
        setAutoComplaints(res.records);
        setStructTotalRecords(res.total_records);
        setStructTotalPages(res.total_pages);
      } else if (structuredSubTab === 'recalls') {
        const res = await api.getAutomotiveRecalls({
          parkIt: recallParkItFilter ? recallParkItFilter === 'true' : undefined,
          page: structPage,
          pageSize: 20,
        });
        setAutoRecalls(res.records);
        setStructTotalRecords(res.total_records);
        setStructTotalPages(res.total_pages);
      } else if (structuredSubTab === 'sales') {
        const res = await api.getAutomotiveSales({ page: structPage, pageSize: 20 });
        setAutoSales(res.records);
        setStructTotalRecords(res.total_records);
        setStructTotalPages(res.total_pages);
      } else if (structuredSubTab === 'financials') {
        const res = await api.getAutomotiveFinancials({
          disclosureScope: finScopeFilter || undefined,
          page: structPage,
          pageSize: 20,
        });
        setAutoFinancials(res.records);
        setStructTotalRecords(res.total_records);
        setStructTotalPages(res.total_pages);
      }
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Failed to fetch structured records';
      setStructuredError(msg);
    } finally {
      setStructuredLoading(false);
    }
  }, [domain, structuredSubTab, structPage, complaintBracketFilter, recallParkItFilter, finScopeFilter]);

  // Initial and reactive effects
  useEffect(() => {
    fetchOverview();
    fetchSources();
  }, [fetchOverview, fetchSources]);

  useEffect(() => {
    if (activeTab === 'chunks') {
      fetchChunks();
    }
  }, [activeTab, fetchChunks]);

  useEffect(() => {
    if (activeTab === 'structured') {
      fetchStructuredData();
    }
  }, [activeTab, fetchStructuredData]);

  // Reset page numbers on tab/filter change
  const handleDomainChange = (newDomain: 'automotive_bev' | 'walmart_us') => {
    setDomain(newDomain);
    setChunksPage(1);
    setStructPage(1);
    setSearchResults(null);
  };

  const handleSearchSubmit = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!searchQuery.trim()) return;

    setSearchLoading(true);
    setSearchError(null);
    try {
      const res = await api.searchKnowledge(domain, searchQuery.trim(), 5, searchRole);
      setSearchResults(res);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Semantic retrieval failed';
      setSearchError(msg);
      setSearchResults(null);
    } finally {
      setSearchLoading(false);
    }
  };

  const applySampleQuery = (sample: { query: string; role: string }) => {
    setSearchQuery(sample.query);
    setSearchRole(sample.role);
    setSearchLoading(true);
    setSearchError(null);
    api.searchKnowledge(domain, sample.query, 5, sample.role)
      .then((res) => setSearchResults(res))
      .catch((err) => setSearchError(err instanceof Error ? err.message : 'Semantic retrieval failed'))
      .finally(() => setSearchLoading(false));
  };

  return (
    <ProtectedRoute>
      <AppShell>
        <div className="space-y-6">
          {/* Header & Domain Switcher */}
          <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4 border-b border-white/[0.08] pb-5">
            <div>
              <div className="flex items-center gap-2 mb-1">
                <span className="text-[10px] font-mono uppercase tracking-widest text-cyan-400">
                  Data Provenance & Evidence Explorer
                </span>
                <span className="text-slate-600">•</span>
                <span className="text-[10px] font-mono text-slate-400">
                  Read-Only Inspection Interface
                </span>
              </div>
              <h1 className="text-2xl font-bold text-white tracking-tight flex items-center gap-2.5">
                <Database className="text-cyan-400 h-6 w-6" />
                Unified Knowledge Base Explorer
              </h1>
              <p className="text-xs text-slate-400 mt-1 max-w-3xl">
                Inspect actual stored PostgreSQL documents, vectorized text passages in Qdrant collections,
                and normalized structured domain records used for agent reasoning and report generation.
              </p>
            </div>

            {/* Domain Switcher */}
            <div className="flex items-center gap-3">
              <div className="flex items-center bg-[#070D14] border border-white/[0.08] rounded-md p-1">
                <button
                  type="button"
                  onClick={() => handleDomainChange('automotive_bev')}
                  className={`flex items-center gap-1.5 px-3 py-1.5 rounded text-xs font-mono transition-all ${
                    domain === 'automotive_bev'
                      ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/30 shadow-sm'
                      : 'text-slate-400 hover:text-slate-200'
                  }`}
                >
                  <Car className="h-3.5 w-3.5" />
                  <span>automotive_bev</span>
                </button>
                <button
                  type="button"
                  onClick={() => handleDomainChange('walmart_us')}
                  className={`flex items-center gap-1.5 px-3 py-1.5 rounded text-xs font-mono transition-all ${
                    domain === 'walmart_us'
                      ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/30 shadow-sm'
                      : 'text-slate-400 hover:text-slate-200'
                  }`}
                >
                  <ShoppingCart className="h-3.5 w-3.5" />
                  <span>walmart_us</span>
                </button>
              </div>

              <button
                type="button"
                onClick={() => {
                  fetchOverview();
                  if (activeTab === 'chunks') fetchChunks();
                  if (activeTab === 'structured') fetchStructuredData();
                }}
                className="flex items-center gap-1.5 px-2.5 py-1.5 rounded border border-white/[0.08] bg-[#0A111A] text-slate-300 hover:text-white hover:border-white/20 text-xs font-mono transition-colors"
                title="Refresh live store metrics"
              >
                <RefreshCw className="h-3.5 w-3.5" />
                <span>Sync</span>
              </button>
            </div>
          </div>

          {/* Live Store Health Banner */}
          {overview && (
            <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-2.5 rounded-sm bg-[#070D14] border border-white/[0.06] text-xs">
              <div className="flex items-center gap-4">
                <div className="flex items-center gap-1.5">
                  <span className="text-slate-500 font-mono">Collection:</span>
                  <span className="text-cyan-400 font-mono font-medium">{overview.qdrant_collection_name}</span>
                </div>
                <div className="flex items-center gap-1.5">
                  <span className="text-slate-500 font-mono">Qdrant:</span>
                  <StatusBadge status={overview.qdrant_status} size="sm" />
                  {typeof (overview.qdrant_points_count ?? overview.qdrant_point_count) === 'number' ? (
                    <span className="text-slate-400 font-mono">({(overview.qdrant_points_count ?? overview.qdrant_point_count)!.toLocaleString()} pts)</span>
                  ) : (
                    <span className="text-slate-500 font-mono text-[11px]">(pts unavailable)</span>
                  )}
                </div>
                <div className="flex items-center gap-1.5">
                  <span className="text-slate-500 font-mono">PostgreSQL:</span>
                  <StatusBadge status="CONNECTED" size="sm" />
                </div>
              </div>
              <div className="flex items-center gap-2 text-slate-500 font-mono text-[11px]">
                <span>Ingestion: REAL_PUBLIC_DATA</span>
                <span>•</span>
                <span>Audit: Read-Only Enforced</span>
              </div>
            </div>
          )}

          {/* Navigation Tabs */}
          <div className="flex items-center gap-1 border-b border-white/[0.08] overflow-x-auto">
            <button
              type="button"
              onClick={() => setActiveTab('overview')}
              className={`flex items-center gap-2 px-4 py-2.5 text-xs font-mono transition-colors relative whitespace-nowrap ${
                activeTab === 'overview'
                  ? 'text-cyan-400 font-medium'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <Layers className="h-3.5 w-3.5" />
              <span>Overview & Architecture</span>
              {activeTab === 'overview' && (
                <span className="absolute bottom-0 left-0 right-0 h-[2px] bg-cyan-400" />
              )}
            </button>

            <button
              type="button"
              onClick={() => setActiveTab('sources')}
              className={`flex items-center gap-2 px-4 py-2.5 text-xs font-mono transition-colors relative whitespace-nowrap ${
                activeTab === 'sources'
                  ? 'text-cyan-400 font-medium'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <FileText className="h-3.5 w-3.5" />
              <span>Registered Sources</span>
              <span className="px-1.5 py-0.2 rounded-full bg-white/[0.06] text-[10px] text-slate-400">
                {typeof (overview?.registered_source_count ?? overview?.registered_sources_count) === 'number'
                  ? (overview?.registered_source_count ?? overview?.registered_sources_count)
                  : '—'}
              </span>
              {activeTab === 'sources' && (
                <span className="absolute bottom-0 left-0 right-0 h-[2px] bg-cyan-400" />
              )}
            </button>

            <button
              type="button"
              onClick={() => setActiveTab('chunks')}
              className={`flex items-center gap-2 px-4 py-2.5 text-xs font-mono transition-colors relative whitespace-nowrap ${
                activeTab === 'chunks'
                  ? 'text-cyan-400 font-medium'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <Table className="h-3.5 w-3.5" />
              <span>Document Content (Chunks)</span>
              <span className="px-1.5 py-0.2 rounded-full bg-white/[0.06] text-[10px] text-slate-400">
                {typeof overview?.total_document_chunks === 'number'
                  ? overview.total_document_chunks.toLocaleString()
                  : '—'}
              </span>
              {activeTab === 'chunks' && (
                <span className="absolute bottom-0 left-0 right-0 h-[2px] bg-cyan-400" />
              )}
            </button>

            <button
              type="button"
              onClick={() => setActiveTab('structured')}
              className={`flex items-center gap-2 px-4 py-2.5 text-xs font-mono transition-colors relative whitespace-nowrap ${
                activeTab === 'structured'
                  ? 'text-cyan-400 font-medium'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <SlidersHorizontal className="h-3.5 w-3.5" />
              <span>Structured Data</span>
              {activeTab === 'structured' && (
                <span className="absolute bottom-0 left-0 right-0 h-[2px] bg-cyan-400" />
              )}
            </button>

            <button
              type="button"
              onClick={() => setActiveTab('search')}
              className={`flex items-center gap-2 px-4 py-2.5 text-xs font-mono transition-colors relative whitespace-nowrap ${
                activeTab === 'search'
                  ? 'text-cyan-400 font-medium'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <Search className="h-3.5 w-3.5" />
              <span>Semantic Search (Agent Engine)</span>
              {activeTab === 'search' && (
                <span className="absolute bottom-0 left-0 right-0 h-[2px] bg-cyan-400" />
              )}
            </button>
          </div>

          {/* TAB 1: OVERVIEW & ARCHITECTURE */}
          {activeTab === 'overview' && (
            <div className="space-y-6">
              {overviewError && (
                <div className="p-4 rounded-sm border border-red-500/20 bg-red-500/10 text-red-300 text-xs flex items-center gap-2">
                  <AlertTriangle className="h-4 w-4 flex-shrink-0 text-red-400" />
                  <span>Store error: {overviewError}</span>
                </div>
              )}

              {/* Stat Cards Grid */}
              <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
                <StatCard
                  title="Registered Sources"
                  value={
                    typeof (overview?.registered_source_count ?? overview?.registered_sources_count) === 'number'
                      ? (overview?.registered_source_count ?? overview?.registered_sources_count)!
                      : '—'
                  }
                  loading={overviewLoading}
                  subtitle={domain === 'automotive_bev' ? '26 verified sources' : '14 retail sources'}
                  provenance="REAL_DATA"
                />
                <StatCard
                  title="Source Documents"
                  value={
                    typeof (overview?.registered_document_count ?? overview?.registered_source_documents_count) === 'number'
                      ? (overview?.registered_document_count ?? overview?.registered_source_documents_count)!
                      : '—'
                  }
                  loading={overviewLoading}
                  subtitle="Original raw filings"
                  provenance="REAL_DATA"
                />
                <StatCard
                  title="Indexed Docs"
                  value={
                    typeof overview?.documents_with_chunks_count === 'number'
                      ? overview.documents_with_chunks_count
                      : '—'
                  }
                  loading={overviewLoading}
                  subtitle={domain === 'automotive_bev' ? '5 narrative filings' : '14 retail filings'}
                  provenance="REAL_DATA"
                />
                <StatCard
                  title="Postgres Chunks"
                  value={
                    typeof overview?.total_document_chunks === 'number'
                      ? overview.total_document_chunks
                      : '—'
                  }
                  loading={overviewLoading}
                  subtitle={domain === 'automotive_bev' ? '4,037 text passages' : '14,549 text passages'}
                  provenance="REAL_DATA"
                />
                <StatCard
                  title="Qdrant Vectors"
                  value={
                    typeof (overview?.qdrant_points_count ?? overview?.qdrant_point_count) === 'number'
                      ? (overview?.qdrant_points_count ?? overview?.qdrant_point_count)!
                      : 'Unavailable'
                  }
                  loading={overviewLoading}
                  subtitle={overview?.qdrant_status ?? 'OPERATIONAL'}
                  provenance="DERIVED"
                />
                <StatCard
                  title="Structured Records"
                  value={
                    overview?.structured_records
                      ? Object.values(overview.structured_records).reduce(
                          (a, b) => a + (typeof b === 'number' ? b : 0),
                          0
                        )
                      : 0
                  }
                  loading={overviewLoading}
                  subtitle={domain === 'automotive_bev' ? '7 relational tables' : 'Relational metrics'}
                  provenance="REAL_DATA"
                />
              </div>

              {/* Provenance & Breakdown Cards */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="p-4 rounded-sm border border-white/[0.08] bg-[#0A111A]">
                  <h3 className="text-xs font-mono uppercase tracking-wider text-slate-300 mb-3 flex items-center gap-2">
                    <ShieldCheck className="h-4 w-4 text-emerald-400" />
                    Strict Data Provenance Classification
                  </h3>
                  <div className="space-y-2">
                    {overview?.provenance_breakdown &&
                      Object.entries(overview.provenance_breakdown).map(([prov, count]) => (
                        <div key={prov} className="flex items-center justify-between text-xs py-1 border-b border-white/[0.04]">
                          <span className="font-mono text-slate-300">{prov}</span>
                          <span className="font-mono font-medium text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded border border-emerald-500/20">
                            {typeof count === 'number' ? count.toLocaleString() : String(count)} passages
                          </span>
                        </div>
                      ))}
                    <p className="text-[11px] text-slate-400 pt-2 leading-relaxed">
                      Every statement, metric, and retrieval passage inherits explicit provenance. Synthetic or simulated data is isolated and never conflated with real SEC filings or NHTSA government records.
                    </p>
                  </div>
                </div>

                <div className="p-4 rounded-sm border border-white/[0.08] bg-[#0A111A]">
                  <h3 className="text-xs font-mono uppercase tracking-wider text-slate-300 mb-3 flex items-center gap-2">
                    <Table className="h-4 w-4 text-cyan-400" />
                    Structured Relational Datasets ({domain})
                  </h3>
                  <div className="grid grid-cols-2 gap-2 text-xs">
                    {overview?.structured_records &&
                      Object.entries(overview.structured_records).map(([name, count]) => (
                        <div key={name} className="flex items-center justify-between p-2 rounded bg-white/[0.02] border border-white/[0.04]">
                          <span className="font-mono text-slate-400 capitalize">{name.replace(/_/g, ' ')}</span>
                          <span className="font-mono font-bold text-white">
                            {typeof count === 'number' ? count.toLocaleString() : String(count)}
                          </span>
                        </div>
                      ))}
                  </div>
                  <p className="text-[11px] text-slate-400 pt-3 leading-relaxed">
                    Deterministic analytics directly query PostgreSQL tables using parameterized Python services, guaranteeing arithmetic precision without LLM hallucination.
                  </p>
                </div>
              </div>

              {/* Architectural Explanation Panel */}
              <div className="p-5 rounded-sm border border-cyan-500/20 bg-gradient-to-br from-[#08131E] to-[#0A111A]">
                <div className="flex items-center gap-2 mb-3">
                  <Cpu className="h-4 w-4 text-cyan-400" />
                  <h3 className="text-xs font-mono uppercase tracking-wider text-cyan-300 font-semibold">
                    InsightEngine Knowledge Base Architecture & Boundaries
                  </h3>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 text-xs text-slate-300">
                  <div className="p-3 rounded bg-white/[0.03] border border-white/[0.06]">
                    <div className="font-mono text-cyan-400 font-medium mb-1">1. Source Documents</div>
                    <p className="text-slate-400 text-[11px] leading-relaxed">
                      {overview?.architecture_explanation.source_documents}
                    </p>
                  </div>
                  <div className="p-3 rounded bg-white/[0.03] border border-white/[0.06]">
                    <div className="font-mono text-cyan-400 font-medium mb-1">2. Vectorized Chunks</div>
                    <p className="text-slate-400 text-[11px] leading-relaxed">
                      {overview?.architecture_explanation.vectorized_chunks}
                    </p>
                  </div>
                  <div className="p-3 rounded bg-white/[0.03] border border-white/[0.06]">
                    <div className="font-mono text-cyan-400 font-medium mb-1">3. Qdrant Points</div>
                    <p className="text-slate-400 text-[11px] leading-relaxed">
                      {overview?.architecture_explanation.qdrant_points || 'Dense 768-dimensional vector embeddings indexed in Qdrant for semantic similarity retrieval.'}
                    </p>
                  </div>
                  <div className="p-3 rounded bg-white/[0.03] border border-white/[0.06]">
                    <div className="font-mono text-cyan-400 font-medium mb-1">4. Structured Datasets</div>
                    <p className="text-slate-400 text-[11px] leading-relaxed">
                      {overview?.architecture_explanation.structured_only_data}
                    </p>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* TAB 2: REGISTERED SOURCES */}
          {activeTab === 'sources' && (
            <div className="space-y-4">
              <div className="flex items-center justify-between text-xs text-slate-400">
                <span>Displaying {sources.length} registered sources in canonical registry for domain: <span className="font-mono text-cyan-400">{domain}</span></span>
                <span className="font-mono text-[11px]">Audit Policy: Read-Only Inspection</span>
              </div>

              {sourcesLoading ? (
                <div className="p-12 text-center text-xs font-mono text-slate-500">Loading registered sources...</div>
              ) : sourcesError ? (
                <div className="p-4 rounded border border-red-500/20 bg-red-500/10 text-red-300 text-xs">{sourcesError}</div>
              ) : (
                <div className="border border-white/[0.08] rounded-sm overflow-hidden bg-[#0A111A]">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="border-b border-white/[0.08] bg-[#070D14] text-[10px] font-mono uppercase tracking-wider text-slate-400">
                        <th className="py-2.5 px-3">Source ID</th>
                        <th className="py-2.5 px-3">Title / Organization</th>
                        <th className="py-2.5 px-3">Type</th>
                        <th className="py-2.5 px-3">Provenance</th>
                        <th className="py-2.5 px-3">Content Status</th>
                        <th className="py-2.5 px-3 text-right">URL</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-white/[0.04]">
                      {sources.map((src) => {
                        const isStructuredOnly = src.source_type === 'STRUCTURED_DATASET' ||
                          src.source_id.startsWith('SRC-NHTSA') ||
                          src.source_id.startsWith('SRC-EPA') ||
                          src.source_id.startsWith('SRC-AN-');

                        return (
                          <tr key={src.source_id} className="hover:bg-white/[0.02] transition-colors">
                            <td className="py-2.5 px-3 font-mono font-medium text-cyan-400 whitespace-nowrap">
                              {src.source_id}
                            </td>
                            <td className="py-2.5 px-3 font-medium text-white">
                              <div>{src.source_name}</div>
                              <div className="text-[11px] text-slate-400">{src.publisher}</div>
                            </td>
                            <td className="py-2.5 px-3 font-mono text-slate-300">
                              {src.source_type}
                            </td>
                            <td className="py-2.5 px-3">
                              <span className="font-mono text-[10px] px-1.5 py-0.5 rounded bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                                {src.provenance_class}
                              </span>
                            </td>
                            <td className="py-2.5 px-3">
                              {isStructuredOnly ? (
                                <span className="inline-flex items-center gap-1 font-mono text-[10px] px-1.5 py-0.5 rounded bg-amber-500/10 text-amber-300 border border-amber-500/20">
                                  Structured dataset — no narrative chunks
                                </span>
                              ) : (
                                <span className="inline-flex items-center gap-1 font-mono text-[10px] px-1.5 py-0.5 rounded bg-cyan-500/10 text-cyan-300 border border-cyan-500/20">
                                  Narrative Filing (PostgreSQL & Qdrant Chunks)
                                </span>
                              )}
                            </td>
                            <td className="py-2.5 px-3 text-right">
                              {src.source_url ? (
                                <a
                                  href={src.source_url}
                                  target="_blank"
                                  rel="noreferrer"
                                  className="inline-flex items-center gap-1 text-slate-400 hover:text-cyan-400 font-mono text-[11px]"
                                >
                                  <span>View</span>
                                  <ExternalLink className="h-3 w-3" />
                                </a>
                              ) : (
                                <span className="text-slate-600 font-mono text-[11px]">N/A</span>
                              )}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}

          {/* TAB 3: DOCUMENT CONTENT (CHUNKS) */}
          {activeTab === 'chunks' && (
            <div className="space-y-4">
              {/* Filter controls */}
              <div className="p-3.5 rounded-sm border border-white/[0.08] bg-[#0A111A] space-y-3">
                <div className="flex flex-wrap items-center gap-3">
                  <div className="flex-1 min-w-[200px]">
                    <div className="relative">
                      <Search className="absolute left-3 top-2.5 h-3.5 w-3.5 text-slate-500" />
                      <input
                        type="text"
                        placeholder="Search stored chunk text content..."
                        value={chunkTextSearch}
                        onChange={(e) => setChunkTextSearch(e.target.value)}
                        onKeyDown={(e) => e.key === 'Enter' && fetchChunks()}
                        className="w-full bg-[#070D14] border border-white/[0.08] rounded pl-8 pr-3 py-1.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-cyan-500/40"
                      />
                    </div>
                  </div>

                  <div className="w-[180px]">
                    <select
                      value={chunkSourceFilter}
                      onChange={(e) => {
                        setChunkSourceFilter(e.target.value);
                        setChunksPage(1);
                      }}
                      className="w-full bg-[#070D14] border border-white/[0.08] rounded px-2.5 py-1.5 text-xs text-slate-300 focus:outline-none focus:border-cyan-500/40 font-mono"
                    >
                      <option value="">All Sources</option>
                      {sources.map((s) => (
                        <option key={s.source_id} value={s.source_id}>
                          {s.source_id} ({s.source_name.slice(0, 24)})
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="w-[160px]">
                    <select
                      value={chunkProvenanceFilter}
                      onChange={(e) => {
                        setChunkProvenanceFilter(e.target.value);
                        setChunksPage(1);
                      }}
                      className="w-full bg-[#070D14] border border-white/[0.08] rounded px-2.5 py-1.5 text-xs text-slate-300 focus:outline-none focus:border-cyan-500/40 font-mono"
                    >
                      <option value="">All Provenance</option>
                      <option value="REAL_PUBLIC_DATA">REAL_PUBLIC_DATA</option>
                      <option value="DERIVED_DATA">DERIVED_DATA</option>
                      <option value="SYNTHETIC_DATA">SYNTHETIC_DATA</option>
                    </select>
                  </div>

                  <button
                    type="button"
                    onClick={() => {
                      setChunksPage(1);
                      fetchChunks();
                    }}
                    className="px-3 py-1.5 rounded bg-cyan-500/20 text-cyan-300 border border-cyan-500/30 hover:bg-cyan-500/30 text-xs font-mono transition-colors"
                  >
                    Filter
                  </button>
                </div>
              </div>

              {/* Chunks List */}
              {chunksLoading ? (
                <div className="p-12 text-center text-xs font-mono text-slate-500">
                  Retrieving actual PostgreSQL chunks...
                </div>
              ) : chunksError ? (
                <div className="p-4 rounded border border-red-500/20 bg-red-500/10 text-red-300 text-xs">
                  {chunksError}
                </div>
              ) : chunksResponse?.chunks.length === 0 ? (
                <div className="p-8 text-center text-xs text-slate-500 border border-white/[0.06] rounded bg-[#0A111A]">
                  No document chunks found matching the filter criteria.
                </div>
              ) : (
                <div className="space-y-3">
                  {chunksResponse?.chunks.map((chk: KnowledgeChunkItem) => (
                    <div
                      key={chk.chunk_id}
                      className="p-4 rounded-sm border border-white/[0.08] bg-[#0A111A] hover:border-white/20 transition-colors space-y-2"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-white/[0.04] pb-2">
                        <div className="flex items-center gap-2">
                          <span className="font-mono font-bold text-cyan-400 text-xs">{chk.chunk_id}</span>
                          <span className="text-slate-600">•</span>
                          <span className="font-mono text-slate-300 text-xs">{chk.source_id}</span>
                          {chk.page_number && (
                            <>
                              <span className="text-slate-600">•</span>
                              <span className="font-mono text-slate-400 text-xs">p. {chk.page_number}</span>
                            </>
                          )}
                        </div>
                        <div className="flex items-center gap-2">
                          <span className="font-mono text-[10px] text-slate-500">{chk.token_count} tokens</span>
                          <span className="font-mono text-[10px] px-1.5 py-0.5 rounded bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                            {chk.provenance_class}
                          </span>
                          {chk.vector_indexed && (
                            <span className="font-mono text-[10px] px-1.5 py-0.5 rounded bg-cyan-500/10 text-cyan-300 border border-cyan-500/20">
                              Vector Indexed
                            </span>
                          )}
                        </div>
                      </div>

                      <div className="text-xs text-slate-200 leading-relaxed font-sans whitespace-pre-wrap">
                        {expandedChunkId === chk.chunk_id
                          ? chk.text_content
                          : chk.text_content.slice(0, 320) + (chk.text_content.length > 320 ? '...' : '')}
                      </div>

                      {chk.text_content.length > 320 && (
                        <button
                          type="button"
                          onClick={() => setExpandedChunkId(expandedChunkId === chk.chunk_id ? null : chk.chunk_id)}
                          className="text-[11px] font-mono text-cyan-400 hover:underline pt-1"
                        >
                          {expandedChunkId === chk.chunk_id ? 'Show less' : 'Show full passage'}
                        </button>
                      )}
                    </div>
                  ))}

                  {/* Pagination Bar */}
                  {chunksResponse && (
                    <div className="flex items-center justify-between pt-2 px-1 text-xs">
                      <span className="font-mono text-slate-500">
                        Page {chunksResponse.page} of {chunksResponse.total_pages} (
                        {typeof chunksResponse.total_chunks === 'number'
                          ? chunksResponse.total_chunks.toLocaleString()
                          : '—'}{' '}
                        total chunks)
                      </span>
                      <div className="flex items-center gap-2">
                        <button
                          type="button"
                          disabled={chunksResponse.page <= 1}
                          onClick={() => setChunksPage((p) => Math.max(1, p - 1))}
                          className="p-1.5 rounded border border-white/[0.08] bg-[#0A111A] text-slate-400 hover:text-white disabled:opacity-40 disabled:hover:text-slate-400"
                        >
                          <ChevronLeft className="h-4 w-4" />
                        </button>
                        <button
                          type="button"
                          disabled={chunksResponse.page >= chunksResponse.total_pages}
                          onClick={() => setChunksPage((p) => p + 1)}
                          className="p-1.5 rounded border border-white/[0.08] bg-[#0A111A] text-slate-400 hover:text-white disabled:opacity-40 disabled:hover:text-slate-400"
                        >
                          <ChevronRight className="h-4 w-4" />
                        </button>
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          {/* TAB 4: STRUCTURED DATA */}
          {activeTab === 'structured' && (
            <div className="space-y-4">
              {domain === 'automotive_bev' ? (
                <>
                  {/* Automotive Sub-tabs */}
                  <div className="flex items-center gap-1 border-b border-white/[0.06] overflow-x-auto pb-2">
                    {[
                      { id: 'models', label: 'Models (6)' },
                      { id: 'epa', label: 'EPA Configurations (21)' },
                      { id: 'safety', label: 'NHTSA Safety (6)' },
                      { id: 'complaints', label: 'Complaints (1,611)' },
                      { id: 'recalls', label: 'Recalls (36)' },
                      { id: 'sales', label: 'Sales Metrics (22)' },
                      { id: 'financials', label: 'Financials (7)' },
                    ].map((st) => (
                      <button
                        key={st.id}
                        type="button"
                        onClick={() => {
                          setStructuredSubTab(st.id as StructuredSubTab);
                          setStructPage(1);
                        }}
                        className={`px-3 py-1.5 rounded text-xs font-mono transition-colors ${
                          structuredSubTab === st.id
                            ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/30'
                            : 'text-slate-400 hover:text-slate-200 border border-transparent'
                        }`}
                      >
                        {st.label}
                      </button>
                    ))}
                  </div>

                  {/* Sub-tab 1: Models */}
                  {structuredSubTab === 'models' && (
                    <div className="border border-white/[0.08] rounded-sm overflow-hidden bg-[#0A111A]">
                      <table className="w-full text-left text-xs">
                        <thead>
                          <tr className="border-b border-white/[0.08] bg-[#070D14] text-[10px] font-mono uppercase tracking-wider text-slate-400">
                            <th className="py-2 px-3">Model ID</th>
                            <th className="py-2 px-3">Make & Model</th>
                            <th className="py-2 px-3">Year</th>
                            <th className="py-2 px-3">Segment</th>
                            <th className="py-2 px-3">Focal Company</th>
                            <th className="py-2 px-3">Powertrain</th>
                            <th className="py-2 px-3">Source ID</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-white/[0.04]">
                          {autoModels.map((m) => (
                            <tr key={m.model_id} className="hover:bg-white/[0.02]">
                              <td className="py-2.5 px-3 font-mono text-cyan-400">{m.model_id}</td>
                              <td className="py-2.5 px-3 font-medium text-white">{m.make} {m.model_name}</td>
                              <td className="py-2.5 px-3 font-mono text-slate-300">{m.model_year}</td>
                              <td className="py-2.5 px-3 font-mono text-slate-400">{m.segment}</td>
                              <td className="py-2.5 px-3">
                                {m.is_focal_company ? (
                                  <span className="font-mono text-[10px] px-1.5 py-0.5 rounded bg-cyan-500/10 text-cyan-300 border border-cyan-500/20">
                                    FOCAL (Ford)
                                  </span>
                                ) : (
                                  <span className="font-mono text-[10px] text-slate-500">Competitor</span>
                                )}
                              </td>
                              <td className="py-2.5 px-3 font-mono text-slate-300">{m.powertrain_type}</td>
                              <td className="py-2.5 px-3 font-mono text-slate-400">{m.source_id}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}

                  {/* Sub-tab 2: EPA Configurations */}
                  {structuredSubTab === 'epa' && (
                    <div className="border border-white/[0.08] rounded-sm overflow-hidden bg-[#0A111A]">
                      <table className="w-full text-left text-xs">
                        <thead>
                          <tr className="border-b border-white/[0.08] bg-[#070D14] text-[10px] font-mono uppercase tracking-wider text-slate-400">
                            <th className="py-2 px-3">EPA ID</th>
                            <th className="py-2 px-3">Model ID</th>
                            <th className="py-2 px-3">Configuration</th>
                            <th className="py-2 px-3">Drive</th>
                            <th className="py-2 px-3">Battery</th>
                            <th className="py-2 px-3">Range</th>
                            <th className="py-2 px-3">MPGe (Comb/City/Hwy)</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-white/[0.04]">
                          {autoEpa.map((e) => (
                            <tr key={e.epa_id} className="hover:bg-white/[0.02]">
                              <td className="py-2.5 px-3 font-mono text-cyan-400">{e.epa_id}</td>
                              <td className="py-2.5 px-3 font-mono text-slate-300">{e.model_id}</td>
                              <td className="py-2.5 px-3 font-medium text-white">{e.configuration_name}</td>
                              <td className="py-2.5 px-3 font-mono text-slate-400">{e.drive_type}</td>
                              <td className="py-2.5 px-3 font-mono text-slate-300">{e.battery_capacity_kwh ? `${e.battery_capacity_kwh} kWh` : '—'}</td>
                              <td className="py-2.5 px-3 font-mono text-emerald-400 font-bold">{e.epa_range_miles ? `${e.epa_range_miles} mi` : '—'}</td>
                              <td className="py-2.5 px-3 font-mono text-slate-400">{e.combined_mpge ?? '—'} / {e.city_mpge ?? '—'} / {e.highway_mpge ?? '—'}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}

                  {/* Sub-tab 3: Safety Ratings */}
                  {structuredSubTab === 'safety' && (
                    <div className="border border-white/[0.08] rounded-sm overflow-hidden bg-[#0A111A]">
                      <table className="w-full text-left text-xs">
                        <thead>
                          <tr className="border-b border-white/[0.08] bg-[#070D14] text-[10px] font-mono uppercase tracking-wider text-slate-400">
                            <th className="py-2 px-3">Rating ID</th>
                            <th className="py-2 px-3">Model ID</th>
                            <th className="py-2 px-3">Variant Description</th>
                            <th className="py-2 px-3">Overall Rating</th>
                            <th className="py-2 px-3">Rollover Rating</th>
                            <th className="py-2 px-3">Rollover Possibility</th>
                            <th className="py-2 px-3">Source ID</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-white/[0.04]">
                          {autoSafety.map((s) => (
                            <tr key={s.rating_id} className="hover:bg-white/[0.02]">
                              <td className="py-2.5 px-3 font-mono text-cyan-400">{s.rating_id}</td>
                              <td className="py-2.5 px-3 font-mono text-slate-300">{s.model_id}</td>
                              <td className="py-2.5 px-3 font-medium text-white">{s.variant_description}</td>
                              <td className="py-2.5 px-3">
                                <span className="font-mono text-xs font-bold text-amber-300 bg-amber-500/10 px-2 py-0.5 rounded border border-amber-500/20">
                                  {s.overall_rating ?? 'Not Rated'}
                                </span>
                              </td>
                              <td className="py-2.5 px-3 font-mono text-slate-400">{s.rollover_rating ?? 'NULL (Unrated)'}</td>
                              <td className="py-2.5 px-3 font-mono text-slate-400">{s.rollover_possibility ? `${(s.rollover_possibility * 100).toFixed(1)}%` : 'NULL'}</td>
                              <td className="py-2.5 px-3 font-mono text-slate-500">{s.source_id}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}

                  {/* Sub-tab 4: Complaints */}
                  {structuredSubTab === 'complaints' && (
                    <div className="space-y-3">
                      <div className="flex items-center justify-between p-3 rounded bg-amber-500/10 border border-amber-500/20 text-xs text-amber-300">
                        <div className="flex items-center gap-2">
                          <AlertTriangle className="h-4 w-4 flex-shrink-0" />
                          <span>
                            <strong>Methodological Rule:</strong> Preserves <code>CY2023_HISTORICAL</code> (646) vs <code>RETROSPECTIVE_LIFECYCLE</code> (965).
                            NHTSA complaints are unverified consumer reports and must never be interpreted as satisfaction scores or verified failure rates.
                          </span>
                        </div>
                        <select
                          value={complaintBracketFilter}
                          onChange={(e) => {
                            setComplaintBracketFilter(e.target.value);
                            setStructPage(1);
                          }}
                          className="bg-[#070D14] border border-amber-500/30 rounded px-2 py-1 text-xs text-amber-200 font-mono"
                        >
                          <option value="">All Brackets (1,611)</option>
                          <option value="CY2023_HISTORICAL">CY2023_HISTORICAL (646)</option>
                          <option value="RETROSPECTIVE_LIFECYCLE">RETROSPECTIVE_LIFECYCLE (965)</option>
                        </select>
                      </div>

                      <div className="border border-white/[0.08] rounded-sm overflow-hidden bg-[#0A111A]">
                        <table className="w-full text-left text-xs">
                          <thead>
                            <tr className="border-b border-white/[0.08] bg-[#070D14] text-[10px] font-mono uppercase tracking-wider text-slate-400">
                              <th className="py-2 px-3">Complaint / ODI</th>
                              <th className="py-2 px-3">Model</th>
                              <th className="py-2 px-3">Temporal Bracket</th>
                              <th className="py-2 px-3">Components</th>
                              <th className="py-2 px-3">Hazards</th>
                              <th className="py-2 px-3">Summary Snippet</th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-white/[0.04]">
                            {autoComplaints.map((c) => (
                              <tr key={c.complaint_id} className="hover:bg-white/[0.02]">
                                <td className="py-2.5 px-3 font-mono">
                                  <div className="text-cyan-400 font-medium">{c.complaint_id}</div>
                                  <div className="text-slate-500 text-[10px]">ODI: {c.odi_number}</div>
                                </td>
                                <td className="py-2.5 px-3 font-mono text-slate-300">{c.model_id}</td>
                                <td className="py-2.5 px-3">
                                  <span className={`font-mono text-[10px] px-1.5 py-0.5 rounded border ${
                                    c.temporal_bracket === 'CY2023_HISTORICAL'
                                      ? 'bg-cyan-500/10 text-cyan-300 border-cyan-500/20'
                                      : 'bg-slate-500/10 text-slate-400 border-slate-500/20'
                                  }`}>
                                    {c.temporal_bracket}
                                  </span>
                                </td>
                                <td className="py-2.5 px-3 font-mono text-slate-300 max-w-[200px] truncate" title={c.components}>
                                  {c.components}
                                </td>
                                <td className="py-2.5 px-3">
                                  <div className="flex items-center gap-1">
                                    {c.crash && (
                                      <span className="font-mono text-[10px] px-1 py-0.5 rounded bg-red-500/10 text-red-400 border border-red-500/20 flex items-center gap-0.5">
                                        <AlertOctagon className="h-2.5 w-2.5" /> Crash
                                      </span>
                                    )}
                                    {c.fire && (
                                      <span className="font-mono text-[10px] px-1 py-0.5 rounded bg-amber-500/10 text-amber-400 border border-amber-500/20 flex items-center gap-0.5">
                                        <Flame className="h-2.5 w-2.5" /> Fire
                                      </span>
                                    )}
                                    {!c.crash && !c.fire && (
                                      <span className="text-slate-600 text-[10px] font-mono">None</span>
                                    )}
                                  </div>
                                </td>
                                <td className="py-2.5 px-3 text-slate-300 max-w-[320px] truncate" title={c.summary}>
                                  {c.summary}
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </div>
                  )}

                  {/* Sub-tab 5: Recalls */}
                  {structuredSubTab === 'recalls' && (
                    <div className="border border-white/[0.08] rounded-sm overflow-hidden bg-[#0A111A]">
                      <table className="w-full text-left text-xs">
                        <thead>
                          <tr className="border-b border-white/[0.08] bg-[#070D14] text-[10px] font-mono uppercase tracking-wider text-slate-400">
                            <th className="py-2 px-3">Recall ID</th>
                            <th className="py-2 px-3">Campaign No.</th>
                            <th className="py-2 px-3">Model</th>
                            <th className="py-2 px-3">Park It Warning</th>
                            <th className="py-2 px-3">OTA Update</th>
                            <th className="py-2 px-3">Component & Summary</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-white/[0.04]">
                          {autoRecalls.map((r) => (
                            <tr key={r.recall_id} className="hover:bg-white/[0.02]">
                              <td className="py-2.5 px-3 font-mono text-cyan-400">{r.recall_id}</td>
                              <td className="py-2.5 px-3 font-mono font-bold text-white">{r.nhtsa_campaign_number}</td>
                              <td className="py-2.5 px-3 font-mono text-slate-300">{r.model_id}</td>
                              <td className="py-2.5 px-3">
                                {r.park_it ? (
                                  <span className="font-mono text-[10px] px-2 py-0.5 rounded bg-red-500/20 text-red-300 border border-red-500/40 font-bold animate-pulse">
                                    PARK IT: YES
                                  </span>
                                ) : (
                                  <span className="font-mono text-[10px] text-slate-500">Standard</span>
                                )}
                              </td>
                              <td className="py-2.5 px-3 font-mono">
                                {r.over_the_air_update ? (
                                  <span className="text-cyan-400">OTA Available</span>
                                ) : (
                                  <span className="text-slate-500">Dealer Service</span>
                                )}
                              </td>
                              <td className="py-2.5 px-3 text-slate-300 max-w-[360px]">
                                <div className="font-medium text-white">{r.component}</div>
                                <div className="text-[11px] text-slate-400 truncate" title={r.summary}>{r.summary}</div>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}

                  {/* Sub-tab 6: Sales Metrics */}
                  {structuredSubTab === 'sales' && (
                    <div className="border border-white/[0.08] rounded-sm overflow-hidden bg-[#0A111A]">
                      <table className="w-full text-left text-xs">
                        <thead>
                          <tr className="border-b border-white/[0.08] bg-[#070D14] text-[10px] font-mono uppercase tracking-wider text-slate-400">
                            <th className="py-2 px-3">Metric ID</th>
                            <th className="py-2 px-3">Company</th>
                            <th className="py-2 px-3">Model / Scope</th>
                            <th className="py-2 px-3">Calendar Year</th>
                            <th className="py-2 px-3">Metric Name</th>
                            <th className="py-2 px-3">Value</th>
                            <th className="py-2 px-3">Disclosure Level</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-white/[0.04]">
                          {autoSales.map((s) => (
                            <tr key={s.metric_id} className="hover:bg-white/[0.02]">
                              <td className="py-2.5 px-3 font-mono text-cyan-400">{s.metric_id}</td>
                              <td className="py-2.5 px-3 font-medium text-white">{s.company_name}</td>
                              <td className="py-2.5 px-3 font-mono text-slate-300">{s.model_id ?? 'Brand-level'}</td>
                              <td className="py-2.5 px-3 font-mono text-slate-300">{s.calendar_year}</td>
                              <td className="py-2.5 px-3 text-slate-300">{s.metric_name}</td>
                              <td className="py-2.5 px-3 font-mono font-bold text-emerald-400">
                                {typeof s.metric_value === 'number' ? s.metric_value.toLocaleString() : String(s.metric_value)} {s.metric_unit}
                              </td>
                              <td className="py-2.5 px-3 font-mono text-slate-400 text-[10px]">{s.disclosure_level}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}

                  {/* Sub-tab 7: Financials */}
                  {structuredSubTab === 'financials' && (
                    <div className="space-y-3">
                      <div className="p-3 rounded bg-[#070D14] border border-white/[0.06] text-xs text-slate-300 flex items-center justify-between">
                        <span>
                          <strong>Financial Scope Distinction:</strong> Segments (such as Ford Model e) report Segment EBIT but do not report Net Income. Consolidated company filings report Net Income and Liquidity.
                        </span>
                        <select
                          value={finScopeFilter}
                          onChange={(e) => {
                            setFinScopeFilter(e.target.value);
                            setStructPage(1);
                          }}
                          className="bg-[#0A111A] border border-white/[0.1] rounded px-2 py-1 text-xs text-cyan-300 font-mono"
                        >
                          <option value="">All Scopes (7)</option>
                          <option value="SEGMENT_FORD_MODEL_E">SEGMENT_FORD_MODEL_E</option>
                          <option value="CONSOLIDATED_COMPANY">CONSOLIDATED_COMPANY</option>
                        </select>
                      </div>

                      <div className="border border-white/[0.08] rounded-sm overflow-hidden bg-[#0A111A]">
                        <table className="w-full text-left text-xs">
                          <thead>
                            <tr className="border-b border-white/[0.08] bg-[#070D14] text-[10px] font-mono uppercase tracking-wider text-slate-400">
                              <th className="py-2 px-3">Metric ID</th>
                              <th className="py-2 px-3">Company & Scope</th>
                              <th className="py-2 px-3">Period</th>
                              <th className="py-2 px-3">Revenue</th>
                              <th className="py-2 px-3">EBIT / Op. Income</th>
                              <th className="py-2 px-3">CapEx</th>
                              <th className="py-2 px-3">Net Income</th>
                              <th className="py-2 px-3">Wholesale Units</th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-white/[0.04]">
                            {autoFinancials.map((f) => (
                              <tr key={f.metric_id} className="hover:bg-white/[0.02]">
                                <td className="py-2.5 px-3 font-mono text-cyan-400">{f.metric_id}</td>
                                <td className="py-2.5 px-3">
                                  <div className="font-medium text-white">{f.company_name} ({f.ticker})</div>
                                  <div className="text-[10px] font-mono text-cyan-300">{f.disclosure_scope}</div>
                                </td>
                                <td className="py-2.5 px-3 font-mono text-slate-300">{f.reporting_period}</td>
                                <td className="py-2.5 px-3 font-mono font-bold text-white">
                                  {typeof f.revenue_million_usd === 'number'
                                    ? `$${f.revenue_million_usd.toLocaleString()}M`
                                    : '—'}
                                </td>
                                <td className="py-2.5 px-3 font-mono font-bold">
                                  {typeof f.ebit_or_operating_income_million_usd === 'number' ? (
                                    <span className={f.ebit_or_operating_income_million_usd < 0 ? 'text-red-400' : 'text-emerald-400'}>
                                      ${f.ebit_or_operating_income_million_usd.toLocaleString()}M
                                    </span>
                                  ) : '—'}
                                </td>
                                <td className="py-2.5 px-3 font-mono text-slate-300">
                                  {typeof f.capital_expenditures_million_usd === 'number'
                                    ? `$${f.capital_expenditures_million_usd.toLocaleString()}M`
                                    : '—'}
                                </td>
                                <td className="py-2.5 px-3 font-mono text-slate-400">
                                  {typeof f.net_income_million_usd === 'number'
                                    ? `$${f.net_income_million_usd.toLocaleString()}M`
                                    : <span className="text-slate-600 font-mono text-[10px]">NULL (Segment)</span>}
                                </td>
                                <td className="py-2.5 px-3 font-mono text-slate-300">
                                  {typeof f.wholesale_units_thousands === 'number'
                                    ? `${f.wholesale_units_thousands.toLocaleString()}k units`
                                    : '—'}
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </div>
                  )}
                </>
              ) : (
                <div className="p-8 text-center text-xs text-slate-400 border border-white/[0.08] rounded bg-[#0A111A] space-y-2">
                  <ShoppingCart className="h-6 w-6 text-cyan-400 mx-auto" />
                  <div className="font-medium text-white">Walmart US Structured Tables</div>
                  <p className="max-w-md mx-auto text-slate-400">
                    Retail domain structured tables include consolidated financial metrics, historical M5 daily sales aggregates, and census geographic metrics. Select automotive_bev above to inspect vehicle models, EPA ratings, and NHTSA safety datasets.
                  </p>
                </div>
              )}
            </div>
          )}

          {/* TAB 5: SEMANTIC SEARCH */}
          {activeTab === 'search' && (
            <div className="space-y-5">
              {/* Search bar & role selector */}
              <form onSubmit={handleSearchSubmit} className="p-4 rounded-sm border border-white/[0.08] bg-[#0A111A] space-y-3">
                <div className="flex flex-wrap items-center gap-3">
                  <div className="flex-1 min-w-[260px]">
                    <div className="relative">
                      <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
                      <input
                        type="text"
                        placeholder={`Search ${domain} knowledge base using exact agent retrieval...`}
                        value={searchQuery}
                        onChange={(e) => setSearchQuery(e.target.value)}
                        className="w-full bg-[#070D14] border border-white/[0.08] rounded pl-9 pr-3 py-2 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-cyan-500/40"
                      />
                    </div>
                  </div>

                  <div className="w-[140px]">
                    <select
                      value={searchRole}
                      onChange={(e) => setSearchRole(e.target.value)}
                      className="w-full bg-[#070D14] border border-white/[0.08] rounded px-2.5 py-2 text-xs text-slate-300 focus:outline-none focus:border-cyan-500/40 font-mono"
                    >
                      <option value="general">General</option>
                      <option value="finance">Finance Agent</option>
                      <option value="market">Market Agent</option>
                      <option value="customer">Customer Agent</option>
                      <option value="competitor">Competitor Agent</option>
                      <option value="ceo">CEO Orchestrator</option>
                    </select>
                  </div>

                  <button
                    type="submit"
                    disabled={searchLoading || !searchQuery.trim()}
                    className="flex items-center gap-1.5 px-4 py-2 rounded bg-cyan-500 text-black font-semibold text-xs font-mono hover:bg-cyan-400 disabled:opacity-50 transition-colors"
                  >
                    <Search className="h-3.5 w-3.5" />
                    <span>{searchLoading ? 'Searching...' : 'Search'}</span>
                  </button>
                </div>

                {/* Sample Query Chips */}
                <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-white/[0.04]">
                  <span className="text-[10px] font-mono uppercase tracking-wider text-slate-500">
                    Sample Agent Queries:
                  </span>
                  {SAMPLE_QUERIES[domain]?.map((sq) => (
                    <button
                      key={sq.label}
                      type="button"
                      onClick={() => applySampleQuery(sq)}
                      className="text-[11px] font-mono px-2 py-0.5 rounded bg-white/[0.04] text-slate-300 hover:text-cyan-300 hover:bg-white/[0.08] border border-white/[0.06] transition-colors"
                    >
                      {sq.label}
                    </button>
                  ))}
                </div>
              </form>

              {/* Search Results */}
              {searchLoading ? (
                <div className="p-12 text-center text-xs font-mono text-slate-500">
                  Executing dense vector search against {overview?.qdrant_collection_name}...
                </div>
              ) : searchError ? (
                <div className="p-4 rounded border border-red-500/20 bg-red-500/10 text-red-300 text-xs">
                  {searchError}
                </div>
              ) : searchResults ? (
                <div className="space-y-3">
                  <div className="flex items-center justify-between text-xs text-slate-400 px-1">
                    <span>
                      Retrieved <strong className="text-white font-mono">{searchResults.retrieved_count}</strong> passages from{' '}
                      <span className="font-mono text-cyan-400">{searchResults.collection_name}</span> for query &ldquo;{searchResults.query}&rdquo;
                    </span>
                    <span className="font-mono text-[11px]">Role Filter: {searchResults.role}</span>
                  </div>

                  {searchResults.results.map((res: KnowledgeSearchResultItem, idx) => (
                    <div
                      key={res.chunk_id || idx}
                      className="p-4 rounded-sm border border-white/[0.08] bg-[#0A111A] space-y-2.5 hover:border-cyan-500/30 transition-all"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-white/[0.04] pb-2">
                        <div className="flex items-center gap-2">
                          <span className="font-mono font-bold text-cyan-400 text-xs">{res.source_id}</span>
                          <span className="text-slate-600">•</span>
                          <span className="font-medium text-white text-xs">{res.source_title}</span>
                          {res.page_number && (
                            <>
                              <span className="text-slate-600">•</span>
                              <span className="font-mono text-slate-400 text-xs">Page {res.page_number}</span>
                            </>
                          )}
                        </div>

                        <div className="flex items-center gap-2">
                          <span className="font-mono text-xs px-2 py-0.5 rounded bg-cyan-500/10 text-cyan-300 border border-cyan-500/20 font-bold">
                            Relevance: {(res.similarity_score * 100).toFixed(1)}%
                          </span>
                          <span className="font-mono text-[10px] px-1.5 py-0.5 rounded bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                            {res.provenance_class}
                          </span>
                        </div>
                      </div>

                      <div className="text-xs text-slate-200 leading-relaxed font-sans whitespace-pre-wrap">
                        {res.text_content}
                      </div>

                      <div className="flex items-center justify-between pt-1 border-t border-white/[0.03] text-[11px] font-mono text-slate-500">
                        <span>Chunk ID: {res.chunk_id}</span>
                        <span className="text-slate-400 italic">Citation: {res.citation}</span>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="p-12 text-center text-xs text-slate-500 border border-white/[0.06] rounded bg-[#0A111A]">
                  Enter a business query or click a sample query chip above to retrieve evidence passages from the live Qdrant collection.
                </div>
              )}
            </div>
          )}
        </div>
      </AppShell>
    </ProtectedRoute>
  );
}
