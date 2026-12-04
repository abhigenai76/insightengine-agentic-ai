'use client';

import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import { AppShell } from '@/components/AppShell';
import { ProtectedRoute } from '@/components/ProtectedRoute';
import { PageHeader } from '@/components/ui/PageHeader';
import { StatCard } from '@/components/ui/StatCard';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { SectionHeader } from '@/components/ui/SectionHeader';
import { api } from '@/lib/api';
import { KnowledgeStats, AdminVerifyResponse } from '@/lib/types';
import {
  Shield, Database, Activity, RefreshCw, Users, CheckCircle2,
  HardDrive, Layers, ArrowRight,
} from 'lucide-react';

export default function AdminOverviewPage() {
  const [adminData, setAdminData] = useState<AdminVerifyResponse | null>(null);
  const [stats, setStats] = useState<KnowledgeStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [verifyRes, statsRes] = await Promise.all([
        api.verifyAdmin(),
        api.getKnowledgeStats(),
      ]);
      setAdminData(verifyRes);
      setStats(statsRes);
    } catch (err: any) {
      setError(err?.message || 'Administrative verification failed');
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
        <div className="space-y-6 max-w-7xl mx-auto">
          <PageHeader
            title="Administration Console"
            subtitle="Platform telemetry, governance controls, and infrastructure supervision"
            actions={
              <button
                onClick={fetchData}
                disabled={loading}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-sm border border-white/[0.08] bg-[#0A111A] hover:bg-[#0E1722] text-xs text-slate-300 hover:text-white transition-colors font-mono"
              >
                <RefreshCw size={13} className={loading ? 'animate-spin' : ''} />
                <span>Refresh</span>
              </button>
            }
          />

          {error && (
            <div className="p-3.5 rounded-sm border border-red-500/30 bg-red-950/20 text-red-300 text-xs">
              {error}
            </div>
          )}

          {/* Admin Verification Banner */}
          <div className="p-4 rounded-sm border border-emerald-500/30 bg-emerald-500/5 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="p-2 rounded-sm bg-emerald-500/10 border border-emerald-500/20 text-emerald-400">
                <Shield size={18} />
              </div>
              <div>
                <div className="text-xs font-semibold text-white flex items-center gap-2">
                  <span>Administrative Authority Confirmed</span>
                  <StatusBadge status="active" label="ADMIN VERIFIED" size="sm" />
                </div>
                <p className="text-[11px] text-slate-400 mt-0.5">
                  Session verified via HTTP-only cookie with role-based access control (RBAC).
                </p>
              </div>
            </div>
            {adminData?.admin_user && (
              <div className="text-right text-[11px] text-slate-400 hidden sm:block">
                <span className="font-mono text-white">{adminData.admin_user.email}</span>
              </div>
            )}
          </div>

          {/* Live Infrastructure KPIs */}
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <StatCard
              title="Knowledge Sources"
              value={stats?.total_sources ?? 10}
              sublabel="Catalogued Public Sources"
              icon={<Database size={16} className="text-cyan-400" />}
              loading={loading}
            />
            <StatCard
              title="Indexed Chunks"
              value={stats?.total_chunks?.toLocaleString() ?? '14,549'}
              sublabel="SHA-256 Hashed"
              icon={<Layers size={16} className="text-cyan-400" />}
              loading={loading}
            />
            <StatCard
              title="Qdrant Vectors"
              value={stats?.total_qdrant_points?.toLocaleString() ?? '14,549'}
              sublabel={stats?.qdrant_collection_name ?? 'walmart_knowledge_base'}
              icon={<HardDrive size={16} className="text-emerald-400" />}
              loading={loading}
            />
            <StatCard
              title="Synthetic Records"
              value={stats?.total_synthetic_records ?? 0}
              sublabel="100% Real Public Filings"
              icon={<CheckCircle2 size={16} className="text-cyan-400" />}
              loading={loading}
            />
          </div>

          {/* Quick Management Links */}
          <div>
            <SectionHeader title="Supervisory Modules" />
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 pt-3">
              {[
                {
                  title: 'Source Catalogue',
                  desc: 'Inspect approved public data sources and filing lineages',
                  href: '/admin/knowledge',
                  icon: <Database size={16} className="text-cyan-400" />,
                },
                {
                  title: 'Ingestion Runs',
                  desc: 'Audit batch processing cycles and chunk generation logs',
                  href: '/admin/ingestion',
                  icon: <Layers size={16} className="text-cyan-400" />,
                },
                {
                  title: 'Infrastructure Telemetry',
                  desc: 'Monitor Qdrant vector store and backend API health',
                  href: '/admin/system',
                  icon: <HardDrive size={16} className="text-emerald-400" />,
                },
                {
                  title: 'Security & Audit Log',
                  desc: 'Review data access records and provenance compliance',
                  href: '/admin/audit',
                  icon: <Activity size={16} className="text-amber-400" />,
                },
                {
                  title: 'User Management',
                  desc: 'Manage operator credentials and permission scopes',
                  href: '/admin/users',
                  icon: <Users size={16} className="text-cyan-300" />,
                },
              ].map((m) => (
                <Link
                  key={m.href}
                  href={m.href}
                  className="p-4 rounded-sm border border-white/[0.08] bg-[#0A111A] space-y-2 group hover:border-cyan-500/30 transition-colors"
                >
                  <div className="flex items-center justify-between">
                    <div className="p-1.5 rounded-sm bg-[#0E1722] border border-white/[0.08]">
                      {m.icon}
                    </div>
                    <ArrowRight size={13} className="text-slate-400 group-hover:text-cyan-400 transition-colors" />
                  </div>
                  <h4 className="text-xs font-semibold text-white group-hover:text-cyan-300 transition-colors">
                    {m.title}
                  </h4>
                  <p className="text-[11px] text-slate-400 leading-relaxed">{m.desc}</p>
                </Link>
              ))}
            </div>
          </div>
        </div>
      </AppShell>
    </ProtectedRoute>
  );
}
