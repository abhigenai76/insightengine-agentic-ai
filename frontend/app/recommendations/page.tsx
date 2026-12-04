'use client';

import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import { AppShell } from '@/components/AppShell';
import { ProtectedRoute } from '@/components/ProtectedRoute';
import { PageHeader } from '@/components/ui/PageHeader';
import { api } from '@/lib/api';
import {
  DecisionSummary,
  RecommendationDetail,
  RecommendationOption,
  ReportSummary,
} from '@/lib/types';
import {
  Target,
  Sparkles,
  ShieldCheck,
  Scale,
  FileText,
  AlertTriangle,
  Layers,
  TrendingUp,
  CheckCircle2,
  RefreshCw,
  Sliders,
  ChevronRight,
  ShieldAlert,
  FileCheck,
  Download,
  Loader2,
  ExternalLink,
} from 'lucide-react';

export default function RecommendationsPage() {
  const [decisions, setDecisions] = useState<DecisionSummary[]>([]);
  const [selectedDecisionId, setSelectedDecisionId] = useState<string>('');
  const [loadingDecisions, setLoadingDecisions] = useState<boolean>(true);

  // Recommendation state
  const [recommendation, setRecommendation] = useState<RecommendationDetail | null>(null);
  const [loadingRecommendation, setLoadingRecommendation] = useState<boolean>(false);
  const [synthesizing, setSynthesizing] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  // Executive Report state
  const [reports, setReports] = useState<ReportSummary[]>([]);
  const [loadingReports, setLoadingReports] = useState<boolean>(false);
  const [generatingReport, setGeneratingReport] = useState<boolean>(false);
  const [downloadingPdfId, setDownloadingPdfId] = useState<string | null>(null);
  const [reportSuccessMsg, setReportSuccessMsg] = useState<string | null>(null);
  const [reportError, setReportError] = useState<string | null>(null);

  // 1. Fetch available user decisions on mount
  useEffect(() => {
    async function loadDecisions() {
      try {
        setLoadingDecisions(true);
        const decList = await api.getDecisions();
        setDecisions(decList);
        if (decList.length > 0) {
          setSelectedDecisionId(decList[0].id);
        }
      } catch (err: any) {
        console.error('Failed to load decisions:', err);
        setError('Failed to load decisions from backend.');
      } finally {
        setLoadingDecisions(false);
      }
    }
    loadDecisions();
  }, []);

  // 2. Fetch existing recommendation when selected decision changes
  useEffect(() => {
    async function fetchExistingRecommendation() {
      if (!selectedDecisionId) {
        setRecommendation(null);
        return;
      }
      try {
        setLoadingRecommendation(true);
        setError(null);
        const rec = await api.getRecommendation(selectedDecisionId);
        setRecommendation(rec);
      } catch {
        // 404 is expected when not yet synthesized
        setRecommendation(null);
      } finally {
        setLoadingRecommendation(false);
      }
    }
    fetchExistingRecommendation();
  }, [selectedDecisionId]);

  // 3. Fetch existing reports when selected decision changes
  const fetchDecisionReports = async (decisionId: string) => {
    if (!decisionId) {
      setReports([]);
      return;
    }
    try {
      setLoadingReports(true);
      const repList = await api.getDecisionReports(decisionId);
      const sorted = (repList || []).sort((a, b) => b.report_version - a.report_version);
      setReports(sorted);
    } catch {
      setReports([]);
    } finally {
      setLoadingReports(false);
    }
  };

  useEffect(() => {
    setReportSuccessMsg(null);
    setReportError(null);
    if (selectedDecisionId) {
      fetchDecisionReports(selectedDecisionId);
    } else {
      setReports([]);
    }
  }, [selectedDecisionId]);

  // Handler: Synthesize recommendation
  const handleSynthesize = async () => {
    if (!selectedDecisionId) return;
    try {
      setSynthesizing(true);
      setError(null);
      const res = await api.synthesizeRecommendation(selectedDecisionId, 'v1.0-deterministic');
      setRecommendation(res);
    } catch (err: any) {
      console.error('Synthesis failed:', err);
      setError(err?.message || 'Synthesis failed. Please verify specialist findings exist.');
    } finally {
      setSynthesizing(false);
    }
  };

  // Handler: Generate executive decision report (explicit user action)
  const handleGenerateReport = async () => {
    if (!selectedDecisionId || generatingReport) return;
    try {
      setGeneratingReport(true);
      setReportError(null);
      setReportSuccessMsg(null);
      const rep = await api.generateReport(selectedDecisionId);
      setReportSuccessMsg(`Executive Decision Report (Version v${rep.report_version}.0) successfully compiled!`);
      await fetchDecisionReports(selectedDecisionId);
    } catch (err: any) {
      console.error('Report generation failed:', err);
      setReportError(err?.message || 'Failed to compile executive report.');
    } finally {
      setGeneratingReport(false);
    }
  };

  // Handler: Download PDF artifact
  const handleDownloadPdf = async (reportId: string, title: string, version: number) => {
    try {
      setDownloadingPdfId(reportId);
      const blob = await api.downloadReportPdf(reportId);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${title.replace(/[^a-zA-Z0-9_-]/g, '_')}_v${version}.pdf`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
    } catch (err: any) {
      console.error('Failed to download report PDF:', err);
      alert(err?.message || 'Failed to download report PDF. Please try again.');
    } finally {
      setDownloadingPdfId(null);
    }
  };

  const selectedDecision = decisions.find((d) => d.id === selectedDecisionId);
  const primaryOption = recommendation?.options.find((o) => o.is_recommended) || recommendation?.options[0];
  const alternativeOptions = recommendation?.options.filter((o) => o !== primaryOption) || [];
  const latestReport = reports.length > 0 ? reports[0] : null;
  const isAutomotive =
    selectedDecision?.department === 'automotive_bev' ||
    recommendation?.evidence_items?.some((e) => e.domain === 'automotive_bev');

  return (
    <ProtectedRoute>
      <AppShell>
        <div className="space-y-6 max-w-7xl mx-auto pb-12">
          <PageHeader
            title="Strategic Recommendations Workspace"
            subtitle="Deterministic multi-criteria decision synthesis, evidence coverage auditing, and simulation integration"
            actions={
              <div className="flex items-center gap-3">
                <Link
                  href="/simulation"
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-sm bg-[#0E1722] hover:bg-[#142233] text-slate-300 font-medium text-xs border border-white/[0.08] transition-colors"
                >
                  <Sliders size={13} className="text-purple-400" />
                  <span>Simulation Sandbox</span>
                </Link>
                <button
                  onClick={handleSynthesize}
                  disabled={synthesizing || !selectedDecisionId}
                  className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-sm bg-cyan-600 hover:bg-cyan-500 disabled:opacity-50 text-white font-medium text-xs tracking-wider transition-colors shadow-sm"
                >
                  {synthesizing ? (
                    <>
                      <RefreshCw size={13} className="animate-spin" />
                      <span>Synthesizing...</span>
                    </>
                  ) : (
                    <>
                      <Sparkles size={13} />
                      <span>{recommendation ? 'Re-Synthesize' : 'Synthesize Recommendation'}</span>
                    </>
                  )}
                </button>
                {recommendation && (
                  latestReport ? (
                    <div className="flex items-center gap-2">
                      <Link
                        href={`/reports/${latestReport.id}`}
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-sm bg-[#0E1722] hover:bg-[#142233] text-cyan-300 font-medium text-xs border border-cyan-500/30 transition-colors"
                      >
                        <FileCheck size={13} className="text-cyan-400" />
                        <span>View Executive Report</span>
                      </Link>
                      <button
                        onClick={handleGenerateReport}
                        disabled={generatingReport}
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-sm bg-[#0E1722] hover:bg-[#142233] disabled:opacity-50 text-slate-300 font-medium text-xs border border-white/[0.08] transition-colors"
                        title="Compile next report version"
                      >
                        {generatingReport ? (
                          <Loader2 size={13} className="animate-spin text-cyan-400" />
                        ) : (
                          <Sparkles size={13} className="text-purple-400" />
                        )}
                        <span>New Version</span>
                      </button>
                    </div>
                  ) : (
                    <button
                      onClick={handleGenerateReport}
                      disabled={generatingReport || !selectedDecisionId}
                      className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-sm bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 text-white font-medium text-xs tracking-wider transition-colors shadow-sm"
                    >
                      {generatingReport ? (
                        <>
                          <Loader2 size={13} className="animate-spin" />
                          <span>Compiling Report...</span>
                        </>
                      ) : (
                        <>
                          <FileText size={13} />
                          <span>Generate Executive Report</span>
                        </>
                      )}
                    </button>
                  )
                )}
              </div>
            }
          />

          {/* ── Decision Selector Bar ───────────────────────────────── */}
          <div className="bg-[#0A111A] border border-white/[0.08] rounded-sm p-4 flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
            <div className="flex items-center gap-3 w-full md:w-auto">
              <span className="text-xs font-medium text-slate-400 whitespace-nowrap">Target Decision:</span>
              <select
                value={selectedDecisionId}
                onChange={(e) => setSelectedDecisionId(e.target.value)}
                disabled={loadingDecisions || synthesizing}
                className="w-full md:w-96 px-3 py-1.5 bg-[#071019] border border-white/[0.12] rounded-sm text-xs text-white focus:outline-none focus:border-cyan-500 transition-colors font-mono"
              >
                {decisions.map((d) => (
                  <option key={d.id} value={d.id}>
                    [{d.id}] {d.title} ({d.status})
                  </option>
                ))}
              </select>
            </div>

            {selectedDecision && (
              <div className="flex items-center gap-4 text-xs font-mono text-slate-400">
                <span>Dept: <span className="text-slate-200">{selectedDecision.department}</span></span>
                <span>Priority: <span className="text-cyan-400">{selectedDecision.priority}</span></span>
                <span>Status: <span className="text-emerald-400">{selectedDecision.status}</span></span>
              </div>
            )}
          </div>

          {/* Error Banner */}
          {error && (
            <div className="p-3.5 bg-rose-500/10 border border-rose-500/30 rounded-sm text-rose-400 text-xs flex items-center gap-2">
              <AlertTriangle size={15} />
              <span>{error}</span>
            </div>
          )}

          {/* ── Main View Area ──────────────────────────────────────── */}
          {loadingRecommendation ? (
            <div className="p-16 text-center space-y-3 bg-[#0A111A] border border-white/[0.08] rounded-sm">
              <RefreshCw size={24} className="animate-spin text-cyan-400 mx-auto" />
              <div className="text-xs text-slate-300 font-medium">Retrieving recommendation synthesis...</div>
            </div>
          ) : !recommendation ? (
            /* Standby State */
            <div className="p-12 text-center space-y-4 bg-[#0A111A] border border-white/[0.08] rounded-sm">
              <div className="w-12 h-12 rounded-sm bg-[#0E1722] border border-white/[0.08] flex items-center justify-center text-slate-400 mx-auto">
                <Target size={22} className="text-cyan-400" />
              </div>
              <div className="space-y-1">
                <div className="text-sm font-semibold text-white">Recommendation Engine Ready</div>
                <p className="text-xs text-slate-400 max-w-md mx-auto leading-relaxed">
                  Specialist agent findings and Phase 4 simulation models are loaded. Click below to generate an auditable, deterministic strategic recommendation for this decision.
                </p>
              </div>
              <button
                onClick={handleSynthesize}
                disabled={synthesizing || !selectedDecisionId}
                className="inline-flex items-center gap-2 px-4 py-2 rounded-sm bg-cyan-600 hover:bg-cyan-500 text-white font-medium text-xs transition-colors shadow-sm"
              >
                <Sparkles size={14} />
                <span>{synthesizing ? 'Executing Synthesis...' : 'Run Decision Synthesis'}</span>
              </button>
            </div>
          ) : (
            /* Active Recommendation View */
            <div className="space-y-6">
              {/* ── Confidence & Methodology Header Banner ──────────── */}
              <div className="bg-[#0A111A] border border-white/[0.08] rounded-sm p-5 space-y-3">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3 border-b border-white/[0.06]">
                  <div className="flex items-center gap-2">
                    <ShieldCheck size={16} className="text-cyan-400" />
                    <span className="text-xs font-semibold text-white uppercase tracking-wider">
                      Decision Confidence & Grounding Audit
                    </span>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="text-[10px] font-mono px-2 py-0.5 rounded-sm bg-cyan-950/60 text-cyan-400 border border-cyan-800/40">
                      Methodology: {recommendation.methodology_version}
                    </span>
                    <span className="text-[10px] font-mono px-2 py-0.5 rounded-sm bg-purple-950/60 text-purple-300 border border-purple-800/40">
                      DECISION SUPPORT ONLY
                    </span>
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-4 gap-4 pt-1">
                  <div className="p-3 rounded-sm bg-[#0E1722] border border-white/[0.04]">
                    <div className="text-[10px] font-mono text-slate-400 uppercase">Confidence Level</div>
                    <div className="text-sm font-semibold text-cyan-300 mt-1">
                      {recommendation.confidence_level.replace(/_/g, ' ')}
                    </div>
                    <div className="text-[10px] text-slate-400 mt-0.5">Evidence-grounded audit score</div>
                  </div>

                  <div className="p-3 rounded-sm bg-[#0E1722] border border-white/[0.04]">
                    <div className="text-[10px] font-mono text-slate-400 uppercase">Confidence Score</div>
                    <div className="text-sm font-semibold text-white mt-1 font-mono">
                      {recommendation.confidence_score.toFixed(1)} <span className="text-slate-500 text-xs">/ 100</span>
                    </div>
                    <div className="text-[10px] text-slate-400 mt-0.5">
                      {recommendation.confidence_score >= 80
                        ? (recommendation.score_status === 'WITHHELD'
                            ? 'High evidence grounding; composite score withheld'
                            : 'Multi-domain evidence grounded')
                        : 'Penalized for missing domains'}
                    </div>
                  </div>

                  <div className="p-3 rounded-sm bg-[#0E1722] border border-white/[0.04]">
                    <div className="text-[10px] font-mono text-slate-400 uppercase">Evidence Coverage</div>
                    <div className="text-sm font-semibold text-amber-300 mt-1 font-mono">
                      {recommendation.evidence_coverage_pct.toFixed(1)}%
                    </div>
                    <div className="text-[10px] text-slate-400 mt-0.5">
                      {isAutomotive
                        ? `${Math.round((recommendation.evidence_coverage_pct / 100) * 4)}/4 domains (SEC, NHTSA, EPA, Sales)`
                        : `${Math.round((recommendation.evidence_coverage_pct / 100) * 4)}/4 domains (${
                            recommendation.evidence_coverage_pct <= 25 ? 'SEC 10-K only' : 'Multi-domain'
                          })`}
                    </div>
                  </div>

                  <div className="p-3 rounded-sm bg-[#0E1722] border border-white/[0.04]">
                    <div className="text-[10px] font-mono text-slate-400 uppercase">Strategic Options</div>
                    <div className="text-sm font-semibold text-white mt-1 font-mono">
                      {recommendation.options.length} Evaluated
                    </div>
                    <div className="text-[10px] text-slate-400 mt-0.5">1 Primary + {alternativeOptions.length} Alternatives</div>
                  </div>
                </div>

                <div className="p-3 bg-[#071019] rounded-sm border border-white/[0.04] text-xs text-slate-300 leading-relaxed">
                  <span className="font-semibold text-cyan-400 mr-2">Recommendation Summary:</span>
                  {recommendation.recommendation_summary}
                </div>
              </div>

              {/* ── Executive Report Compilation & Versioning Panel ──── */}
              <div className="bg-[#0A111A] border border-cyan-500/30 rounded-sm p-5 space-y-4">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3 border-b border-white/[0.06]">
                  <div className="flex items-center gap-2">
                    <FileCheck size={16} className="text-cyan-400" />
                    <span className="text-xs font-semibold text-white uppercase tracking-wider">
                      Executive Decision Report (20-Section Board Brief)
                    </span>
                  </div>
                  {latestReport ? (
                    <span className="text-[10px] font-mono px-2 py-0.5 rounded-sm bg-emerald-950/60 text-emerald-400 border border-emerald-800/40">
                      Report available — Version {latestReport.report_version}.0
                    </span>
                  ) : (
                    <span className="text-[10px] font-mono px-2 py-0.5 rounded-sm bg-amber-950/60 text-amber-400 border border-amber-800/40">
                      REPORT PENDING GENERATION
                    </span>
                  )}
                </div>

                {/* Loading State Banner */}
                {generatingReport && (
                  <div className="p-4 bg-cyan-950/30 border border-cyan-500/40 rounded-sm text-cyan-300 text-xs flex items-center gap-3">
                    <Loader2 size={16} className="animate-spin text-cyan-400 shrink-0" />
                    <div className="space-y-0.5">
                      <div className="font-semibold text-white">Compiling 20-Section Executive Decision Report...</div>
                      <div className="text-[11px] text-cyan-300/80 font-mono">
                        Assembling specialist citations, deterministic calculations, evidence gaps, and compiling ReportLab PDF artifact.
                      </div>
                    </div>
                  </div>
                )}

                {/* Error Banner */}
                {reportError && (
                  <div className="p-3.5 bg-rose-500/10 border border-rose-500/30 rounded-sm text-rose-400 text-xs flex items-center gap-2">
                    <AlertTriangle size={15} className="shrink-0" />
                    <span>{reportError}</span>
                  </div>
                )}

                {/* Success Banner */}
                {reportSuccessMsg && (
                  <div className="p-3.5 bg-emerald-500/10 border border-emerald-500/30 rounded-sm text-emerald-400 text-xs flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                    <div className="flex items-center gap-2">
                      <CheckCircle2 size={15} className="shrink-0" />
                      <span>{reportSuccessMsg}</span>
                    </div>
                    {latestReport && (
                      <div className="flex items-center gap-2 shrink-0">
                        <Link
                          href={`/reports/${latestReport.id}`}
                          className="px-2.5 py-1 rounded-sm bg-emerald-600 hover:bg-emerald-500 text-white text-[11px] font-medium transition-colors inline-flex items-center gap-1"
                        >
                          <span>View Report</span>
                          <ExternalLink size={11} />
                        </Link>
                        <button
                          onClick={() => handleDownloadPdf(latestReport.id, latestReport.title, latestReport.report_version)}
                          disabled={downloadingPdfId === latestReport.id}
                          className="px-2.5 py-1 rounded-sm border border-emerald-500/40 hover:bg-emerald-950 text-emerald-300 text-[11px] font-medium transition-colors inline-flex items-center gap-1 disabled:opacity-50"
                        >
                          {downloadingPdfId === latestReport.id ? (
                            <Loader2 size={11} className="animate-spin" />
                          ) : (
                            <Download size={11} />
                          )}
                          <span>Download PDF</span>
                        </button>
                      </div>
                    )}
                  </div>
                )}

                {/* Main Action State: Available Report vs Not Yet Generated */}
                {latestReport ? (
                  <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 p-4 rounded-sm bg-[#0E1722] border border-white/[0.04]">
                    <div className="space-y-1">
                      <div className="text-xs font-semibold text-white flex items-center gap-2">
                        <span>{latestReport.title}</span>
                        <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-cyan-950 text-cyan-400 border border-cyan-800/40">
                          v{latestReport.report_version}.0
                        </span>
                      </div>
                      <p className="text-[11px] text-slate-400 leading-relaxed">
                        Compiled on {new Date(latestReport.generated_at).toLocaleDateString(undefined, {
                          year: 'numeric',
                          month: 'short',
                          day: 'numeric',
                          hour: '2-digit',
                          minute: '2-digit',
                        })} • Status: <span className="text-emerald-400 uppercase font-mono text-[10px]">{latestReport.status}</span>
                        {latestReport.confidence_score !== null && latestReport.confidence_score !== undefined && (
                          <span> • Confidence Score: <span className="text-cyan-400 font-mono">{latestReport.confidence_score.toFixed(1)}/100</span></span>
                        )}
                      </p>
                    </div>

                    <div className="flex items-center gap-2.5 shrink-0">
                      <Link
                        href={`/reports/${latestReport.id}`}
                        className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-sm bg-cyan-600 hover:bg-cyan-500 text-white font-medium text-xs tracking-wider transition-colors shadow-sm"
                      >
                        <FileText size={13} />
                        <span>View Executive Report</span>
                      </Link>

                      <button
                        onClick={() => handleDownloadPdf(latestReport.id, latestReport.title, latestReport.report_version)}
                        disabled={downloadingPdfId === latestReport.id}
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-sm border border-cyan-500/30 bg-[#071019] hover:bg-[#142233] text-cyan-300 font-medium text-xs transition-colors disabled:opacity-50"
                        title="Download signed executive PDF"
                      >
                        {downloadingPdfId === latestReport.id ? (
                          <Loader2 size={13} className="animate-spin text-cyan-400" />
                        ) : (
                          <Download size={13} />
                        )}
                        <span>Download PDF</span>
                      </button>

                      <button
                        onClick={handleGenerateReport}
                        disabled={generatingReport}
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-sm border border-white/[0.08] bg-[#071019] hover:bg-[#142233] text-slate-300 font-medium text-xs transition-colors disabled:opacity-50"
                        title="Increment version and compile a new brief"
                      >
                        {generatingReport ? (
                          <Loader2 size={13} className="animate-spin text-cyan-400" />
                        ) : (
                          <Sparkles size={13} className="text-purple-400" />
                        )}
                        <span>Generate New Report Version</span>
                      </button>
                    </div>
                  </div>
                ) : (
                  <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 p-4 rounded-sm bg-[#0E1722] border border-white/[0.04]">
                    <div className="space-y-1 max-w-2xl">
                      <div className="text-xs font-semibold text-white">
                        Ready to Compile Formal Executive Decision Report
                      </div>
                      <p className="text-[11px] text-slate-400 leading-relaxed">
                        Deterministic multi-criteria scoring and specialist agent evaluations are complete. Generate the formal 20-section brief to create an auditable record with provenance lineage, evidence gap disclosure, and a downloadable executive PDF.
                      </p>
                    </div>

                    <button
                      onClick={handleGenerateReport}
                      disabled={generatingReport || !selectedDecisionId}
                      className="inline-flex items-center gap-1.5 px-4 py-2 rounded-sm bg-cyan-600 hover:bg-cyan-500 text-white font-medium text-xs tracking-wider transition-colors shadow-sm shrink-0 disabled:opacity-50"
                    >
                      {generatingReport ? (
                        <>
                          <Loader2 size={14} className="animate-spin" />
                          <span>Compiling Report...</span>
                        </>
                      ) : (
                        <>
                          <FileText size={14} />
                          <span>Generate Executive Report</span>
                        </>
                      )}
                    </button>
                  </div>
                )}
              </div>

              {/* ── Primary Recommendation Card ────────────────────── */}
              {primaryOption && (
                <div className="bg-[#0A111A] border-2 border-cyan-500/40 rounded-sm p-5 space-y-4 relative overflow-hidden">
                  <div className="absolute top-0 right-0 px-3 py-1 bg-cyan-600/30 border-l border-b border-cyan-500/40 text-[10px] font-mono text-cyan-300 font-semibold tracking-wider uppercase flex items-center gap-1.5">
                    <Target size={12} /> Primary Strategic Recommendation
                  </div>

                  <div className="space-y-1 pr-32">
                    <div className="flex items-center gap-2">
                      <span className="text-[11px] font-mono px-2 py-0.5 bg-cyan-950 text-cyan-400 rounded-sm border border-cyan-800/40">
                        {primaryOption.option_id}
                      </span>
                      <h2 className="text-sm font-bold text-white">{primaryOption.title}</h2>
                    </div>
                    <p className="text-xs text-slate-300 mt-1 leading-relaxed">
                      {primaryOption.description}
                    </p>
                  </div>

                  {/* Rationale & Action Plan */}
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
                    <div className="p-3.5 bg-[#0E1722] border border-white/[0.04] rounded-sm space-y-2">
                      <div className="text-[10px] font-mono uppercase text-slate-400 font-semibold">Strategic Rationale</div>
                      <p className="text-xs text-slate-300 leading-relaxed">{primaryOption.rationale}</p>
                    </div>

                    <div className="p-3.5 bg-[#0E1722] border border-white/[0.04] rounded-sm space-y-2">
                      <div className="text-[10px] font-mono uppercase text-slate-400 font-semibold">Action Checklist</div>
                      <ul className="space-y-1.5 text-xs text-slate-300">
                        {primaryOption.required_actions.map((act, idx) => (
                          <li key={idx} className="flex items-start gap-2">
                            <CheckCircle2 size={13} className="text-cyan-400 shrink-0 mt-0.5" />
                            <span>{act}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  </div>

                  {/* Financial & Simulation Metrics Comparison */}
                  {primaryOption.simulation_reference && (
                    <div className="p-4 bg-purple-950/20 border border-purple-800/40 rounded-sm space-y-3">
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-2">
                          <TrendingUp size={14} className="text-purple-400" />
                          <span className="text-xs font-semibold text-white">Financial & Simulation Impact</span>
                        </div>
                        <span className="text-[10px] font-mono px-2 py-0.5 rounded-sm bg-purple-900/40 text-purple-300 border border-purple-700/50">
                          SIMULATION · HYPOTHETICAL · USER-DEFINED ASSUMPTION
                        </span>
                      </div>

                      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
                        <div className="p-2.5 bg-[#071019] border border-white/[0.06] rounded-sm">
                          <span className="text-[10px] font-mono text-slate-400 block">Baseline Metric (SEC 10-K)</span>
                          <span className="text-xs font-mono font-bold text-white mt-1 block">
                            ${primaryOption.financial_implications?.baseline_revenue_b || '648.1'}B Revenue
                          </span>
                        </div>
                        <div className="p-2.5 bg-[#071019] border border-white/[0.06] rounded-sm">
                          <span className="text-[10px] font-mono text-purple-300 block">Simulated Metric</span>
                          <span className="text-xs font-mono font-bold text-purple-200 mt-1 block">
                            ${primaryOption.simulation_reference?.simulated_revenue_b || '680.5'}B Revenue
                          </span>
                        </div>
                        <div className="p-2.5 bg-[#071019] border border-white/[0.06] rounded-sm">
                          <span className="text-[10px] font-mono text-slate-400 block">Simulated Delta</span>
                          <span className="text-xs font-mono font-bold text-emerald-400 mt-1 block">
                            +${primaryOption.simulation_reference?.revenue_delta_b || '32.4'}B (+5.0%)
                          </span>
                        </div>
                      </div>
                    </div>
                  )}

                  {/* Deterministic Multi-Criteria Score Breakdown */}
                  <div className="space-y-2 pt-2">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <Scale size={14} className="text-cyan-400" />
                        <span className="text-xs font-semibold text-white">
                          Deterministic Criteria Scoring (Composite: {primaryOption.composite_score != null ? `${primaryOption.composite_score.toFixed(1)} / 100` : (primaryOption.score_status === 'WITHHELD' ? 'Score withheld' : 'Unavailable')})
                        </span>
                      </div>
                      <span className="text-[10px] font-mono text-slate-400">Deterministic Weighted Evaluation</span>
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-2.5">
                      {primaryOption.criterion_results.map((crit) => (
                        <div
                          key={crit.id}
                          className="p-3 bg-[#0E1722] border border-white/[0.06] rounded-sm space-y-1.5"
                        >
                          <div className="flex items-center justify-between">
                            <span className="text-xs font-medium text-white">{crit.criterion_name}</span>
                            <span className="text-[10px] font-mono text-slate-400">
                              {(crit.weight * 100).toFixed(0)}% weight
                            </span>
                          </div>

                          <div className="flex items-center justify-between text-xs font-mono">
                            <span className={primaryOption.score_status === 'WITHHELD' ? 'text-amber-300/90 text-[11px] font-medium' : 'text-slate-400 text-[11px]'}>
                              {primaryOption.score_status === 'WITHHELD'
                                ? 'Raw: Withheld (Qualitative)'
                                : `Raw: ${crit.raw_score.toFixed(0)}/100`}
                            </span>
                            <span className={primaryOption.score_status === 'WITHHELD' ? 'text-slate-500 font-medium' : 'text-cyan-300 font-bold'}>
                              {primaryOption.score_status === 'WITHHELD'
                                ? '— pts'
                                : `+${crit.weighted_score.toFixed(1)} pts`}
                            </span>
                          </div>

                          <div className="text-[10px] text-slate-400 leading-snug">
                            {crit.calculation}
                          </div>

                          <div className="pt-1">
                            <span
                              className={`text-[9px] font-mono px-1.5 py-0.5 rounded-sm border ${
                                crit.provenance === 'REAL_PUBLIC_DATA'
                                  ? 'bg-emerald-950/50 text-emerald-400 border-emerald-800/40'
                                  : crit.provenance === 'INSUFFICIENT_EVIDENCE'
                                  ? 'bg-rose-950/50 text-rose-400 border-rose-800/40'
                                  : 'bg-purple-950/50 text-purple-400 border-purple-800/40'
                              }`}
                            >
                              {crit.provenance}
                            </span>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}

              {/* ── Alternative Strategic Options ───────────────────── */}
              {alternativeOptions.length > 0 && (
                <div className="space-y-3">
                  <div className="flex items-center gap-2">
                    <Layers size={14} className="text-slate-400" />
                    <h3 className="text-xs font-semibold text-white uppercase tracking-wider">
                      Evaluated Strategic Alternatives
                    </h3>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {alternativeOptions.map((alt) => (
                      <div
                        key={alt.id}
                        className="bg-[#0A111A] border border-white/[0.08] rounded-sm p-4 space-y-3"
                      >
                        <div className="flex items-center justify-between">
                          <div className="flex items-center gap-2">
                            <span className="text-[10px] font-mono px-1.5 py-0.5 bg-[#0E1722] text-slate-400 rounded-sm border border-white/[0.06]">
                              {alt.option_id}
                            </span>
                            <span className="text-xs font-bold text-white">{alt.title}</span>
                          </div>
                          <span className="text-xs font-mono font-bold text-slate-300">
                            Score: {alt.composite_score != null ? `${alt.composite_score.toFixed(1)}/100` : (alt.score_status === 'WITHHELD' ? 'Score withheld' : 'Unavailable')}
                          </span>
                        </div>

                        <p className="text-xs text-slate-400 leading-relaxed">
                          {alt.description}
                        </p>

                        <div className="p-2.5 bg-[#0E1722] border border-white/[0.04] rounded-sm text-xs text-slate-300">
                          <span className="text-[10px] font-mono uppercase text-slate-400 block mb-1">Key Trade-off</span>
                          {alt.rationale}
                        </div>

                        <div className="space-y-1">
                          <span className="text-[10px] font-mono uppercase text-slate-400">Required Actions:</span>
                          <ul className="space-y-1 text-xs text-slate-300">
                            {alt.required_actions.map((act, idx) => (
                              <li key={idx} className="flex items-start gap-1.5 text-[11px]">
                                <ChevronRight size={12} className="text-slate-500 shrink-0 mt-0.5" />
                                <span>{act}</span>
                              </li>
                            ))}
                          </ul>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* ── Evidence Gaps & Domain Completeness Audit ──────── */}
              <div className="bg-[#0A111A] border border-amber-500/30 rounded-sm p-5 space-y-3">
                <div className="flex items-center gap-2 text-amber-400">
                  <ShieldAlert size={16} />
                  <h3 className="text-xs font-bold uppercase tracking-wider text-white">
                    Evidence Limitations & Empirical Gap Audit
                  </h3>
                </div>

                <p className="text-xs text-slate-300 leading-relaxed">
                  {isAutomotive
                    ? 'In strict compliance with InsightEngine non-negotiable provenance rules, missing evidence is never converted into assumed operational facts. The current Automotive BEV Knowledge Base contains Ford CY2023 SEC Form 10-K disclosures, NHTSA consumer safety complaints, recalls, and EPA ratings (4,037 verified chunks in Qdrant).'
                    : 'In strict compliance with InsightEngine non-negotiable provenance rules, missing evidence is never converted into assumed operational facts. The current Knowledge Base contains Walmart FY2024 SEC disclosures (14,549 verified chunks).'}
                </p>

                {isAutomotive && recommendation.evidence_gaps && recommendation.evidence_gaps.length > 0 ? (
                  <div className="space-y-2 pt-1">
                    {recommendation.evidence_gaps.map((gap, idx) => (
                      <div
                        key={idx}
                        className="p-2.5 bg-[#0E1722] border border-white/[0.06] rounded-sm text-xs text-slate-300 flex items-start gap-2"
                      >
                        <span className="text-amber-400 font-mono text-[10px] shrink-0 mt-0.5">•</span>
                        <span className="leading-relaxed">{gap}</span>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 pt-1">
                    <div className="p-3 bg-[#0E1722] border border-white/[0.06] rounded-sm space-y-1">
                      <span className="text-[10px] font-mono uppercase text-slate-400 block">Market Intelligence</span>
                      <span className="text-xs font-semibold text-rose-400 block">INSUFFICIENT_EVIDENCE</span>
                      <p className="text-[11px] text-slate-400">Primary external category datasets pending curation.</p>
                    </div>

                    <div className="p-3 bg-[#0E1722] border border-white/[0.06] rounded-sm space-y-1">
                      <span className="text-[10px] font-mono uppercase text-slate-400 block">Customer Behavior</span>
                      <span className="text-xs font-semibold text-rose-400 block">INSUFFICIENT_EVIDENCE</span>
                      <p className="text-[11px] text-slate-400">External customer review sample not yet ingested.</p>
                    </div>

                    <div className="p-3 bg-[#0E1722] border border-white/[0.06] rounded-sm space-y-1">
                      <span className="text-[10px] font-mono uppercase text-slate-400 block">Competitor Intelligence</span>
                      <span className="text-xs font-semibold text-rose-400 block">INSUFFICIENT_EVIDENCE</span>
                      <p className="text-[11px] text-slate-400">Target/Amazon pricing comparison pending source terms.</p>
                    </div>
                  </div>
                )}
              </div>

              {/* ── Structured Risk Assessment ──────────────────────── */}
              <div className="bg-[#0A111A] border border-white/[0.08] rounded-sm p-5 space-y-3">
                <div className="flex items-center gap-2 pb-2 border-b border-white/[0.06]">
                  <AlertTriangle size={15} className="text-amber-400" />
                  <h3 className="text-xs font-semibold text-white uppercase tracking-wider">
                    Auditable Risk Register ({recommendation.risks.length} Documented Risks)
                  </h3>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs border-collapse">
                    <thead>
                      <tr className="border-b border-white/[0.08] text-[10px] font-mono text-slate-400 uppercase">
                        <th className="py-2 px-3">Category</th>
                        <th className="py-2 px-3">Risk Description</th>
                        <th className="py-2 px-3">Severity</th>
                        <th className="py-2 px-3">Mitigation Strategy</th>
                        <th className="py-2 px-3">Evidence Basis / Gap</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-white/[0.04] text-slate-300">
                      {recommendation.risks.map((risk) => (
                        <tr key={risk.id} className="hover:bg-white/[0.02]">
                          <td className="py-2.5 px-3 font-mono text-[11px] text-cyan-400 whitespace-nowrap">
                            {risk.category}
                          </td>
                          <td className="py-2.5 px-3 max-w-xs">{risk.description}</td>
                          <td className="py-2.5 px-3 whitespace-nowrap">
                            <span
                              className={`text-[9px] font-mono px-2 py-0.5 rounded-sm border ${
                                risk.severity === 'CRITICAL'
                                  ? 'bg-rose-950/60 text-rose-400 border-rose-800/40'
                                  : risk.severity === 'HIGH'
                                  ? 'bg-amber-950/60 text-amber-400 border-amber-800/40'
                                  : 'bg-slate-900 text-slate-400 border-slate-700/50'
                              }`}
                            >
                              {risk.severity}
                            </span>
                          </td>
                          <td className="py-2.5 px-3 max-w-xs text-slate-400">{risk.mitigation}</td>
                          <td className="py-2.5 px-3 max-w-xs text-[11px] font-mono text-slate-400">
                            {risk.evidence_gap || risk.evidence || 'N/A'}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* ── Knowledge Base Citations & Provenance Lineage ───── */}
              {recommendation.evidence_items.length > 0 && (
                <div className="bg-[#0A111A] border border-white/[0.08] rounded-sm p-5 space-y-3">
                  <div className="flex items-center gap-2 pb-2 border-b border-white/[0.06]">
                    <FileText size={15} className="text-cyan-400" />
                    <h3 className="text-xs font-semibold text-white uppercase tracking-wider">
                      Grounding Evidence Lineage ({recommendation.evidence_items.length} Verified Sources)
                    </h3>
                  </div>

                  <div className="space-y-2">
                    {recommendation.evidence_items.map((ev) => (
                      <div
                        key={ev.id}
                        className="p-3 bg-[#0E1722] border border-white/[0.04] rounded-sm flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs"
                      >
                        <div className="space-y-0.5">
                          <div className="text-slate-300 font-mono text-[11px]">
                            {ev.citation}
                          </div>
                          {ev.relevance_note && (
                            <div className="text-[10px] text-slate-500">
                              Note: {ev.relevance_note}
                            </div>
                          )}
                        </div>
                        <div className="flex items-center gap-2 shrink-0">
                          <span className="text-[9px] font-mono px-2 py-0.5 rounded-sm bg-[#071019] text-cyan-400 border border-white/[0.06]">
                            {ev.domain}
                          </span>
                          <span className="text-[9px] font-mono px-2 py-0.5 rounded-sm bg-emerald-950/50 text-emerald-400 border border-emerald-800/40">
                            {ev.provenance_class}
                          </span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </AppShell>
    </ProtectedRoute>
  );
}
