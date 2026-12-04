'use client';

import React, { useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { AppShell } from '@/components/AppShell';
import { ProtectedRoute } from '@/components/ProtectedRoute';
import { PageHeader } from '@/components/ui/PageHeader';
import { api } from '@/lib/api';
import { DecisionCreateRequest } from '@/lib/types';
import {
  Brain,
  TrendingUp,
  Users,
  BarChart3,
  Calculator,
  Target,
  ChevronRight,
  ChevronLeft,
  Check,
  ShieldCheck,
  FileText,
  AlertCircle,
  HelpCircle,
  Clock,
  Sparkles,
  ArrowRight,
} from 'lucide-react';

const STEPS = [
  { id: 0, number: '01', title: 'Objective', desc: 'Core business question' },
  { id: 1, number: '02', title: 'Context', desc: 'Scope, domain & constraints' },
  { id: 2, number: '03', title: 'Options', desc: 'Strategic alternatives' },
  { id: 3, number: '04', title: 'Analysis', desc: 'Agent workstream selection' },
  { id: 4, number: '05', title: 'Review', desc: 'Strategy brief audit' },
];

const SPECIALIST_AGENTS = [
  {
    id: 'ceo',
    name: 'CEO Planning Agent',
    icon: <Brain size={14} className="text-cyan-400" />,
    desc: 'Goal decomposition & task dependency mapping',
  },
  {
    id: 'market',
    name: 'Market Intelligence',
    icon: <TrendingUp size={14} className="text-cyan-400" />,
    desc: 'Retail industry trends, demand elasticity & macro factors',
  },
  {
    id: 'customer',
    name: 'Customer Behavior',
    icon: <Users size={14} className="text-amber-400" />,
    desc: 'Customer reviews, sentiment & price sensitivity bounds',
  },
  {
    id: 'competitor',
    name: 'Competitor Intelligence',
    icon: <BarChart3 size={14} className="text-cyan-300" />,
    desc: 'Target, Amazon, and peer pricing moves & positioning',
  },
  {
    id: 'finance',
    name: 'Finance Analysis',
    icon: <Calculator size={14} className="text-emerald-400" />,
    desc: 'Deterministic COGS, margin impact & revenue arithmetic',
  },
  {
    id: 'recommendation',
    name: 'Recommendation Agent',
    icon: <Target size={14} className="text-cyan-400" />,
    desc: 'Cross-agent reconciliation & 4-factor confidence brief',
  },
];

const WALMART_DEFAULT_OPTIONS = [
  { id: '1', name: 'Option A: Margin Preservation', desc: 'Maintain price floors, focus on high-margin private label items' },
  { id: '2', name: 'Option B: Balanced Omnichannel', desc: 'Selective promotional discounts with store-fulfilled pickup incentives' },
  { id: '3', name: 'Option C: Aggressive Volume Growth', desc: 'Everyday low price matching across top 500 competitive SKUs' },
];

const AUTOMOTIVE_DEFAULT_OPTIONS = [
  { id: '1', name: 'Option A: Margin Preservation', desc: 'Maintain MSRP price floors, prioritize commercial Pro fleet allocation and software attach' },
  { id: '2', name: 'Option B: Targeted Fleet Incentives', desc: 'Selective commercial fleet volume rebates paired with Ford Pro Telematics bundles' },
  { id: '3', name: 'Option C: Aggressive Price Repositioning', desc: 'Direct MSRP cuts matching Tesla Model Y and Rivian R1T to capture volume' },
];

function getAgentDescription(agentId: string, domain: string, defaultDesc: string): string {
  if (domain === 'automotive_bev') {
    switch (agentId) {
      case 'market':
        return 'BEV market trends, charging infrastructure, commercial fleet demand & incentives';
      case 'customer':
        return 'NHTSA safety complaints, customer sentiment, range anxiety & price sensitivity';
      case 'competitor':
        return 'Tesla, Rivian, and GM peer pricing, delivery volumes & positioning';
      case 'finance':
        return 'Deterministic Model e margins, contribution profit & IRA clean vehicle credits';
      default:
        return defaultDesc;
    }
  }
  return defaultDesc;
}

export default function NewDecisionPage() {
  const router = useRouter();
  const [currentStep, setCurrentStep] = useState(0);
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [formData, setFormData] = useState({
    title: '',
    objective: '',
    timeHorizon: '12_months',
    domain: 'walmart_us',
    priority: 'high',
    constraints: '',
    options: WALMART_DEFAULT_OPTIONS,
    selectedAgents: SPECIALIST_AGENTS.map((a) => a.id),
  });

  const update = (field: string, val: any) => {
    if (field === 'domain') {
      setFormData((prev) => {
        const isDefaultWalmart = JSON.stringify(prev.options) === JSON.stringify(WALMART_DEFAULT_OPTIONS);
        const isDefaultAuto = JSON.stringify(prev.options) === JSON.stringify(AUTOMOTIVE_DEFAULT_OPTIONS);
        let newOptions = prev.options;
        if (val === 'automotive_bev' && isDefaultWalmart) {
          newOptions = AUTOMOTIVE_DEFAULT_OPTIONS;
        } else if (val !== 'automotive_bev' && isDefaultAuto) {
          newOptions = WALMART_DEFAULT_OPTIONS;
        }
        return { ...prev, domain: val, options: newOptions };
      });
      return;
    }
    setFormData((prev) => ({ ...prev, [field]: val }));
  };

  const toggleAgent = (id: string) => {
    setFormData((prev) => ({
      ...prev,
      selectedAgents: prev.selectedAgents.includes(id)
        ? prev.selectedAgents.filter((a) => a !== id)
        : [...prev.selectedAgents, id],
    }));
  };

  const handleRegister = async () => {
    if (!formData.title.trim()) {
      setSubmitError('Please enter a decision title in Step 01.');
      setCurrentStep(0);
      return;
    }
    setSubmitting(true);
    setSubmitError(null);
    try {
      const payload: DecisionCreateRequest = {
        title: formData.title.trim(),
        business_question: formData.objective.trim() || formData.title.trim(),
        objective: formData.objective.trim() || formData.title.trim(),
        domain: formData.domain,
        department: formData.domain || 'walmart_us',
        priority: formData.priority.toUpperCase(),
        context: `Horizon: ${formData.timeHorizon}, Domain: ${formData.domain}`,
        constraints: formData.constraints.trim() || undefined,
        active_agents: formData.selectedAgents,
        selected_agents: formData.selectedAgents,
        options: formData.options,
      };
      const created = await api.createDecision(payload);
      router.push(`/analyses/${created.id}`);
    } catch (err: any) {
      setSubmitError(err?.message || 'Failed to dispatch decision workflow');
      setSubmitting(false);
    }
  };

  return (
    <ProtectedRoute>
      <AppShell>
        <div className="space-y-6 max-w-7xl mx-auto">
          <PageHeader
            title="New Decision Request"
            subtitle="Frame a strategic business question for evidence-grounded multi-agent analysis"
            actions={
              <Link
                href="/dashboard"
                className="px-3 py-1.5 rounded-sm border border-white/[0.08] bg-[#0A111A] hover:bg-[#0E1722] text-slate-300 text-xs font-medium transition-colors font-mono"
              >
                Cancel
              </Link>
            }
          />

          {/* 3-Column Enterprise Stepper Layout */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
            {/* ── LEFT COLUMN: Step Navigation Progress (3 Cols) ─────────── */}
            <div className="lg:col-span-3 bg-[#0A111A] border border-white/[0.08] rounded-sm p-4 space-y-1">
              <div className="px-3 py-1 text-[10px] font-mono uppercase tracking-widest text-slate-400 font-semibold mb-2">
                Decision Workflow Steps
              </div>
              {STEPS.map((s) => {
                const isCurrent = currentStep === s.id;
                const isCompleted = currentStep > s.id;

                return (
                  <button
                    key={s.id}
                    onClick={() => setCurrentStep(s.id)}
                    className={`w-full text-left px-3 py-2.5 rounded-sm text-xs flex items-center gap-3 transition-colors ${
                      isCurrent
                        ? 'bg-cyan-500/10 border border-cyan-500/30 text-cyan-300 font-medium'
                        : isCompleted
                        ? 'text-slate-300 hover:bg-[#0E1722]'
                        : 'text-slate-400 hover:bg-[#0E1722]/50'
                    }`}
                  >
                    <div
                      className={`w-6 h-6 rounded-sm flex items-center justify-center font-mono text-[10px] shrink-0 ${
                        isCurrent
                          ? 'bg-cyan-600 text-white font-bold'
                          : isCompleted
                          ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 font-bold'
                          : 'bg-[#0E1722] text-slate-400'
                      }`}
                    >
                      {isCompleted ? <Check size={12} /> : s.number}
                    </div>
                    <div className="min-w-0">
                      <div className="font-semibold text-xs truncate leading-tight">
                        {s.title}
                      </div>
                      <div className="text-[10px] text-slate-400 truncate mt-0.5 font-mono">
                        {s.desc}
                      </div>
                    </div>
                  </button>
                );
              })}

              <div className="pt-4 mt-4 border-t border-white/[0.06] text-[11px] text-slate-400 space-y-1 px-1">
                <div className="flex items-center gap-1.5 font-semibold text-slate-300">
                  <ShieldCheck size={13} className="text-emerald-400" />
                  <span>AGENTS.md Governed</span>
                </div>
                <p className="leading-snug">
                  All inputs are registered with full provenance and isolation bounds.
                </p>
              </div>
            </div>

            {/* ── CENTER COLUMN: Step Form (6 Cols) ───────────────────────── */}
            <div className="lg:col-span-6 bg-[#0A111A] border border-white/[0.08] rounded-sm p-6 space-y-6">
              {/* Step 0: Objective */}
              {currentStep === 0 && (
                <div className="space-y-5">
                  <div className="border-b border-white/[0.06] pb-3">
                    <h2 className="text-sm font-semibold text-white">
                      Step 01 — Strategic Objective & Decision Question
                    </h2>
                    <p className="text-xs text-slate-400 mt-0.5">
                      Clearly formulate the retail decision question that agents will evaluate.
                    </p>
                  </div>

                  <div className="space-y-1.5">
                    <label className="block text-xs font-medium text-slate-200">
                      Decision Title <span className="text-cyan-400">*</span>
                    </label>
                    <input
                      type="text"
                      value={formData.title}
                      onChange={(e) => update('title', e.target.value)}
                      placeholder="e.g. FY2025 Grocery Category Price Elasticity & Private Label Strategy"
                      className="w-full px-3 py-2 rounded-sm border border-white/[0.1] bg-[#071019] text-xs text-white placeholder-slate-500 focus:outline-none focus:border-cyan-500"
                    />
                    <span className="text-[10px] text-slate-400 font-mono block">
                      A concise executive label for reports and audits.
                    </span>
                  </div>

                  <div className="space-y-1.5">
                    <label className="block text-xs font-medium text-slate-200">
                      Primary Objective Description <span className="text-cyan-400">*</span>
                    </label>
                    <textarea
                      rows={5}
                      value={formData.objective}
                      onChange={(e) => update('objective', e.target.value)}
                      placeholder="Detail the specific retail dilemma, target outcomes, financial considerations, and trade-offs you want specialist agents to investigate..."
                      className="w-full px-3 py-2 rounded-sm border border-white/[0.1] bg-[#071019] text-xs text-white placeholder-slate-500 focus:outline-none focus:border-cyan-500 resize-none leading-relaxed"
                    />
                  </div>

                  <div className="grid grid-cols-2 gap-4 text-xs">
                    <div className="space-y-1">
                      <label className="text-slate-300 font-medium">Evaluation Horizon</label>
                      <select
                        value={formData.timeHorizon}
                        onChange={(e) => update('timeHorizon', e.target.value)}
                        className="w-full px-3 py-2 rounded-sm border border-white/[0.1] bg-[#071019] text-slate-200"
                      >
                        <option value="immediate">Immediate (0–3 Months)</option>
                        <option value="12_months">Medium Term (12 Months / FY25)</option>
                        <option value="multi_year">Long Term (24–36 Months)</option>
                      </select>
                    </div>

                    <div className="space-y-1">
                      <label className="text-slate-300 font-medium">Priority Level</label>
                      <select
                        value={formData.priority}
                        onChange={(e) => update('priority', e.target.value)}
                        className="w-full px-3 py-2 rounded-sm border border-white/[0.1] bg-[#071019] text-slate-200"
                      >
                        <option value="standard">Standard Priority</option>
                        <option value="high">High Executive Priority</option>
                        <option value="critical">Critical / Board Level</option>
                      </select>
                    </div>
                  </div>
                </div>
              )}

              {/* Step 1: Context & Constraints */}
              {currentStep === 1 && (
                <div className="space-y-5">
                  <div className="border-b border-white/[0.06] pb-3">
                    <h2 className="text-sm font-semibold text-white">
                      Step 02 — Business Context & Non-Negotiable Constraints
                    </h2>
                    <p className="text-xs text-slate-400 mt-0.5">
                      Define organizational boundaries, operating regions, and risk tolerances.
                    </p>
                  </div>

                  <div className="space-y-1.5">
                    <label className="block text-xs font-medium text-slate-200">
                      Operating Domain / Retail Unit
                    </label>
                    <select
                      value={formData.domain}
                      onChange={(e) => update('domain', e.target.value)}
                      className="w-full px-3 py-2 rounded-sm border border-white/[0.1] bg-[#071019] text-slate-200"
                    >
                      <option value="walmart_us">Walmart U.S. (Domestic Supercenters & Neighborhood Mkts)</option>
                      <option value="walmart_plus">Walmart+ Membership & Digital Ecosystem</option>
                      <option value="sams_club">Sam&apos;s Club (Warehouse Wholesale)</option>
                      <option value="international">Walmart International</option>
                      <option value="automotive_bev">Automotive BEV — Ford EV Portfolio</option>
                    </select>
                  </div>

                  <div className="space-y-1.5">
                    <label className="block text-xs font-medium text-slate-200">
                      Operating Constraints & Guardrails
                    </label>
                    <textarea
                      rows={5}
                      value={formData.constraints}
                      onChange={(e) => update('constraints', e.target.value)}
                      placeholder={
                        formData.domain === 'automotive_bev'
                          ? 'List non-negotiable boundaries: e.g. Preserve Model e gross margin targets, maintain battery warranty reserve SLAs, cap incentive spending to $4,500/unit...'
                          : 'List non-negotiable boundaries: e.g. Do not reduce gross margin below 24.0%, preserve everyday low price (EDLP) guarantee, retain store-fulfilled delivery SLAs...'
                      }
                      className="w-full px-3 py-2 rounded-sm border border-white/[0.1] bg-[#071019] text-xs text-white placeholder-slate-500 focus:outline-none focus:border-cyan-500 resize-none leading-relaxed"
                    />
                  </div>
                </div>
              )}

              {/* Step 2: Strategic Options */}
              {currentStep === 2 && (
                <div className="space-y-5">
                  <div className="border-b border-white/[0.06] pb-3">
                    <h2 className="text-sm font-semibold text-white">
                      Step 03 — Strategic Alternatives Under Evaluation
                    </h2>
                    <p className="text-xs text-slate-400 mt-0.5">
                      The Recommendation Agent will compare and score these options against evidence.
                    </p>
                  </div>

                  <div className="space-y-3">
                    {formData.options.map((opt, i) => (
                      <div
                        key={opt.id}
                        className="p-3.5 rounded-sm border border-white/[0.06] bg-[#09121c] space-y-1"
                      >
                        <div className="flex items-center justify-between text-xs">
                          <span className="font-semibold text-white">{opt.name}</span>
                          <span className="text-[10px] font-mono text-cyan-400">Strategy #{i + 1}</span>
                        </div>
                        <p className="text-[11px] text-slate-400">{opt.desc}</p>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Step 3: Analysis Configuration */}
              {currentStep === 3 && (
                <div className="space-y-5">
                  <div className="border-b border-white/[0.06] pb-3">
                    <h2 className="text-sm font-semibold text-white">
                      Step 04 — Specialist Agent Workstream Selection
                    </h2>
                    <p className="text-xs text-slate-400 mt-0.5">
                      Select which specialist agents will participate in cross-reasoning.
                    </p>
                  </div>

                  <div className="space-y-2">
                    {SPECIALIST_AGENTS.map((agent) => {
                      const isSelected = formData.selectedAgents.includes(agent.id);
                      return (
                        <div
                          key={agent.id}
                          onClick={() => toggleAgent(agent.id)}
                          className={`p-3 rounded-sm border cursor-pointer transition-colors flex items-center justify-between ${
                            isSelected
                              ? 'bg-[#0E1722] border-cyan-500/40 text-white'
                              : 'bg-[#071019] border-white/[0.06] text-slate-400'
                          }`}
                        >
                          <div className="flex items-center gap-3">
                            <div className="p-1.5 rounded-sm bg-[#0A111A] border border-white/[0.08]">
                              {agent.icon}
                            </div>
                            <div>
                              <div className="text-xs font-semibold">{agent.name}</div>
                              <div className="text-[10px] text-slate-400 font-mono">
                                {getAgentDescription(agent.id, formData.domain, agent.desc)}
                              </div>
                            </div>
                          </div>
                          <input
                            type="checkbox"
                            checked={isSelected}
                            onChange={() => {}}
                            className="accent-cyan-500 rounded-sm"
                          />
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}

              {/* Step 4: Strategy Brief Audit & Review */}
              {currentStep === 4 && (
                <div className="space-y-5 text-xs">
                  <div className="border-b border-white/[0.06] pb-3">
                    <h2 className="text-sm font-semibold text-white">
                      Step 05 — Executive Strategy Brief Review
                    </h2>
                    <p className="text-xs text-slate-400 mt-0.5">
                      Review formulated decision request before submission into LangGraph execution queue.
                    </p>
                  </div>

                  <div className="space-y-3 bg-[#071019] p-4 rounded-sm border border-white/[0.06]">
                    <div>
                      <span className="text-[10px] font-mono text-slate-400 uppercase">Decision Title</span>
                      <div className="text-white font-semibold text-xs mt-0.5">
                        {formData.title || 'Grocery Category Margin & Elasticity Evaluation'}
                      </div>
                    </div>

                    <div>
                      <span className="text-[10px] font-mono text-slate-400 uppercase">Objective</span>
                      <div className="text-slate-300 leading-relaxed mt-0.5">
                        {formData.objective || 'Evaluate margin preservation against everyday low price guarantee across grocery SKUs.'}
                      </div>
                    </div>

                    <div className="grid grid-cols-2 gap-3 pt-2 border-t border-white/[0.04]">
                      <div>
                        <span className="text-[10px] font-mono text-slate-400 uppercase">Scope</span>
                        <div className="text-white capitalize">
                          {formData.domain === 'automotive_bev'
                            ? 'Automotive BEV — Ford EV Portfolio'
                            : formData.domain.replace('_', ' ')}
                        </div>
                      </div>
                      <div>
                        <span className="text-[10px] font-mono text-slate-400 uppercase">Priority</span>
                        <div className="text-cyan-400 font-medium capitalize">{formData.priority}</div>
                      </div>
                    </div>
                  </div>

                  {submitError && (
                    <div className="p-3 rounded-sm bg-red-500/10 border border-red-500/20 text-red-200 text-[11px] space-y-1">
                      <div className="font-semibold flex items-center gap-1.5">
                        <AlertCircle size={13} />
                        <span>Submission Failed</span>
                      </div>
                      <p className="text-red-300/80 leading-relaxed">{submitError}</p>
                    </div>
                  )}

                  <div className="p-3 rounded-sm bg-cyan-500/10 border border-cyan-500/20 text-cyan-200 text-[11px] space-y-1">
                    <div className="font-semibold flex items-center gap-1.5">
                      <Sparkles size={13} />
                      <span>Phase 3A Multi-Agent Orchestration</span>
                    </div>
                    <p className="text-cyan-300/80 leading-relaxed">
                      {formData.domain === 'automotive_bev'
                        ? 'Submitting this request dispatches the LangGraph state machine. Selected specialist agents will retrieve evidence from the Automotive BEV knowledge base (4,037 vectors in Qdrant, 1,611 NHTSA complaints, 36 recalls, 21 EPA configs, and Form 10-K filings) and compute deterministic financial reconciliations.'
                        : 'Submitting this request dispatches the LangGraph state machine. Selected specialist agents will retrieve evidence from the Walmart 10-K knowledge base and compute deterministic financial reconciliations.'}
                    </p>
                  </div>
                </div>
              )}

              {/* Stepper Bottom Navigation Controls */}
              <div className="flex items-center justify-between pt-4 border-t border-white/[0.08]">
                <button
                  type="button"
                  disabled={currentStep === 0 || submitting}
                  onClick={() => setCurrentStep((s) => Math.max(0, s - 1))}
                  className="px-3 py-1.5 rounded-sm border border-white/[0.08] bg-[#071019] hover:bg-[#0E1722] text-slate-300 text-xs font-medium transition-colors disabled:opacity-30 flex items-center gap-1.5"
                >
                  <ChevronLeft size={13} />
                  <span>Previous</span>
                </button>

                {currentStep < STEPS.length - 1 ? (
                  <button
                    type="button"
                    onClick={() => setCurrentStep((s) => Math.min(STEPS.length - 1, s + 1))}
                    className="px-4 py-1.5 rounded-sm bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-medium transition-colors flex items-center gap-1.5 shadow-sm"
                  >
                    <span>Next Step</span>
                    <ChevronRight size={13} />
                  </button>
                ) : (
                  <button
                    type="button"
                    onClick={handleRegister}
                    disabled={submitting}
                    className="px-4 py-1.5 rounded-sm bg-cyan-600 hover:bg-cyan-500 disabled:opacity-50 text-white text-xs font-medium transition-colors flex items-center gap-1.5 shadow-sm"
                  >
                    <span>{submitting ? 'Dispatching Pipeline...' : 'Register Decision Request'}</span>
                    <Check size={13} />
                  </button>
                )}
              </div>
            </div>

            {/* ── RIGHT COLUMN: Contextual Help & Live Summary (3 Cols) ──── */}
            <div className="lg:col-span-3 space-y-4">
              <div className="bg-[#0A111A] border border-white/[0.08] rounded-sm p-4 space-y-3">
                <div className="flex items-center gap-1.5 text-xs font-semibold text-white">
                  <HelpCircle size={14} className="text-cyan-400" />
                  <span>Decision Guidelines</span>
                </div>
                {formData.domain === 'automotive_bev' ? (
                  <>
                    <p className="text-[11px] text-slate-400 leading-relaxed">
                      Decisions are evaluated against <strong className="text-white">4,037 verified chunks</strong> from the Automotive BEV knowledge base in Qdrant, covering Ford Model e, NHTSA safety complaints, recalls, and EPA ratings.
                    </p>
                    <div className="space-y-2 pt-2 border-t border-white/[0.04] text-[11px] text-slate-300">
                      <div className="flex items-start gap-1.5">
                        <span className="text-cyan-400">•</span>
                        <span>Evaluate commercial fleet adoption vs retail pricing pressure.</span>
                      </div>
                      <div className="flex items-start gap-1.5">
                        <span className="text-cyan-400">•</span>
                        <span>Ground battery warranty & recall exposure in NHTSA datasets.</span>
                      </div>
                      <div className="flex items-start gap-1.5">
                        <span className="text-cyan-400">•</span>
                        <span>All calculations use deterministic Python backend.</span>
                      </div>
                    </div>
                  </>
                ) : (
                  <>
                    <p className="text-[11px] text-slate-400 leading-relaxed">
                      Decisions are evaluated against <strong className="text-white">14,549 verified chunks</strong> from Walmart&apos;s FY24 10-K report in Qdrant.
                    </p>
                    <div className="space-y-2 pt-2 border-t border-white/[0.04] text-[11px] text-slate-300">
                      <div className="flex items-start gap-1.5">
                        <span className="text-cyan-400">•</span>
                        <span>Formulate clear trade-offs (e.g. price vs volume).</span>
                      </div>
                      <div className="flex items-start gap-1.5">
                        <span className="text-cyan-400">•</span>
                        <span>Define realistic constraints on margin floors.</span>
                      </div>
                      <div className="flex items-start gap-1.5">
                        <span className="text-cyan-400">•</span>
                        <span>All calculations use deterministic Python backend.</span>
                      </div>
                    </div>
                  </>
                )}
              </div>

              <div className="bg-[#0A111A] border border-white/[0.08] rounded-sm p-4 space-y-2 text-xs">
                <div className="font-semibold text-white flex items-center gap-1.5">
                  <Clock size={13} className="text-slate-400" />
                  <span>Orchestration Timing</span>
                </div>
                <p className="text-[11px] text-slate-400">
                  Upon dispatch, specialist agents execute asynchronously, retrieving citations and reconciling recommendations.
                </p>
              </div>
            </div>
          </div>
        </div>
      </AppShell>
    </ProtectedRoute>
  );
}
