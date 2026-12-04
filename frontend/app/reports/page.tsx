'use client';

import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import { AppShell } from '@/components/AppShell';
import { ProtectedRoute } from '@/components/ProtectedRoute';
import { PageHeader } from '@/components/ui/PageHeader';
import { DataTable } from '@/components/ui/DataTable';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { api } from '@/lib/api';
import { ReportSummary } from '@/lib/types';
import {
  Plus, Search, ArrowRight, Download, Trash2, FileText, Loader2,
} from 'lucide-react';

export default function ReportsHubPage() {
  const [search, setSearch] = useState('');
  const [reports, setReports] = useState<ReportSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [downloadingId, setDownloadingId] = useState<string | null>(null);

  const fetchReports = async () => {
    try {
      setLoading(true);
      const data = await api.getReports();
      setReports(data || []);
    } catch (err) {
      console.error('Failed to load reports:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchReports();
  }, []);

  const handleDownloadPdf = async (reportId: string, title: string) => {
    try {
      setDownloadingId(reportId);
      const blob = await api.downloadReportPdf(reportId);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${title.replace(/[^a-zA-Z0-9_-]/g, '_')}_v1.pdf`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
    } catch (err) {
      console.error('Failed to download PDF:', err);
      alert('Unable to download PDF. Please try again.');
    } finally {
      setDownloadingId(null);
    }
  };

  const handleDeleteReport = async (reportId: string) => {
    if (!confirm('Are you sure you want to delete this executive report?')) return;
    try {
      await api.deleteReport(reportId);
      setReports((prev) => prev.filter((r) => r.id !== reportId));
    } catch (err) {
      console.error('Failed to delete report:', err);
      alert('Unable to delete report.');
    }
  };

  const filteredReports = reports.filter((item) => {
    const q = search.toLowerCase();
    return (
      item.title.toLowerCase().includes(q) ||
      item.decision_id.toLowerCase().includes(q) ||
      item.id.toLowerCase().includes(q)
    );
  });

  const columns = [
    {
      key: 'title',
      header: 'Report Title',
      render: (item: ReportSummary) => (
        <div className="space-y-0.5">
          <Link
            href={`/reports/${item.id}`}
            className="font-medium text-white hover:text-cyan-400 transition-colors"
          >
            {item.title}
          </Link>
          <div className="text-[10px] text-slate-400 font-mono flex items-center gap-2">
            <span>Version v{item.report_version}.0</span>
            <span>•</span>
            <span>20-Section Audit Brief</span>
            {item.confidence_score !== undefined && item.confidence_score !== null && (
              <>
                <span>•</span>
                <span className="text-cyan-400">Confidence: {item.confidence_score.toFixed(1)}/100</span>
              </>
            )}
          </div>
        </div>
      ),
    },
    {
      key: 'decision_id',
      header: 'Decision ID',
      render: (item: ReportSummary) => (
        <span className="text-slate-300 font-mono text-[11px]">{item.decision_id}</span>
      ),
    },
    {
      key: 'generated_at',
      header: 'Generated Date',
      render: (item: ReportSummary) => (
        <span className="text-slate-400 font-mono text-[11px]">
          {new Date(item.generated_at).toLocaleDateString(undefined, {
            year: 'numeric',
            month: 'short',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit',
          })}
        </span>
      ),
    },
    {
      key: 'status',
      header: 'Audit Status',
      render: (item: ReportSummary) => (
        <StatusBadge status={item.status} size="sm" />
      ),
    },
    {
      key: 'action',
      header: 'Actions',
      render: (item: ReportSummary) => (
        <div className="flex items-center gap-3">
          <Link
            href={`/reports/${item.id}`}
            className="text-xs text-cyan-400 hover:text-cyan-300 font-medium inline-flex items-center gap-1 transition-colors"
          >
            <span>View Brief</span>
            <ArrowRight size={11} />
          </Link>

          <button
            onClick={() => handleDownloadPdf(item.id, item.title)}
            disabled={downloadingId === item.id}
            className="text-xs text-slate-400 hover:text-white inline-flex items-center gap-1 transition-colors disabled:opacity-50"
            title="Download PDF"
          >
            {downloadingId === item.id ? (
              <Loader2 size={12} className="animate-spin text-cyan-400" />
            ) : (
              <Download size={12} />
            )}
            <span>PDF</span>
          </button>

          <button
            onClick={() => handleDeleteReport(item.id)}
            className="text-xs text-slate-500 hover:text-rose-400 inline-flex items-center transition-colors"
            title="Delete Report"
          >
            <Trash2 size={12} />
          </button>
        </div>
      ),
    },
  ];

  return (
    <ProtectedRoute>
      <AppShell>
        <div className="space-y-6 max-w-7xl mx-auto">
          <PageHeader
            title="Executive Decision Reports System"
            subtitle="Formal 20-section board-ready briefs with evidence citations, deterministic simulations, and auditable confidence ratings"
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

          {/* Report Standard 20-Section Architecture Reference Bar */}
          <div className="bg-[#0A111A] border border-white/[0.08] rounded-sm p-4 space-y-2.5">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-white">
                Enterprise 20-Section Report Standard Architecture
              </span>
              <span className="text-[10px] font-mono px-2 py-0.5 rounded-sm bg-[#0E1722] text-slate-400 border border-white/[0.06]">
                AGENTS.md Specification
              </span>
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-5 gap-1.5 text-[10px] font-mono text-slate-400">
              {[
                '01. Exec Summary', '02. Context', '03. Objective', '04. Evidence Coverage',
                '05. CEO Planning', '06. Market Intel', '07. Customer Intel', '08. Competitor Intel',
                '09. Finance Analysis', '10. Simulation', '11. Cross-Agent', '12. Recommendation',
                '13. Alternatives', '14. Risk Assessment', '15. Evidence Gaps', '16. Confidence',
                '17. Assumptions', '18. Limitations', '19. Evidence & Sources', '20. Methodology / Audit',
              ].map((sec) => (
                <div
                  key={sec}
                  className="p-1.5 rounded-sm bg-[#0E1722] border border-white/[0.04] truncate text-center"
                >
                  {sec}
                </div>
              ))}
            </div>
          </div>

          {/* Repository Toolbar */}
          <div className="bg-[#0A111A] border border-white/[0.08] rounded-sm p-3 flex items-center justify-between gap-3 text-xs">
            <div className="flex items-center gap-2 px-3 py-1.5 rounded-sm border border-white/[0.08] bg-[#071019] flex-1 max-w-sm">
              <Search size={13} className="text-slate-400 shrink-0" />
              <input
                type="text"
                placeholder="Search executive reports by title or ID..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="bg-transparent border-none text-xs text-white placeholder-slate-500 focus:outline-none w-full font-mono"
              />
            </div>
            <div className="text-[11px] font-mono text-slate-400">
              {filteredReports.length} {filteredReports.length === 1 ? 'Generated Report' : 'Generated Reports'}
            </div>
          </div>

          {/* Reports Table */}
          {loading ? (
            <div className="p-12 text-center text-slate-400 text-xs flex items-center justify-center gap-2">
              <Loader2 size={16} className="animate-spin text-cyan-400" />
              <span>Loading executive decision reports...</span>
            </div>
          ) : (
            <DataTable
              columns={columns}
              data={filteredReports}
              keyExtractor={(item) => item.id}
              emptyMessage="No executive reports generated yet. Execute a decision cycle to compile an auditable 20-section strategic brief."
            />
          )}
        </div>
      </AppShell>
    </ProtectedRoute>
  );
}
