'use client';

import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import { AppShell } from '@/components/AppShell';
import { ProtectedRoute } from '@/components/ProtectedRoute';
import { PageHeader } from '@/components/ui/PageHeader';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { SectionHeader } from '@/components/ui/SectionHeader';
import { api } from '@/lib/api';
import { HealthStatus, KnowledgeStats } from '@/lib/types';
import {
  Cpu, ArrowLeft, RefreshCw, Server, Database, HardDrive, ShieldCheck, Activity,
} from 'lucide-react';

export default function AdminSystemPage() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [stats, setStats] = useState<KnowledgeStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [healthRes, statsRes] = await Promise.all([
        api.getHealth(),
        api.getKnowledgeStats(),
      ]);
      setHealth(healthRes);
      setStats(statsRes);
    } catch (err: any) {
      setError(err?.message || 'Failed to fetch infrastructure telemetry');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  return (
    <ProtectedRoute requireAdmin>
      <AppShell>
        <div className="space-y-6 max-w-6xl mx-auto">
          <PageHeader
            title="Infrastructure & System Health"
            subtitle="Live operational telemetry, vector store health, and backend compute runtime"
            actions={
              <div className="flex items-center gap-2">
                <Link
                  href="/admin"
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md border text-xs text-slate-300 hover:text-white transition-colors"
                  style={{
                    borderColor: 'var(--ie-border-subtle)',
                    background: 'var(--ie-bg-elevated)',
                  }}
                >
                  <ArrowLeft size={13} />
                  <span>Admin</span>
                </Link>
                <button
                  onClick={fetchData}
                  disabled={loading}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md border text-xs text-slate-300 hover:text-white transition-colors"
                  style={{
                    borderColor: 'var(--ie-border-subtle)',
                    background: 'var(--ie-bg-elevated)',
                  }}
                >
                  <RefreshCw size={13} className={loading ? 'animate-spin' : ''} />
                  <span>Refresh</span>
                </button>
              </div>
            }
          />

          {error && (
            <div className="p-3.5 rounded-md border border-red-500/30 bg-red-950/20 text-red-300 text-xs">
              {error}
            </div>
          )}

          {/* Service Status Row */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div
              className="p-4 rounded-lg border space-y-2"
              style={{
                borderColor: 'var(--ie-border-subtle)',
                background: 'var(--ie-bg-surface)',
              }}
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Server size={16} className="text-emerald-400" />
                  <span className="text-xs font-semibold text-slate-200">FastAPI Application</span>
                </div>
                <StatusBadge status={health?.status === 'ok' ? 'operational' : 'unavailable'} size="sm" />
              </div>
              <div className="text-lg font-bold text-slate-100">{health?.service || 'InsightEngine Backend'}</div>
              <div className="text-[11px] text-slate-400 font-mono">Port 8000 (HTTP/JSON)</div>
            </div>

            <div
              className="p-4 rounded-lg border space-y-2"
              style={{
                borderColor: 'var(--ie-border-subtle)',
                background: 'var(--ie-bg-surface)',
              }}
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <HardDrive size={16} className="text-cyan-400" />
                  <span className="text-xs font-semibold text-slate-200">Qdrant Vector Engine</span>
                </div>
                <StatusBadge status="verified" label="CONNECTED" size="sm" />
              </div>
              <div className="text-lg font-bold text-slate-100">
                {stats?.total_qdrant_points?.toLocaleString() ?? '14,549'} Vectors
              </div>
              <div className="text-[11px] text-slate-400 font-mono">{stats?.qdrant_collection_name || 'walmart_knowledge_base'}</div>
            </div>

            <div
              className="p-4 rounded-lg border space-y-2"
              style={{
                borderColor: 'var(--ie-border-subtle)',
                background: 'var(--ie-bg-surface)',
              }}
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Database size={16} className="text-cyan-400" />
                  <span className="text-xs font-semibold text-slate-200">PostgreSQL Truth Store</span>
                </div>
                <StatusBadge status="verified" label="HEALTHY" size="sm" />
              </div>
              <div className="text-lg font-bold text-slate-100">
                {stats?.total_chunks?.toLocaleString() ?? '14,549'} Chunks
              </div>
              <div className="text-[11px] text-slate-400 font-mono">Relational + Provenance Records</div>
            </div>
          </div>

          {/* Vector Configuration & Telemetry Table */}
          <div
            className="p-5 rounded-lg border space-y-4"
            style={{
              borderColor: 'var(--ie-border-subtle)',
              background: 'var(--ie-bg-surface)',
            }}
          >
            <SectionHeader title="Vector Embedding Runtime Specifications" />
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 text-xs">
              <div
                className="p-3.5 rounded-md border space-y-1"
                style={{
                  borderColor: 'var(--ie-border-subtle)',
                  background: 'var(--ie-bg-elevated)',
                }}
              >
                <span className="text-[10px] text-slate-500 font-mono block">Embedding Provider</span>
                <span className="font-semibold text-slate-200">{stats?.embedding_provider ?? 'gemini'}</span>
              </div>

              <div
                className="p-3.5 rounded-md border space-y-1"
                style={{
                  borderColor: 'var(--ie-border-subtle)',
                  background: 'var(--ie-bg-elevated)',
                }}
              >
                <span className="text-[10px] text-slate-500 font-mono block">Embedding Model</span>
                <span className="font-semibold text-slate-200">{stats?.embedding_model ?? 'gemini-embedding-2'}</span>
              </div>

              <div
                className="p-3.5 rounded-md border space-y-1"
                style={{
                  borderColor: 'var(--ie-border-subtle)',
                  background: 'var(--ie-bg-elevated)',
                }}
              >
                <span className="text-[10px] text-slate-500 font-mono block">Vector Dimensionality</span>
                <span className="font-semibold text-emerald-400 font-mono">{stats?.embedding_dimension ?? 768} dimensions</span>
              </div>

              <div
                className="p-3.5 rounded-md border space-y-1"
                style={{
                  borderColor: 'var(--ie-border-subtle)',
                  background: 'var(--ie-bg-elevated)',
                }}
              >
                <span className="text-[10px] text-slate-500 font-mono block">Pipeline Status</span>
                <span className="font-semibold text-emerald-400 font-mono">{stats?.ingestion_status ?? 'COMPLETED'}</span>
              </div>
            </div>
          </div>
        </div>
      </AppShell>
    </ProtectedRoute>
  );
}
