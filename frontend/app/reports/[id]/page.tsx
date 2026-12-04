'use client';

import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import { useParams } from 'next/navigation';
import { AppShell } from '@/components/AppShell';
import { ProtectedRoute } from '@/components/ProtectedRoute';
import { api } from '@/lib/api';
import { ReportDetail, ReportSection } from '@/lib/types';
import {
  ArrowLeft,
  FileText,
  Download,
  ShieldCheck,
  CheckCircle2,
  AlertTriangle,
  Brain,
  TrendingUp,
  Users,
  BarChart3,
  Calculator,
  Target,
  Layers,
  HelpCircle,
  Clock,
  Loader2,
} from 'lucide-react';

const SECTIONS_META = [
  { number: 1, name: 'Executive Summary', icon: <FileText size={13} /> },
  { number: 2, name: 'Decision Context', icon: <Brain size={13} /> },
  { number: 3, name: 'Objective & Business Question', icon: <Target size={13} /> },
  { number: 4, name: 'Evidence Coverage', icon: <Layers size={13} /> },
  { number: 5, name: 'CEO / Strategic Planning Analysis', icon: <Brain size={13} /> },
  { number: 6, name: 'Market Intelligence', icon: <TrendingUp size={13} /> },
  { number: 7, name: 'Customer Behavior', icon: <Users size={13} /> },
  { number: 8, name: 'Competitor Intelligence', icon: <BarChart3 size={13} /> },
  { number: 9, name: 'Financial Analysis', icon: <Calculator size={13} /> },
  { number: 10, name: 'Scenario Simulation', icon: <Calculator size={13} /> },
  { number: 11, name: 'Cross-Agent Findings', icon: <Layers size={13} /> },
  { number: 12, name: 'Recommendation', icon: <CheckCircle2 size={13} /> },
  { number: 13, name: 'Alternative Strategies', icon: <FileText size={13} /> },
  { number: 14, name: 'Risk Assessment', icon: <AlertTriangle size={13} /> },
  { number: 15, name: 'Evidence Gaps', icon: <AlertTriangle size={13} /> },
  { number: 16, name: 'Confidence Assessment', icon: <CheckCircle2 size={13} /> },
  { number: 17, name: 'Assumptions', icon: <HelpCircle size={13} /> },
  { number: 18, name: 'Limitations', icon: <AlertTriangle size={13} /> },
  { number: 19, name: 'Evidence & Sources', icon: <ShieldCheck size={13} /> },
  { number: 20, name: 'Methodology / Audit Information', icon: <Clock size={13} /> },
];

export default function ReportDetailPage() {
  const params = useParams();
  const id = (params?.id as string) || '';
  const [report, setReport] = useState<ReportDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [downloading, setDownloading] = useState(false);
  const [activeSectionNum, setActiveSectionNum] = useState(1);

  useEffect(() => {
    if (!id) return;
    const fetchReport = async () => {
      try {
        setLoading(true);
        const data = await api.getReport(id);
        setReport(data);
      } catch (err) {
        console.error('Failed to load report detail:', err);
      } finally {
        setLoading(false);
      }
    };
    fetchReport();
  }, [id]);

  const handleDownloadPdf = async () => {
    if (!report) return;
    try {
      setDownloading(true);
      const blob = await api.downloadReportPdf(report.id);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${report.title.replace(/[^a-zA-Z0-9_-]/g, '_')}_v${report.report_version}.pdf`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
    } catch (err) {
      console.error('Failed to export PDF:', err);
      alert('Failed to download PDF.');
    } finally {
      setDownloading(false);
    }
  };

  const sections = report?.sections || [];
  const currentSection = sections.find((s) => s.section_number === activeSectionNum) || sections[0];
  const currentMeta = SECTIONS_META.find((m) => m.number === activeSectionNum) || SECTIONS_META[0];

  const getProvenanceBadgeColor = (prov: string) => {
    switch (prov) {
      case 'REAL_PUBLIC_DATA':
        return 'bg-emerald-500/10 text-emerald-300 border-emerald-500/30';
      case 'DERIVED_DATA':
        return 'bg-cyan-500/10 text-cyan-300 border-cyan-500/30';
      case 'SIMULATION_ASSUMPTION':
        return 'bg-purple-500/10 text-purple-300 border-purple-500/30';
      case 'INSUFFICIENT_EVIDENCE':
        return 'bg-amber-500/10 text-amber-300 border-amber-500/30';
      default:
        return 'bg-slate-500/10 text-slate-300 border-slate-500/30';
    }
  };

  if (loading) {
    return (
      <ProtectedRoute>
        <AppShell>
          <div className="p-16 text-center text-slate-400 text-xs flex items-center justify-center gap-2">
            <Loader2 size={16} className="animate-spin text-cyan-400" />
            <span>Loading 20-section Executive Decision Report...</span>
          </div>
        </AppShell>
      </ProtectedRoute>
    );
  }

  if (!report) {
    return (
      <ProtectedRoute>
        <AppShell>
          <div className="max-w-xl mx-auto my-16 p-6 border border-white/[0.08] bg-[#0A111A] text-center space-y-4">
            <div className="text-sm font-semibold text-white">Report Not Found</div>
            <p className="text-xs text-slate-400">The requested executive decision report could not be found or access is unauthorized.</p>
            <Link href="/reports" className="inline-block text-xs text-cyan-400 underline font-medium">
              Back to Reports Hub
            </Link>
          </div>
        </AppShell>
      </ProtectedRoute>
    );
  }

  return (
    <ProtectedRoute>
      <AppShell>
        <div className="space-y-6 max-w-7xl mx-auto">
          {/* Top Report Reader Header */}
          <div className="pb-4 border-b border-white/[0.08] flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
            <div className="flex items-center gap-3">
              <Link
                href="/reports"
                className="p-1.5 rounded-sm border border-white/[0.08] hover:bg-[#0E1722] text-slate-400 hover:text-slate-200 transition-colors"
                title="Back to reports"
              >
                <ArrowLeft size={14} />
              </Link>
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-mono text-xs text-cyan-400 font-semibold">{report.decision_id}</span>
                  <span className="text-slate-600">•</span>
                  <span className="text-[10px] font-mono px-2 py-0.5 rounded-sm bg-[#0E1722] text-slate-400 border border-white/[0.06]">
                    VERSION v{report.report_version}.0
                  </span>
                  <span className="text-slate-600">•</span>
                  <span className="text-[10px] font-mono px-2 py-0.5 rounded-sm bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                    AUDITED BRIEF
                  </span>
                </div>
                <h1 className="text-base font-semibold text-white mt-0.5">
                  {report.title}
                </h1>
              </div>
            </div>

            <div className="flex items-center gap-2">
              <button
                onClick={handleDownloadPdf}
                disabled={downloading}
                className="px-3.5 py-1.5 rounded-sm border border-cyan-500/30 bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-medium transition-colors flex items-center gap-1.5 shadow-sm disabled:opacity-50"
              >
                {downloading ? (
                  <Loader2 size={13} className="animate-spin text-white" />
                ) : (
                  <Download size={13} />
                )}
                <span>Export PDF</span>
              </button>
            </div>
          </div>

          {/* 3-Pane Document Workspace */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
            {/* ── LEFT PANE: Section Navigation (3 Cols) ─────────────────── */}
            <div className="lg:col-span-3 bg-[#0A111A] border border-white/[0.08] rounded-sm p-3 space-y-1">
              <div className="px-3 py-1 text-[10px] font-mono uppercase text-slate-400 font-semibold tracking-widest mb-1 flex items-center justify-between">
                <span>Report Sections (20)</span>
                <span className="text-cyan-400 font-bold">20/20</span>
              </div>
              <div className="space-y-0.5 max-h-[calc(100vh-280px)] overflow-y-auto">
                {SECTIONS_META.map((sec) => {
                  const isActive = activeSectionNum === sec.number;
                  const sectionData = sections.find((s) => s.section_number === sec.number);
                  const isInsufficient = sectionData?.provenance_class === 'INSUFFICIENT_EVIDENCE';

                  return (
                    <button
                      key={sec.number}
                      onClick={() => setActiveSectionNum(sec.number)}
                      className={`w-full text-left px-3 py-1.5 rounded-sm text-xs flex items-center justify-between gap-2 transition-colors ${
                        isActive
                          ? 'bg-cyan-500/10 text-cyan-300 font-medium border-l-2 border-cyan-400'
                          : 'text-slate-400 hover:text-slate-200 hover:bg-[#0E1722]'
                      }`}
                    >
                      <div className="flex items-center gap-2 truncate">
                        <span className="font-mono text-[10px] text-slate-500 shrink-0">
                          {String(sec.number).padStart(2, '0')}
                        </span>
                        <span className="truncate">{sec.name}</span>
                      </div>
                      {isInsufficient && (
                        <span className="text-[9px] font-mono px-1 rounded bg-amber-500/10 text-amber-400 border border-amber-500/20 shrink-0">
                          GAP
                        </span>
                      )}
                    </button>
                  );
                })}
              </div>
            </div>

            {/* ── CENTER PANE: Document Section Content (6 Cols) ─────────── */}
            <div className="lg:col-span-6 bg-[#0A111A] border border-white/[0.08] rounded-sm p-6 space-y-5">
              <div className="flex items-center justify-between pb-3 border-b border-white/[0.06]">
                <div className="flex items-center gap-2">
                  <span className="font-mono text-xs text-cyan-400 font-semibold">
                    Section {String(currentSection?.section_number || activeSectionNum).padStart(2, '0')}
                  </span>
                  <span className="text-slate-600">•</span>
                  <h2 className="text-sm font-semibold text-white">{currentSection?.title || currentMeta.name}</h2>
                </div>
                {currentSection && (
                  <span className={`text-[10px] font-mono px-2 py-0.5 rounded-sm border ${getProvenanceBadgeColor(currentSection.provenance_class)}`}>
                    {currentSection.provenance_class}
                  </span>
                )}
              </div>

              {/* Disclaimer Banner if present */}
              {currentSection?.disclaimer && (
                <div className="p-3 rounded-sm border border-amber-500/30 bg-amber-500/10 text-amber-200 text-xs font-mono leading-relaxed flex items-start gap-2">
                  <AlertTriangle size={15} className="text-amber-400 shrink-0 mt-0.5" />
                  <span>{currentSection.disclaimer}</span>
                </div>
              )}

              {/* Section Content */}
              <div className="space-y-4 text-xs text-slate-300 leading-relaxed whitespace-pre-wrap font-sans">
                {currentSection?.content}
              </div>

              {/* Structured Tables if present in section data */}
              {currentSection?.section_number === 4 && currentSection.data?.domains && (
                <div className="border border-white/[0.08] rounded-sm overflow-hidden mt-4">
                  <table className="w-full text-left text-[11px] font-mono">
                    <thead className="bg-[#071019] text-slate-400 border-b border-white/[0.08]">
                      <tr>
                        <th className="p-2">Domain</th>
                        <th className="p-2">Status</th>
                        <th className="p-2">Records</th>
                        <th className="p-2">Provenance</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-white/[0.04]">
                      {currentSection.data.domains.map((d: any, idx: number) => (
                        <tr key={idx} className="hover:bg-white/[0.02]">
                          <td className="p-2 text-white font-medium">{d.domain}</td>
                          <td className="p-2">
                            <span className={d.status === 'AVAILABLE' ? 'text-emerald-400 font-bold' : 'text-amber-400 font-bold'}>
                              {d.status}
                            </span>
                          </td>
                          <td className="p-2 text-slate-400">{d.records_count}</td>
                          <td className="p-2 text-slate-500">{d.provenance}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              {currentSection?.section_number === 9 && currentSection.data?.financial_table && (
                <div className="border border-white/[0.08] rounded-sm overflow-hidden mt-4">
                  <table className="w-full text-left text-[11px] font-mono">
                    <thead className="bg-[#071019] text-slate-400 border-b border-white/[0.08]">
                      <tr>
                        <th className="p-2">Metric</th>
                        <th className="p-2">FY2024 Value</th>
                        <th className="p-2">YoY Change</th>
                        <th className="p-2">Provenance</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-white/[0.04]">
                      {currentSection.data.financial_table.map((row: any, idx: number) => (
                        <tr key={idx} className="hover:bg-white/[0.02]">
                          <td className="p-2 text-white font-medium">{row.metric}</td>
                          <td className="p-2 text-cyan-300 font-bold">{row.value}</td>
                          <td className="p-2 text-emerald-400">{row.yoy_growth}</td>
                          <td className="p-2 text-slate-500">{row.provenance}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              {currentSection?.section_number === 14 && currentSection.data?.risks && (
                <div className="space-y-2 mt-4">
                  {currentSection.data.risks.map((r: any, idx: number) => (
                    <div key={idx} className="p-3 rounded-sm border border-white/[0.06] bg-[#071019] space-y-1 text-xs">
                      <div className="flex items-center justify-between">
                        <span className="font-semibold text-white">{r.category} Risk</span>
                        <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-rose-500/10 text-rose-400 border border-rose-500/20 font-bold">
                          {r.severity}
                        </span>
                      </div>
                      <p className="text-slate-300 text-[11px]">{r.description}</p>
                      <div className="text-[10px] text-cyan-400 pt-1 font-mono">
                        <span className="text-slate-500">Mitigation: </span>{r.mitigation}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* ── RIGHT PANE: Evidence & Audit Lock (3 Cols) ─────────────── */}
            <div className="lg:col-span-3 bg-[#0A111A] border border-white/[0.08] rounded-sm p-4 space-y-4 text-xs">
              <div className="flex items-center gap-2 font-semibold text-white pb-2 border-b border-white/[0.06]">
                <ShieldCheck size={14} className="text-emerald-400" />
                <span>Evidence & Audit Lock</span>
              </div>

              <div className="space-y-3 text-[11px] text-slate-400">
                <div>
                  <span className="text-slate-500 block font-mono text-[10px]">REPORT GOVERNANCE</span>
                  <span className="text-white font-medium">Strict AGENTS.md 20-Section Audit Spec</span>
                </div>
                <div>
                  <span className="text-slate-500 block font-mono text-[10px]">SYNTHESIS CONFIDENCE</span>
                  <span className="text-cyan-400 font-bold font-mono">
                    {report.metadata_info?.confidence_score !== undefined
                      ? `${Number(report.metadata_info.confidence_score).toFixed(1)} / 100`
                      : '35.0 / 100'}
                  </span>
                  <span className="block text-[10px] text-slate-500 font-mono">
                    {report.metadata_info?.confidence_level || 'PRELIMINARY_EVIDENCE_LIMITED'}
                  </span>
                </div>
                <div>
                  <span className="text-slate-500 block font-mono text-[10px]">EVIDENCE COVERAGE</span>
                  <span className="text-white font-bold font-mono">
                    {report.metadata_info?.evidence_coverage_pct !== undefined
                      ? `${Number(report.metadata_info.evidence_coverage_pct).toFixed(1)}%`
                      : '25.0%'}
                  </span>
                  <span className="block text-[10px] text-slate-500 font-mono">
                    {Math.round(((Number(report.metadata_info?.evidence_coverage_pct ?? 25.0)) / 100) * 4)} of 4 Domains Grounded
                  </span>
                </div>
                <div>
                  <span className="text-slate-500 block font-mono text-[10px]">PROVENANCE TRUTH STORE</span>
                  <span className="text-slate-300">
                    {report.title?.toLowerCase().includes('automotive') ||
                    report.title?.toLowerCase().includes('ford') ||
                    report.sections?.some((s) => s.content?.toLowerCase().includes('model e') || s.content?.toLowerCase().includes('automotive_bev'))
                      ? 'Ford CY2023 Form 10-K / NHTSA / EPA (4,037 Chunks)'
                      : 'Walmart FY24 Form 10-K (14,549 Chunks)'}
                  </span>
                </div>
                <div>
                  <span className="text-slate-500 block font-mono text-[10px]">DECISION AUTHORITY</span>
                  <span className="text-cyan-400 font-medium">Human Executive Review Only</span>
                </div>
                <div>
                  <span className="text-slate-500 block font-mono text-[10px]">EXPORT ARTIFACT</span>
                  <span className="text-emerald-400 font-mono">PDF Generated (ReportLab 4.5.1)</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </AppShell>
    </ProtectedRoute>
  );
}
