'use client';

import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import { AppShell } from '@/components/AppShell';
import { ProtectedRoute } from '@/components/ProtectedRoute';
import { PageHeader } from '@/components/ui/PageHeader';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { SectionHeader } from '@/components/ui/SectionHeader';
import { api } from '@/lib/api';
import { IngestionRunItem } from '@/lib/types';
import {
  Layers, ArrowLeft, RefreshCw, CheckCircle2, Clock, Calendar, AlertCircle,
} from 'lucide-react';

export default function AdminIngestionPage() {
  const [runs, setRuns] = useState<IngestionRunItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchData = async () => {
    setLoading(true);
    setError(null);
    try {
      const runsRes = await api.getKnowledgeRuns();
      setRuns(runsRes);
    } catch (err: any) {
      setError(err?.message || 'Failed to fetch ingestion runs');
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
            title="Ingestion Pipeline Supervision"
            subtitle="Historical batch ingestion runs, vector embedding audits, and chunk extraction telemetry"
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

          {/* Ingestion Runs Table */}
          <div
            className="rounded-lg border overflow-hidden"
            style={{
              borderColor: 'var(--ie-border-subtle)',
              background: 'var(--ie-bg-surface)',
            }}
          >
            <div
              className="p-4 border-b flex items-center justify-between"
              style={{
                borderColor: 'var(--ie-border-subtle)',
                background: 'var(--ie-bg-elevated)',
              }}
            >
              <div className="flex items-center gap-2">
                <Layers size={15} className="text-cyan-400" />
                <h3 className="text-xs font-semibold text-slate-200">
                  Execution Run Audit Log ({runs.length})
                </h3>
              </div>
              <span className="text-[11px] font-mono text-slate-400">PostgreSQL Audit Ledger</span>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr
                    className="border-b text-[11px] text-slate-400 uppercase tracking-wider"
                    style={{ borderColor: 'var(--ie-border-subtle)' }}
                  >
                    <th className="p-3">Run ID</th>
                    <th className="p-3">Trigger / Source</th>
                    <th className="p-3">Status</th>
                    <th className="p-3">Processed</th>
                    <th className="p-3">Duration</th>
                    <th className="p-3">Started At</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/40">
                  {loading ? (
                    <tr>
                      <td colSpan={6} className="p-6 text-center text-slate-500 text-xs">
                        Loading ingestion runs...
                      </td>
                    </tr>
                  ) : runs.length === 0 ? (
                    <tr>
                      <td colSpan={6} className="p-6 text-center text-slate-500 text-xs">
                        No ingestion runs logged.
                      </td>
                    </tr>
                  ) : (
                    runs.map((r) => (
                      <tr key={r.run_id} className="hover:bg-slate-800/20 transition-colors">
                        <td className="p-3 font-mono text-[11px] text-cyan-300 select-all">
                          {r.run_id.slice(0, 8)}...
                        </td>
                        <td className="p-3 text-slate-200 font-medium font-mono text-[11px]">
                          {r.source_id}
                        </td>
                        <td className="p-3">
                          <StatusBadge status={r.status} size="sm" />
                        </td>
                        <td className="p-3 font-mono text-slate-300">
                          {r.chunks_created?.toLocaleString() ?? r.records_processed?.toLocaleString() ?? '—'}
                        </td>
                        <td className="p-3 font-mono text-slate-400 text-[11px]">
                          {r.completed_at ? new Date(r.completed_at).toLocaleTimeString() : '—'}
                        </td>
                        <td className="p-3 text-slate-400 font-mono text-[11px]">
                          {r.started_at ? new Date(r.started_at).toLocaleString() : '—'}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </AppShell>
    </ProtectedRoute>
  );
}
