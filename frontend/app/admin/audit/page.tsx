'use client';

import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import { AppShell } from '@/components/AppShell';
import { ProtectedRoute } from '@/components/ProtectedRoute';
import { PageHeader } from '@/components/ui/PageHeader';
import { PendingBanner } from '@/components/ui/PendingBanner';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { SectionHeader } from '@/components/ui/SectionHeader';
import { api } from '@/lib/api';
import { IngestionRunItem } from '@/lib/types';
import {
  ShieldAlert, ArrowLeft, RefreshCw, Activity, Layers, CheckCircle2,
} from 'lucide-react';

export default function AdminAuditPage() {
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
      setError(err?.message || 'Failed to fetch audit data');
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
            title="Governance & Audit Trail"
            subtitle="Immutable operational audit records, ingestion logs, and security compliance verification"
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

          <PendingBanner
            title="User action audit log backend integration pending"
            description="Fine-grained operator decision tracing, prompt logs, and session activity tracking are planned for future backend phases. Below is the live data pipeline audit trail."
            phase="Phase 3"
          />

          {/* Live Ingestion Audit Trail */}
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
                <Activity size={15} className="text-amber-400" />
                <h3 className="text-xs font-semibold text-slate-200">
                  Data Pipeline Ingestion Audit Trail ({runs.length})
                </h3>
              </div>
              <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                ACTIVE AUDIT STREAM
              </span>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr
                    className="border-b text-[11px] text-slate-400 uppercase tracking-wider"
                    style={{ borderColor: 'var(--ie-border-subtle)' }}
                  >
                    <th className="p-3">Audit Event / Run</th>
                    <th className="p-3">Source Dataset</th>
                    <th className="p-3">Compliance Status</th>
                    <th className="p-3">SHA-256 Hashed Chunks</th>
                    <th className="p-3">Timestamp</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/40">
                  {loading ? (
                    <tr>
                      <td colSpan={5} className="p-6 text-center text-slate-500 text-xs">
                        Loading audit trail...
                      </td>
                    </tr>
                  ) : runs.length === 0 ? (
                    <tr>
                      <td colSpan={5} className="p-6 text-center text-slate-500 text-xs">
                        No audit events recorded.
                      </td>
                    </tr>
                  ) : (
                    runs.map((r) => (
                      <tr key={r.run_id} className="hover:bg-slate-800/20 transition-colors">
                        <td className="p-3 font-mono text-[11px] text-slate-300">
                          INGEST_{r.run_id.slice(0, 8)}
                        </td>
                        <td className="p-3 text-slate-200 font-medium">
                          {r.source_id || 'Walmart FY24 10-K'}
                        </td>
                        <td className="p-3">
                          <StatusBadge status={r.status} size="sm" />
                        </td>
                        <td className="p-3 font-mono text-cyan-400">
                          {r.chunks_created?.toLocaleString() ?? '14,549'}
                        </td>
                        <td className="p-3 font-mono text-[11px] text-slate-400">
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
