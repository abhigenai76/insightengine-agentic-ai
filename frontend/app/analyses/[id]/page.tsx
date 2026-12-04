'use client';

import React, { useState, useEffect } from 'react';
import Link from 'next/link';
import { useParams } from 'next/navigation';
import { AppShell } from '@/components/AppShell';
import { ProtectedRoute } from '@/components/ProtectedRoute';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { api } from '@/lib/api';
import { DecisionDetail, AgentExecution } from '@/lib/types';
import {
  ArrowLeft,
  FileText,
  ShieldCheck,
  Brain,
  TrendingUp,
  Users,
  BarChart3,
  Calculator,
  Target,
  AlertCircle,
  CheckCircle2,
  Clock,
  Loader2,
  Info,
} from 'lucide-react';

const AGENT_META: Record<string, { name: string; role: string; icon: any }> = {
  ceo_planning: {
    name: 'CEO Planning Agent',
    role: 'Task decomposition & state channels',
    icon: Brain,
  },
  market: {
    name: 'Market Intelligence',
    role: 'Category demand elasticity & macro factors',
    icon: TrendingUp,
  },
  customer: {
    name: 'Customer Behavior',
    role: 'Review sentiment themes & price sensitivity',
    icon: Users,
  },
  competitor: {
    name: 'Competitor Intelligence',
    role: 'Retail peer pricing moves & positioning',
    icon: BarChart3,
  },
  finance: {
    name: 'Finance Analysis',
    role: 'Deterministic COGS math & margin arithmetic',
    icon: Calculator,
  },
  recommendation: {
    name: 'Recommendation Agent',
    role: 'Cross-agent reconciliation & evidence synthesis',
    icon: Target,
  },
};

const ORDERED_AGENT_KEYS = [
  'ceo_planning',
  'market',
  'customer',
  'competitor',
  'finance',
  'recommendation',
];

export default function AnalysisDetailPage() {
  const params = useParams();
  const id = (params?.id as string) || '';
  const [decision, setDecision] = useState<DecisionDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<'overview' | 'workflow' | 'evidence' | 'finance'>('overview');

  useEffect(() => {
    if (!id) return;
    let isMounted = true;
    let timer: NodeJS.Timeout | null = null;

    const fetchDetail = async () => {
      try {
        const data = await api.getDecision(id);
        if (isMounted) {
          setDecision(data);
          setError(null);
          // Poll if PENDING or RUNNING
          if (data.status === 'PENDING' || data.status === 'RUNNING') {
            timer = setTimeout(fetchDetail, 3000);
          }
        }
      } catch (err: any) {
        if (isMounted) {
          setError(err?.message || 'Failed to load decision details');
        }
      } finally {
        if (isMounted) setLoading(false);
      }
    };

    fetchDetail();

    return () => {
      isMounted = false;
      if (timer) clearTimeout(timer);
    };
  }, [id]);

  const executionMap: Record<string, AgentExecution> = {};
  if (decision?.execution_records) {
    for (const rec of decision.execution_records) {
      executionMap[rec.agent_name] = rec;
      if (rec.agent_name === 'ceo') {
        executionMap['ceo_planning'] = rec;
      }
      if (rec.agent_name === 'ceo_planning') {
        executionMap['ceo'] = rec;
      }
    }
  }

  const isAutomotive =
    decision?.department === 'automotive_bev' ||
    decision?.context?.includes('automotive_bev');

  const financeFindings = decision?.findings?.finance || {};
  const reconciliationFindings = decision?.findings?.recommendation || {};

  return (
    <ProtectedRoute>
      <AppShell>
        <div className="space-y-6 max-w-7xl mx-auto">
          {/* Top Analytical Bar */}
          <div className="pb-4 border-b border-white/[0.08] flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
            <div className="flex items-center gap-3">
              <Link
                href="/analyses"
                className="p-1.5 rounded-sm border border-white/[0.08] hover:bg-[#0E1722] text-slate-400 hover:text-slate-200 transition-colors"
                title="Back to analyses"
              >
                <ArrowLeft size={14} />
              </Link>
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-mono text-xs text-cyan-400 font-semibold">
                    {decision ? decision.id : id}
                  </span>
                  <span className="text-slate-600">•</span>
                  {decision ? (
                    <StatusBadge
                      status={decision.status.toLowerCase()}
                      label={decision.status}
                      size="sm"
                    />
                  ) : (
                    <StatusBadge status="pending" label="LOADING..." size="sm" />
                  )}
                  {decision?.priority && (
                    <span className="text-[10px] font-mono px-2 py-0.5 rounded-sm bg-[#0E1722] text-amber-300 border border-amber-500/20">
                      {decision.priority}
                    </span>
                  )}
                </div>
                <h1 className="text-base font-semibold text-white mt-0.5">
                  {decision ? decision.title : 'Loading Decision Analysis...'}
                </h1>
              </div>
            </div>

            <div className="flex items-center gap-4 text-xs text-slate-400 font-mono">
              <span>Domain: {isAutomotive ? 'Automotive BEV' : (decision?.department || 'walmart_us')}</span>
              <span>•</span>
              <span>
                Scope: {isAutomotive ? 'Ford EV Portfolio (CY2023 Form 10-K, NHTSA, EPA)' : 'Walmart FY24 10-K'}
              </span>
            </div>
          </div>

          {error && (
            <div className="p-3 rounded-sm bg-red-500/10 border border-red-500/20 text-red-200 text-xs flex items-center gap-2">
              <AlertCircle size={14} className="text-red-400 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {/* 3-Pane Analytical Workspace */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
            {/* ── LEFT PANE: Section Navigation (2 Cols) ──────────────────── */}
            <div className="lg:col-span-2 bg-[#0A111A] border border-white/[0.08] rounded-sm p-2 space-y-0.5 text-xs">
              <div className="px-3 py-1.5 text-[10px] font-mono uppercase text-slate-400 font-semibold tracking-widest">
                Sections
              </div>
              {[
                { id: 'overview', label: 'Executive Summary' },
                { id: 'workflow', label: 'Agent Pipeline' },
                { id: 'evidence', label: 'Evidence Lineage' },
                { id: 'finance', label: 'Deterministic Math' },
              ].map((t) => (
                <button
                  key={t.id}
                  onClick={() => setActiveTab(t.id as any)}
                  className={`w-full text-left px-3 py-2 rounded-sm text-xs transition-colors ${
                    activeTab === t.id
                      ? 'bg-cyan-500/10 text-cyan-300 font-medium border-l-2 border-cyan-400'
                      : 'text-slate-400 hover:text-slate-200 hover:bg-[#0E1722]'
                  }`}
                >
                  {t.label}
                </button>
              ))}
            </div>

            {/* ── CENTER PANE: Active Analytical Workspace (7 Cols) ───────── */}
            <div className="lg:col-span-7 space-y-5">
              {/* Agent Execution Workflow Strip */}
              <div className="bg-[#0A111A] border border-white/[0.08] rounded-sm p-5 space-y-4">
                <div className="flex items-center justify-between pb-3 border-b border-white/[0.06]">
                  <div>
                    <h3 className="text-xs font-semibold text-white">
                      Coordinated Specialist Agent Execution Pipeline
                    </h3>
                    <p className="text-[11px] text-slate-400 mt-0.5">
                      Deterministic state orchestration managed via LangGraph channels.
                    </p>
                  </div>
                  <span className="text-[10px] font-mono px-2 py-0.5 rounded-sm bg-[#0E1722] text-slate-300 border border-white/[0.06] flex items-center gap-1.5">
                    {decision?.status === 'RUNNING' && (
                      <Loader2 size={11} className="animate-spin text-cyan-400" />
                    )}
                    <span>{decision?.status || 'PENDING'}</span>
                  </span>
                </div>

                <div className="space-y-2">
                  {ORDERED_AGENT_KEYS.map((agentKey, idx) => {
                    const meta = AGENT_META[agentKey];
                    const rec = executionMap[agentKey];
                    const status = rec?.status || 'STANDBY';
                    const Icon = meta.icon;

                    let statusColor = 'text-slate-400 border-white/[0.04] bg-[#071019]';
                    if (status === 'COMPLETED') {
                      statusColor = 'text-emerald-400 border-emerald-500/30 bg-emerald-500/10';
                    } else if (status === 'INSUFFICIENT_EVIDENCE') {
                      statusColor = 'text-amber-400 border-amber-500/30 bg-amber-500/10';
                    } else if (status === 'RUNNING') {
                      statusColor = 'text-cyan-400 border-cyan-500/30 bg-cyan-500/10';
                    } else if (status === 'FAILED') {
                      statusColor = 'text-red-400 border-red-500/30 bg-red-500/10';
                    }

                    return (
                      <div
                        key={agentKey}
                        className="p-3 rounded-sm border border-white/[0.04] bg-[#0E1722] flex items-center justify-between text-xs"
                      >
                        <div className="flex items-center gap-3">
                          <span className="font-mono text-cyan-400 text-[11px]">
                            0{idx + 1}
                          </span>
                          <div className="p-1 rounded-sm bg-[#071019] border border-white/[0.04]">
                            <Icon size={14} className="text-cyan-400" />
                          </div>
                          <div>
                            <div className="font-semibold text-white">{meta.name}</div>
                            <div className="text-[10px] text-slate-400">{meta.role}</div>
                          </div>
                        </div>

                        <div className="text-right">
                          <span
                            className={`text-[10px] font-mono px-2 py-0.5 rounded-sm border ${statusColor}`}
                          >
                            {status}
                          </span>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* Active Section Content */}
              {activeTab === 'overview' && (
                <div className="space-y-4">
                  <div className="bg-[#0A111A] border border-white/[0.08] rounded-sm p-5 space-y-3">
                    <div className="font-semibold text-xs text-white flex items-center justify-between">
                      <span>Strategic Question & Framing</span>
                      <span className="text-[10px] font-mono text-slate-400">
                        {decision?.created_at ? new Date(decision.created_at).toLocaleString() : ''}
                      </span>
                    </div>
                    <p className="text-xs text-slate-300 leading-relaxed font-mono bg-[#071019] p-3 rounded-sm border border-white/[0.04]">
                      {decision?.business_question || 'No question registered.'}
                    </p>
                    {decision?.context && (
                      <div className="text-[11px] text-slate-400">
                        <span className="text-slate-500 font-mono block text-[10px] uppercase">
                          Context
                        </span>
                        {decision.context}
                      </div>
                    )}
                    {decision?.constraints && (
                      <div className="text-[11px] text-slate-400">
                        <span className="text-slate-500 font-mono block text-[10px] uppercase">
                          Constraints
                        </span>
                        {decision.constraints}
                      </div>
                    )}
                  </div>

                  {reconciliationFindings && Object.keys(reconciliationFindings).length > 0 && (
                    <div className="bg-[#0A111A] border border-white/[0.08] rounded-sm p-5 space-y-3">
                      <div className="font-semibold text-xs text-white flex items-center gap-1.5">
                        <Target size={14} className="text-cyan-400" />
                        <span>Reconciliation Agent Synthesis (Phase 3A Contract)</span>
                      </div>
                      <div className="text-[11px] font-mono text-cyan-300 bg-cyan-500/10 p-2 rounded-sm border border-cyan-500/20">
                        Status: {reconciliationFindings.status || 'RECONCILIATION_ONLY'} • Final recommendation scoring deferred to Phase 5
                      </div>
                      {reconciliationFindings.summary && (
                        <p className="text-xs text-slate-300 leading-relaxed">
                          {reconciliationFindings.summary}
                        </p>
                      )}
                      {reconciliationFindings.agreements && reconciliationFindings.agreements.length > 0 && (
                        <div className="space-y-1">
                          <span className="text-[10px] font-mono uppercase text-emerald-400 font-semibold">
                            Agreements
                          </span>
                          <ul className="text-xs text-slate-300 list-disc list-inside space-y-0.5">
                            {reconciliationFindings.agreements.map((a: string, i: number) => (
                              <li key={i}>{a}</li>
                            ))}
                          </ul>
                        </div>
                      )}
                      {reconciliationFindings.limitations && reconciliationFindings.limitations.length > 0 && (
                        <div className="space-y-1">
                          <span className="text-[10px] font-mono uppercase text-amber-400 font-semibold">
                            Recognized Evidence Limitations
                          </span>
                          <ul className="text-xs text-slate-300 list-disc list-inside space-y-0.5">
                            {reconciliationFindings.limitations.map((l: string, i: number) => (
                              <li key={i}>{l}</li>
                            ))}
                          </ul>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )}

              {activeTab === 'workflow' && (
                <div className="bg-[#0A111A] border border-white/[0.08] rounded-sm p-5 space-y-4">
                  <div className="font-semibold text-xs text-white pb-2 border-b border-white/[0.06]">
                    Specialist Execution Records & Structured Outputs
                  </div>
                  <div className="space-y-3">
                    {ORDERED_AGENT_KEYS.map((agentKey) => {
                      const rec = executionMap[agentKey];
                      const meta = AGENT_META[agentKey];
                      return (
                        <div
                          key={agentKey}
                          className="p-3 rounded-sm border border-white/[0.04] bg-[#071019] space-y-2 text-xs"
                        >
                          <div className="flex items-center justify-between">
                            <span className="font-semibold text-white">{meta.name}</span>
                            <span className="font-mono text-[10px] text-slate-400">
                              {rec ? rec.status : 'PENDING'}
                            </span>
                          </div>
                          {rec?.structured_output ? (
                            <pre className="text-[10px] font-mono text-slate-300 bg-[#0E1722] p-2 rounded-sm border border-white/[0.04] overflow-x-auto max-h-48">
                              {JSON.stringify(rec.structured_output, null, 2)}
                            </pre>
                          ) : (
                            <div className="text-[11px] text-slate-500 italic">
                              {rec?.error_message
                                ? `Error: ${rec.error_message}`
                                : 'Execution record not yet finalized.'}
                            </div>
                          )}
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}

              {activeTab === 'evidence' && (
                <div className="bg-[#0A111A] border border-white/[0.08] rounded-sm p-5 space-y-4">
                  <div className="font-semibold text-xs text-white pb-2 border-b border-white/[0.06]">
                    Retrieved Citations & Knowledge Base Lineage
                  </div>
                  {decision?.citations && decision.citations.length > 0 ? (
                    <div className="space-y-2">
                      {decision.citations.map((c, i) => (
                        <div
                          key={i}
                          className="p-3 rounded-sm border border-white/[0.04] bg-[#071019] text-xs space-y-1"
                        >
                          <div className="flex items-center gap-2 font-mono text-[10px] text-cyan-400">
                            <FileText size={12} />
                            <span>CITATION #{i + 1}</span>
                            <span className="text-emerald-400 px-1 py-0.2 bg-emerald-500/10 border border-emerald-500/20 rounded-xs">
                              REAL_PUBLIC_DATA
                            </span>
                          </div>
                          <p className="text-slate-300 font-mono text-[11px] leading-relaxed">
                            {c}
                          </p>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="text-slate-400 text-xs py-4 text-center">
                      No citations attached to this decision run.
                    </div>
                  )}
                </div>
              )}

              {activeTab === 'finance' && (
                <div className="bg-[#0A111A] border border-white/[0.08] rounded-sm p-5 space-y-4">
                  <div className="font-semibold text-xs text-white pb-2 border-b border-white/[0.06] flex items-center justify-between">
                    <span>Deterministic Financial Calculations (Python Backend)</span>
                    <span className="text-[10px] font-mono text-emerald-400 bg-emerald-500/10 px-2 py-0.5 border border-emerald-500/20 rounded-sm">
                      Zero LLM Arithmetic
                    </span>
                  </div>

                  {financeFindings && Object.keys(financeFindings).length > 0 ? (
                    <div className="space-y-4 text-xs">
                      {financeFindings.calculated_metrics && (
                        <div className="space-y-2">
                          <span className="text-[10px] font-mono text-slate-400 uppercase font-semibold">
                            Calculated Performance Metrics
                          </span>
                          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                            {Object.entries(financeFindings.calculated_metrics).map(
                              ([k, v]: [string, any]) => (
                                <div
                                  key={k}
                                  className="p-2.5 rounded-sm bg-[#071019] border border-white/[0.04] flex items-center justify-between"
                                >
                                  <span className="text-slate-400 font-mono text-[11px]">
                                    {k.replace(/_/g, ' ').toUpperCase()}
                                  </span>
                                  <span className="text-white font-mono font-semibold">
                                    {typeof v === 'number' ? `${v}%` : String(v)}
                                  </span>
                                </div>
                              )
                            )}
                          </div>
                        </div>
                      )}

                      {financeFindings.formulas_used && (
                        <div className="space-y-1.5">
                          <span className="text-[10px] font-mono text-slate-400 uppercase font-semibold">
                            Formulas Evaluated
                          </span>
                          <div className="p-3 bg-[#071019] rounded-sm border border-white/[0.04] space-y-1 text-[11px] font-mono text-slate-300">
                            {Object.entries(financeFindings.formulas_used).map(([k, f]: [string, any]) => (
                              <div key={k}>
                                <span className="text-cyan-400">{k}:</span> {f}
                              </div>
                            ))}
                          </div>
                        </div>
                      )}

                      {financeFindings.reported_metrics && (
                        <div className="space-y-1.5">
                          <span className="text-[10px] font-mono text-slate-400 uppercase font-semibold">
                            Reported 10-K Baseline Inputs ($M)
                          </span>
                          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                            {Object.entries(financeFindings.reported_metrics).map(
                              ([k, v]: [string, any]) => (
                                <div
                                  key={k}
                                  className="p-2 bg-[#071019] rounded-sm border border-white/[0.04] text-[10px] font-mono"
                                >
                                  <div className="text-slate-500 truncate">{k}</div>
                                  <div className="text-slate-200 font-semibold mt-0.5">
                                    ${Number(v).toLocaleString()}M
                                  </div>
                                </div>
                              )
                            )}
                          </div>
                        </div>
                      )}
                    </div>
                  ) : (
                    <div className="text-slate-400 text-xs py-4 text-center">
                      Finance analysis execution record is pending.
                    </div>
                  )}
                </div>
              )}
            </div>

            {/* ── RIGHT PANE: Evidence & Context Panel (3 Cols) ───────────── */}
            <div className="lg:col-span-3 space-y-4">
              <div className="bg-[#0A111A] border border-white/[0.08] rounded-sm p-4 space-y-3 text-xs">
                <div className="flex items-center gap-2 font-semibold text-white pb-2 border-b border-white/[0.06]">
                  <FileText size={14} className="text-cyan-400" />
                  <span>Ground Truth Lineage</span>
                </div>
                <div className="space-y-2">
                  <div className="text-[11px] text-slate-400">
                    <span className="text-slate-500 block font-mono text-[10px]">PRIMARY FILING</span>
                    {isAutomotive
                      ? 'Ford Motor Co. CY2023 Form 10-K (Model e & Pro)'
                      : 'Walmart FY2024 Form 10-K (100 pgs)'}
                  </div>
                  <div className="text-[11px] text-slate-400">
                    <span className="text-slate-500 block font-mono text-[10px]">QDRANT STORE</span>
                    {isAutomotive
                      ? '4,037 Chunks / 768 Dimensions (automotive_knowledge_base)'
                      : '14,549 Chunks / 768 Dimensions'}
                  </div>
                  <div className="text-[11px] text-slate-400">
                    <span className="text-slate-500 block font-mono text-[10px]">PROVENANCE TIER</span>
                    <span className="text-emerald-400 font-mono font-medium">REAL_PUBLIC_DATA</span>
                  </div>
                </div>
              </div>

              <div className="bg-[#0A111A] border border-white/[0.08] rounded-sm p-4 space-y-2 text-xs">
                <div className="font-semibold text-slate-300 flex items-center gap-1.5">
                  <ShieldCheck size={13} className="text-emerald-400" />
                  <span>Audit Assurance</span>
                </div>
                <p className="text-[11px] text-slate-400 leading-relaxed">
                  Every intermediate agent trace and tool invocation is recorded in PostgreSQL with SHA-256 source citations to guarantee complete enterprise auditability.
                </p>
              </div>
            </div>
          </div>
        </div>
      </AppShell>
    </ProtectedRoute>
  );
}
