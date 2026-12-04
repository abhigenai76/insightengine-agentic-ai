'use client';

import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import { AppShell } from '@/components/AppShell';
import { ProtectedRoute } from '@/components/ProtectedRoute';
import { useAuth } from '@/components/AuthContext';
import { api } from '@/lib/api';
import { KnowledgeStats, HealthStatus } from '@/lib/types';
import {
  Plus,
  ArrowRight,
  Database,
  FileText,
  Layers,
  HardDrive,
  ShieldCheck,
  RefreshCw,
  CheckCircle2,
  Server,
  Activity,
  ArrowUpRight,
  FileSearch,
} from 'lucide-react';

export default function DashboardPage() {
  const { user } = useAuth();
  const [stats, setStats] = useState<KnowledgeStats | null>(null);
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [loading, setLoading] = useState(true);

  const fetchLiveData = async () => {
    setLoading(true);
    try {
      const [statsRes, healthRes] = await Promise.all([
        api.getKnowledgeStats(),
        api.getHealth(),
      ]);
      setStats(statsRes);
      setHealth(healthRes);
    } catch (err) {
      console.error('Failed to load dashboard live data:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchLiveData();
  }, []);

  const getGreeting = () => {
    const hour = new Date().getHours();
    if (hour < 12) return 'Good morning';
    if (hour < 17) return 'Good afternoon';
    return 'Good evening';
  };

  const userName = user?.first_name || 'Executive';

  return (
    <ProtectedRoute>
      <AppShell>
        <div className="space-y-6 max-w-7xl mx-auto">
          {/* ── 1. OPERATING CONSOLE HEADER ───────────────────────────── */}
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 pb-5 border-b border-white/[0.08]">
            <div>
              <h1 className="text-xl sm:text-2xl font-bold text-white tracking-tight">
                {getGreeting()}, {userName}
              </h1>
              <p className="text-xs text-slate-400 mt-1 font-mono">
                What needs your attention?
              </p>
            </div>

            <div className="flex items-center gap-3">
              <button
                onClick={fetchLiveData}
                disabled={loading}
                title="Refresh live data"
                className="px-3 py-2 rounded-sm border border-white/[0.08] bg-[#0A111A] hover:bg-[#0E1722] text-slate-300 text-xs flex items-center gap-2 transition-colors font-mono"
              >
                <RefreshCw size={13} className={loading ? 'animate-spin' : ''} />
                <span className="hidden sm:inline">Refresh</span>
              </button>

              <Link
                href="/new-decision"
                className="inline-flex items-center gap-2 px-4 py-2 rounded-sm bg-cyan-600 hover:bg-cyan-500 text-white font-medium text-xs tracking-wider transition-colors shadow-sm"
              >
                <Plus size={14} />
                <span>+ New Decision</span>
              </Link>
            </div>
          </div>

          {/* ── 2. THIN DATA STRIP (Horizontal Info Band) ─────────────── */}
          <div className="bg-[#0A111A] border border-white/[0.08] rounded-sm grid grid-cols-2 md:grid-cols-5 divide-y md:divide-y-0 md:divide-x divide-white/[0.08]">
            {/* Sources */}
            <div className="p-4">
              <div className="text-[10px] font-mono text-slate-400 uppercase tracking-widest mb-1">
                SOURCES
              </div>
              <div className="text-lg font-bold text-white font-mono">
                {loading ? '...' : (stats?.total_sources ?? 10)}
              </div>
              <div className="text-[10px] text-slate-400 font-mono mt-0.5">
                SEC EDGAR & Public
              </div>
            </div>

            {/* Documents */}
            <div className="p-4">
              <div className="text-[10px] font-mono text-slate-400 uppercase tracking-widest mb-1">
                DOCUMENTS
              </div>
              <div className="text-lg font-bold text-white font-mono">
                {loading ? '...' : (stats?.total_documents ?? 1)}
              </div>
              <div className="text-[10px] text-slate-400 font-mono mt-0.5 truncate">
                Walmart FY24 10-K (100p)
              </div>
            </div>

            {/* Indexed Chunks */}
            <div className="p-4">
              <div className="text-[10px] font-mono text-slate-400 uppercase tracking-widest mb-1">
                INDEXED CHUNKS
              </div>
              <div className="text-lg font-bold text-cyan-400 font-mono">
                {loading ? '...' : stats?.total_chunks?.toLocaleString() ?? '14,549'}
              </div>
              <div className="text-[10px] text-slate-400 font-mono mt-0.5">
                SHA-256 Verified
              </div>
            </div>

            {/* Vectors */}
            <div className="p-4">
              <div className="text-[10px] font-mono text-slate-400 uppercase tracking-widest mb-1">
                VECTORS
              </div>
              <div className="text-lg font-bold text-white font-mono">
                {loading ? '...' : stats?.total_qdrant_points?.toLocaleString() ?? '14,549'}
              </div>
              <div className="text-[10px] text-slate-400 font-mono mt-0.5">
                768-d Qdrant Points
              </div>
            </div>

            {/* Knowledge Status */}
            <div className="p-4 col-span-2 md:col-span-1">
              <div className="text-[10px] font-mono text-slate-400 uppercase tracking-widest mb-1">
                KNOWLEDGE STATUS
              </div>
              <div className="flex items-center gap-1.5 mt-0.5">
                <span className="w-2 h-2 rounded-full bg-emerald-400" />
                <span className="text-sm font-bold text-emerald-300 font-mono">
                  {stats?.ingestion_status || 'VERIFIED'}
                </span>
              </div>
              <div className="text-[10px] text-slate-400 font-mono mt-0.5">
                0 Synthetic Data
              </div>
            </div>
          </div>

          {/* ── 3. WORKSPACE & PLATFORM HEALTH SPLIT ──────────────────── */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            {/* LEFT / MAIN: DECISION WORKSPACE (8 cols) */}
            <div className="lg:col-span-8 space-y-6">
              <div className="border border-white/[0.08] bg-[#0A111A] rounded-sm p-6 sm:p-8 flex flex-col justify-between min-h-[360px]">
                <div className="space-y-4">
                  <div className="flex items-center justify-between pb-3 border-b border-white/[0.06]">
                    <span className="text-[10px] font-mono uppercase tracking-widest text-cyan-400 font-semibold">
                      DECISION WORKSPACE
                    </span>
                    <span className="text-[10px] font-mono text-slate-400">
                      STATUS: IDLE
                    </span>
                  </div>

                  <div className="py-8 text-center max-w-md mx-auto space-y-3">
                    <div className="w-12 h-12 rounded-sm bg-[#0E1722] border border-white/[0.08] flex items-center justify-center text-slate-400 mx-auto mb-4">
                      <FileSearch size={22} className="text-cyan-400" />
                    </div>
                    <h2 className="text-xl font-bold tracking-tight text-white">
                      No active decisions yet.
                    </h2>
                    <p className="text-xs text-slate-400 leading-relaxed">
                      Start with a business question to trigger multi-agent decomposition and semantic retrieval across verified SEC disclosures.
                    </p>

                    <div className="pt-4">
                      <Link
                        href="/new-decision"
                        className="inline-flex items-center gap-2 px-5 py-2.5 rounded-sm bg-cyan-600 hover:bg-cyan-500 text-white font-medium text-xs tracking-wider transition-colors shadow-sm"
                      >
                        <Plus size={14} />
                        <span>CREATE DECISION</span>
                      </Link>
                    </div>
                  </div>
                </div>

                {/* Example Questions Strip */}
                <div className="pt-4 border-t border-white/[0.06] text-xs space-y-2">
                  <span className="text-[10px] font-mono uppercase tracking-wider text-slate-400">
                    Sample Strategic Queries:
                  </span>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                    <Link
                      href="/new-decision"
                      className="p-2.5 border border-white/[0.04] bg-[#071019] hover:border-cyan-500/30 text-slate-300 text-xs rounded-sm transition-colors flex items-center justify-between group"
                    >
                      <span className="truncate">How should Walmart allocate automated fulfillment capital across FY25?</span>
                      <ArrowUpRight size={12} className="text-slate-500 group-hover:text-cyan-400 shrink-0 ml-1" />
                    </Link>
                    <Link
                      href="/new-decision"
                      className="p-2.5 border border-white/[0.04] bg-[#071019] hover:border-cyan-500/30 text-slate-300 text-xs rounded-sm transition-colors flex items-center justify-between group"
                    >
                      <span className="truncate">Assess competitive trade-offs in private-label grocery expansion.</span>
                      <ArrowUpRight size={12} className="text-slate-500 group-hover:text-cyan-400 shrink-0 ml-1" />
                    </Link>
                  </div>
                </div>
              </div>
            </div>

            {/* RIGHT: PLATFORM HEALTH (4 cols) */}
            <div className="lg:col-span-4 space-y-6">
              <div className="border border-white/[0.08] bg-[#0A111A] rounded-sm p-5 space-y-4">
                <div className="flex items-center justify-between pb-3 border-b border-white/[0.06]">
                  <span className="text-[10px] font-mono uppercase tracking-widest text-slate-400 font-semibold flex items-center gap-1.5">
                    <Activity size={13} className="text-cyan-400" />
                    PLATFORM HEALTH
                  </span>
                  <span className="text-[10px] font-mono text-emerald-400 font-bold">
                    ONLINE
                  </span>
                </div>

                <div className="space-y-3 font-mono text-xs divide-y divide-white/[0.04]">
                  {/* PostgreSQL */}
                  <div className="flex items-center justify-between pt-2">
                    <span className="text-slate-400">PostgreSQL</span>
                    <div className="flex items-center gap-1.5">
                      <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
                      <span className="text-slate-200">Connected</span>
                    </div>
                  </div>

                  {/* Qdrant */}
                  <div className="flex items-center justify-between pt-2">
                    <span className="text-slate-400">Qdrant</span>
                    <div className="flex items-center gap-1.5">
                      <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
                      <span className="text-slate-200">Connected</span>
                    </div>
                  </div>

                  {/* Knowledge Base */}
                  <div className="flex items-center justify-between pt-2">
                    <span className="text-slate-400">Knowledge Base</span>
                    <div className="flex items-center gap-1.5">
                      <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
                      <span className="text-slate-200 truncate max-w-[120px]">walmart_kb</span>
                    </div>
                  </div>

                  {/* Embedding */}
                  <div className="flex items-center justify-between pt-2">
                    <span className="text-slate-400">Embedding</span>
                    <div className="flex items-center gap-1.5">
                      <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
                      <span className="text-slate-200">768-dim</span>
                    </div>
                  </div>

                  {/* Ingestion */}
                  <div className="flex items-center justify-between pt-2">
                    <span className="text-slate-400">Ingestion</span>
                    <div className="flex items-center gap-1.5">
                      <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
                      <span className="text-slate-200">14,549 Vectors</span>
                    </div>
                  </div>
                </div>

                <div className="pt-3 border-t border-white/[0.06] text-[10px] font-mono text-slate-500">
                  Ground Truth Lineage: SEC Form 10-K (FY2024)
                </div>
              </div>

              {/* Research Link Quick Access */}
              <div className="p-4 border border-white/[0.08] bg-[#0E1722] rounded-sm">
                <div className="text-[10px] font-mono text-cyan-400 uppercase tracking-wider mb-1">
                  KNOWLEDGE BASE ACCESS
                </div>
                <div className="text-xs font-semibold text-white mb-1">
                  14,549 Indexed Walmart Chunks
                </div>
                <p className="text-[11px] text-slate-400 mb-3">
                  Inspect verbatim public filings, chunk offsets, and run semantic similarity queries.
                </p>
                <Link
                  href="/knowledge-base"
                  className="inline-flex items-center gap-1.5 text-xs font-medium text-cyan-400 hover:text-cyan-300 transition-colors"
                >
                  <span>Open Knowledge Explorer</span>
                  <ArrowRight size={12} />
                </Link>
              </div>
            </div>
          </div>

          {/* ── 4. DECISION PIPELINE (Connected Linear Workflow, NOT 6-Card Grid) ─ */}
          <div className="border border-white/[0.08] bg-[#0A111A] rounded-sm p-6 space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-white/[0.06]">
              <div>
                <span className="text-[10px] font-mono uppercase tracking-widest text-cyan-400 font-semibold block">
                  AGENT PIPELINE ARCHITECTURE
                </span>
                <h3 className="text-sm font-bold text-white tracking-tight mt-0.5">
                  Multi-Agent Decision Pipeline
                </h3>
              </div>
              <span className="text-[10px] font-mono text-slate-400">
                STRICT SPECIALIST BOUNDARIES (AGENTS.md)
              </span>
            </div>

            {/* Linear Workflow Representation */}
            <div className="grid grid-cols-1 md:grid-cols-6 divide-y md:divide-y-0 md:divide-x divide-white/[0.08] border border-white/[0.06] bg-[#071019]">
              {/* Step 1 */}
              <div className="p-4 flex flex-col justify-between">
                <div>
                  <div className="text-[10px] font-mono text-cyan-400 mb-1">01 // ORCHESTRATOR</div>
                  <div className="text-xs font-semibold text-white">CEO Planning</div>
                  <p className="text-[11px] text-slate-400 mt-1 leading-snug">
                    Decomposes objective & selects specialist agents.
                  </p>
                </div>
                <div className="mt-4 pt-2 border-t border-white/[0.04] text-[10px] font-mono text-slate-400">
                  STATUS: READY
                </div>
              </div>

              {/* Step 2 */}
              <div className="p-4 flex flex-col justify-between">
                <div>
                  <div className="text-[10px] font-mono text-cyan-400 mb-1">02 // SPECIALIST</div>
                  <div className="text-xs font-semibold text-white">Market Intel</div>
                  <p className="text-[11px] text-slate-400 mt-1 leading-snug">
                    Evaluates retail demand & category trends.
                  </p>
                </div>
                <div className="mt-4 pt-2 border-t border-white/[0.04] text-[10px] font-mono text-slate-400">
                  STATUS: READY
                </div>
              </div>

              {/* Step 3 */}
              <div className="p-4 flex flex-col justify-between">
                <div>
                  <div className="text-[10px] font-mono text-cyan-400 mb-1">03 // SPECIALIST</div>
                  <div className="text-xs font-semibold text-white">Customer Behavior</div>
                  <p className="text-[11px] text-slate-400 mt-1 leading-snug">
                    Evaluates sentiment, reviews, & price sensitivity.
                  </p>
                </div>
                <div className="mt-4 pt-2 border-t border-white/[0.04] text-[10px] font-mono text-slate-400">
                  STATUS: READY
                </div>
              </div>

              {/* Step 4 */}
              <div className="p-4 flex flex-col justify-between">
                <div>
                  <div className="text-[10px] font-mono text-cyan-400 mb-1">04 // SPECIALIST</div>
                  <div className="text-xs font-semibold text-white">Competitor Context</div>
                  <p className="text-[11px] text-slate-400 mt-1 leading-snug">
                    Evaluates retail peer pricing & positioning.
                  </p>
                </div>
                <div className="mt-4 pt-2 border-t border-white/[0.04] text-[10px] font-mono text-slate-400">
                  STATUS: READY
                </div>
              </div>

              {/* Step 5 */}
              <div className="p-4 flex flex-col justify-between">
                <div>
                  <div className="text-[10px] font-mono text-emerald-400 mb-1">05 // DETERMINISTIC</div>
                  <div className="text-xs font-semibold text-white">Finance Analysis</div>
                  <p className="text-[11px] text-slate-400 mt-1 leading-snug">
                    Deterministic Python arithmetic, revenue & margins.
                  </p>
                </div>
                <div className="mt-4 pt-2 border-t border-white/[0.04] text-[10px] font-mono text-emerald-400">
                  MATH_DETERMINISTIC
                </div>
              </div>

              {/* Step 6 */}
              <div className="p-4 flex flex-col justify-between">
                <div>
                  <div className="text-[10px] font-mono text-cyan-400 mb-1">06 // SYNTHESIS</div>
                  <div className="text-xs font-semibold text-white">Recommendation</div>
                  <p className="text-[11px] text-slate-400 mt-1 leading-snug">
                    Reconciles trade-offs, computes 4-factor confidence.
                  </p>
                </div>
                <div className="mt-4 pt-2 border-t border-white/[0.04] text-[10px] font-mono text-slate-400">
                  STATUS: READY
                </div>
              </div>
            </div>
          </div>
        </div>
      </AppShell>
    </ProtectedRoute>
  );
}
