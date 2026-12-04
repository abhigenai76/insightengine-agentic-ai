'use client';

import React, { useState, useEffect } from 'react';
import Link from 'next/link';
import { AppShell } from '@/components/AppShell';
import { ProtectedRoute } from '@/components/ProtectedRoute';
import { PageHeader } from '@/components/ui/PageHeader';
import { DataTable } from '@/components/ui/DataTable';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { api } from '@/lib/api';
import { DecisionSummary } from '@/lib/types';
import {
  Plus, Search, ArrowRight, Loader2,
} from 'lucide-react';

interface AnalysisRecord {
  id: string;
  title: string;
  domain: string;
  status: string;
  owner: string;
  created: string;
  updated: string;
}

export default function AnalysesHubPage() {
  const [search, setSearch] = useState('');
  const [filter, setFilter] = useState('ALL');
  const [loading, setLoading] = useState(true);
  const [rawDecisions, setRawDecisions] = useState<DecisionSummary[]>([]);

  useEffect(() => {
    let isMounted = true;
    const load = async () => {
      try {
        const list = await api.getDecisions();
        if (isMounted) {
          setRawDecisions(list);
        }
      } catch (err) {
        console.error('Failed to load decisions:', err);
      } finally {
        if (isMounted) setLoading(false);
      }
    };
    load();
    return () => {
      isMounted = false;
    };
  }, []);

  const analyses: AnalysisRecord[] = rawDecisions
    .filter((d) => {
      if (filter === 'ALL') return true;
      if (filter === 'ACTIVE') return d.status === 'PENDING' || d.status === 'RUNNING';
      if (filter === 'COMPLETED') return d.status === 'COMPLETED';
      if (filter === 'DRAFT') return d.status === 'PENDING';
      return d.status === filter;
    })
    .filter((d) => {
      if (!search.trim()) return true;
      const q = search.toLowerCase();
      return (
        d.title.toLowerCase().includes(q) ||
        d.id.toLowerCase().includes(q) ||
        d.department.toLowerCase().includes(q)
      );
    })
    .map((d) => ({
      id: d.id,
      title: d.title,
      domain: d.department,
      status: d.status,
      owner: d.user_id ? `${d.user_id.slice(0, 8)}...` : 'System',
      created: new Date(d.created_at).toLocaleString(),
      updated: new Date(d.updated_at).toLocaleString(),
    }));

  const columns = [
    {
      key: 'title',
      header: 'Decision Analysis',
      render: (item: AnalysisRecord) => (
        <div className="space-y-0.5">
          <Link
            href={`/analyses/${item.id}`}
            className="font-medium text-white hover:text-cyan-400 transition-colors"
          >
            {item.title}
          </Link>
          <div className="text-[10px] text-slate-400 font-mono">{item.domain}</div>
        </div>
      ),
    },
    {
      key: 'status',
      header: 'Orchestration Status',
      render: (item: AnalysisRecord) => (
        <StatusBadge status={item.status} size="sm" />
      ),
    },
    {
      key: 'owner',
      header: 'Owner',
      render: (item: AnalysisRecord) => (
        <span className="text-slate-300 font-mono text-[11px]">{item.owner}</span>
      ),
    },
    {
      key: 'created',
      header: 'Created',
      render: (item: AnalysisRecord) => (
        <span className="text-slate-400 font-mono text-[11px]">{item.created}</span>
      ),
    },
    {
      key: 'updated',
      header: 'Last Updated',
      render: (item: AnalysisRecord) => (
        <span className="text-slate-400 font-mono text-[11px]">{item.updated}</span>
      ),
    },
    {
      key: 'action',
      header: 'Action',
      render: (item: AnalysisRecord) => (
        <Link
          href={`/analyses/${item.id}`}
          className="text-xs text-cyan-400 hover:text-cyan-300 underline font-medium inline-flex items-center gap-1"
        >
          <span>Inspect</span>
          <ArrowRight size={11} />
        </Link>
      ),
    },
  ];

  return (
    <ProtectedRoute>
      <AppShell>
        <div className="space-y-6 max-w-7xl mx-auto">
          <PageHeader
            title="Decision Analyses Repository"
            subtitle="Central register of multi-agent retail decision runs, specialist traces, and evidence lineages"
            actions={
              <Link
                href="/new-decision"
                className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-sm bg-cyan-600 hover:bg-cyan-500 text-white font-medium text-xs tracking-wider transition-colors shadow-sm"
              >
                <Plus size={14} />
                <span>New Decision</span>
              </Link>
            }
          />

          {/* Repository Toolbar: Search, Filter, Status */}
          <div className="bg-[#0A111A] border border-white/[0.08] rounded-sm p-3 flex flex-wrap items-center justify-between gap-3 text-xs">
            <div className="flex items-center gap-2 flex-1 min-w-[260px]">
              <div className="flex items-center gap-2 px-3 py-1.5 rounded-sm border border-white/[0.08] bg-[#071019] flex-1 max-w-sm">
                <Search size={13} className="text-slate-400 shrink-0" />
                <input
                  type="text"
                  placeholder="Search repository by decision title or ID..."
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  className="bg-transparent border-none text-xs text-white placeholder-slate-500 focus:outline-none w-full font-mono"
                />
              </div>

              <div className="flex items-center gap-1">
                {['ALL', 'ACTIVE', 'COMPLETED', 'DRAFT'].map((f) => (
                  <button
                    key={f}
                    onClick={() => setFilter(f)}
                    className={`px-2.5 py-1 rounded-sm text-xs font-mono transition-colors ${
                      filter === f
                        ? 'bg-cyan-500/10 text-cyan-300 font-medium border border-cyan-500/30'
                        : 'text-slate-400 hover:text-slate-200'
                    }`}
                  >
                    {f}
                  </button>
                ))}
              </div>
            </div>

            <div className="text-[11px] font-mono text-slate-400 flex items-center gap-2">
              <span>{rawDecisions.length} Registered Record{rawDecisions.length === 1 ? '' : 's'}</span>
              <span>•</span>
              <span>PostgreSQL Audit Trail</span>
            </div>
          </div>

          {/* Repository Table with High-End Empty State */}
          <DataTable
            columns={columns}
            data={analyses}
            keyExtractor={(item) => item.id}
            emptyMessage="No active decisions in repository. Create a decision to initialize multi-agent evaluation."
          />
        </div>
      </AppShell>
    </ProtectedRoute>
  );
}
