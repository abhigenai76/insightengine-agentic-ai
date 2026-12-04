'use client';

import React, { useEffect } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useAuth } from '@/components/AuthContext';
import { HealthBadge } from '@/components/HealthBadge';
import {
  ArrowRight,
  Database,
  ShieldCheck,
  Cpu,
  Layers,
  FileText,
  Search,
  ChevronRight,
  Calculator,
  UserCheck,
  FileCheck,
  Scale,
  GitMerge,
  ExternalLink,
  Sliders,
  TrendingUp,
  Building2,
} from 'lucide-react';

export default function LandingPage() {
  const { user, loading } = useAuth();
  const router = useRouter();

  // If user is authenticated, direct them straight to dashboard when clicking entry
  const workspaceHref = user ? '/dashboard' : '/login';

  return (
    <div className="min-h-screen bg-[#071019] text-[#e2e8f0] selection:bg-cyan-500/20 selection:text-cyan-200">
      {/* ── NAVBAR (Height 68-76px, Dark, Quiet) ───────────────────────── */}
      <header className="h-[72px] border-b border-white/[0.08] bg-[#071019]/95 backdrop-blur sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-6 h-full flex items-center justify-between">
          {/* Left: IE Monogram + InsightEngine + Descriptor */}
          <div className="flex items-center gap-8">
            <Link href="/" className="flex items-center gap-3 group">
              <div className="w-7 h-7 rounded-sm bg-[#0E1722] border border-cyan-500/40 flex items-center justify-center text-cyan-400 font-bold text-xs tracking-wider group-hover:border-cyan-400 transition-colors">
                IE
              </div>
              <div className="flex flex-col">
                <span className="font-semibold text-sm tracking-tight text-white group-hover:text-cyan-200 transition-colors">
                  InsightEngine
                </span>
                <span className="text-[9px] font-mono text-slate-400 uppercase tracking-widest -mt-0.5">
                  Enterprise Decision Intelligence
                </span>
              </div>
            </Link>

            {/* Center: Quiet navigation */}
            <nav className="hidden lg:flex items-center gap-7 text-xs font-medium text-slate-400">
              <a href="#product" className="hover:text-white transition-colors">
                Product
              </a>
              <a href="#workflow" className="hover:text-white transition-colors">
                Decision Workflow
              </a>
              <a href="#knowledge" className="hover:text-white transition-colors">
                Knowledge
              </a>
              <a href="#governance" className="hover:text-white transition-colors">
                Governance
              </a>
            </nav>
          </div>

          {/* Right: Auth Actions */}
          <div className="flex items-center gap-4">
            <HealthBadge />
            <Link
              href="/login"
              className="text-xs font-medium text-slate-300 hover:text-white px-3 py-1.5 transition-colors"
            >
              Sign In
            </Link>
            <Link
              href={workspaceHref}
              className="text-xs font-medium bg-cyan-600 hover:bg-cyan-500 text-white px-4 py-2 rounded-sm transition-colors tracking-wide shadow-sm"
            >
              Start a Decision
            </Link>
          </div>
        </div>
      </header>

      <main>
        {/* ── HERO SECTION (Cinematic FULL-WIDTH Editorial Hero) ─────────── */}
        <section className="relative pt-20 pb-16 md:pt-28 md:pb-24 border-b border-white/[0.08] overflow-hidden" id="product">
          {/* Subtle architectural grid pattern background */}
          <div className="absolute inset-0 opacity-[0.03] pointer-events-none bg-[radial-gradient(#38bdf8_1px,transparent_1px)] [background-size:24px_24px]" />
          
          <div className="max-w-7xl mx-auto px-6 relative">
            {/* Eyebrow */}
            <div className="flex items-center gap-2 mb-6">
              <span className="w-2 h-2 rounded-full bg-cyan-400" />
              <span className="text-[11px] font-mono uppercase tracking-widest text-cyan-400 font-semibold">
                ENTERPRISE DECISION INTELLIGENCE
              </span>
            </div>

            {/* Headline */}
            <h1 className="text-4xl sm:text-6xl lg:text-[68px] font-extrabold tracking-tight text-white leading-[1.08] max-w-5xl">
              EVIDENCE IS NOT THE <span className="text-cyan-400">DECISION</span>.
              <br />
              IT IS THE FOUNDATION.
            </h1>

            {/* Supporting Copy */}
            <p className="mt-8 text-base sm:text-lg text-slate-300 max-w-2xl font-normal leading-relaxed">
              InsightEngine turns complex business questions into evidence-backed analysis and clearer strategic choices.
            </p>

            {/* Buttons */}
            <div className="mt-10 flex flex-wrap items-center gap-4">
              <Link
                href={workspaceHref}
                className="inline-flex items-center gap-2 px-6 py-3 rounded-sm bg-cyan-600 hover:bg-cyan-500 text-white font-medium text-xs tracking-wider transition-colors shadow-sm"
              >
                <span>ENTER DECISION WORKSPACE</span>
                <ArrowRight size={14} />
              </Link>
              <Link
                href="/knowledge-base"
                className="inline-flex items-center gap-2 px-6 py-3 rounded-sm border border-white/[0.14] bg-[#0A111A] hover:bg-[#0E1722] hover:border-white/[0.24] text-slate-200 font-medium text-xs tracking-wider transition-colors"
              >
                <span>EXPLORE KNOWLEDGE BASE</span>
              </Link>
            </div>
          </div>
        </section>

        {/* ── HERO DATA STRIP (Horizontal Information Band, Typography-driven) */}
        <section className="border-b border-white/[0.08] bg-[#0A111A]">
          <div className="max-w-7xl mx-auto px-6">
            <div className="grid grid-cols-2 md:grid-cols-4 divide-y md:divide-y-0 md:divide-x divide-white/[0.08]">
              <div className="py-7 px-4 first:pl-0">
                <div className="text-3xl sm:text-4xl font-bold tracking-tight text-white font-mono">
                  14,549
                </div>
                <div className="mt-1.5 text-[11px] font-mono tracking-wider uppercase text-slate-400">
                  INDEXED CHUNKS
                </div>
              </div>

              <div className="py-7 px-4 md:pl-8">
                <div className="text-3xl sm:text-4xl font-bold tracking-tight text-cyan-400 font-mono">
                  100%
                </div>
                <div className="mt-1.5 text-[11px] font-mono tracking-wider uppercase text-slate-400">
                  PUBLIC-SOURCE DATA
                </div>
              </div>

              <div className="py-7 px-4 md:pl-8">
                <div className="text-3xl sm:text-4xl font-bold tracking-tight text-white font-mono">
                  0
                </div>
                <div className="mt-1.5 text-[11px] font-mono tracking-wider uppercase text-slate-400">
                  SYNTHETIC DATA
                </div>
              </div>

              <div className="py-7 px-4 md:pl-8 last:pr-0">
                <div className="text-3xl sm:text-4xl font-bold tracking-tight text-slate-200 font-mono">
                  768
                </div>
                <div className="mt-1.5 text-[11px] font-mono tracking-wider uppercase text-slate-400">
                  DIMENSION VECTORS
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* ── SECTION 1 — THE DECISION WORKFLOW ─────────────────────────── */}
        <section className="py-20 md:py-28 border-b border-white/[0.08]" id="workflow">
          <div className="max-w-7xl mx-auto px-6">
            <div className="max-w-2xl mb-14">
              <span className="text-[11px] font-mono uppercase tracking-widest text-cyan-400 font-semibold block mb-2">
                THE DECISION WORKFLOW
              </span>
              <h2 className="text-3xl sm:text-4xl font-bold tracking-tight text-white">
                FIVE STAGES. ONE DECISION.
              </h2>
            </div>

            {/* Full-width Horizontal Process */}
            <div className="grid grid-cols-1 md:grid-cols-5 gap-0 border-t border-b border-white/[0.08] divide-y md:divide-y-0 md:divide-x divide-white/[0.08]">
              {/* Stage 01 */}
              <div className="p-6 lg:p-8 flex flex-col justify-between group hover:bg-[#0A111A]/60 transition-colors">
                <div>
                  <div className="text-xs font-mono text-cyan-400 font-semibold mb-3">01</div>
                  <div className="text-base font-bold tracking-tight text-white mb-2">QUESTION</div>
                  <p className="text-xs text-slate-400 leading-relaxed">
                    Formalize high-stakes business initiatives, hypotheses, or strategic queries.
                  </p>
                </div>
                <div className="mt-6 pt-4 border-t border-white/[0.04] text-[10px] font-mono text-slate-500 flex items-center justify-between">
                  <span>INPUT STAGE</span>
                  <ArrowRight size={12} className="text-slate-600 group-hover:text-cyan-400 transition-colors" />
                </div>
              </div>

              {/* Stage 02 */}
              <div className="p-6 lg:p-8 flex flex-col justify-between group hover:bg-[#0A111A]/60 transition-colors">
                <div>
                  <div className="text-xs font-mono text-cyan-400 font-semibold mb-3">02</div>
                  <div className="text-base font-bold tracking-tight text-white mb-2">EVIDENCE</div>
                  <p className="text-xs text-slate-400 leading-relaxed">
                    Semantic retrieval across verified SEC filings and public domain ground truth.
                  </p>
                </div>
                <div className="mt-6 pt-4 border-t border-white/[0.04] text-[10px] font-mono text-slate-500 flex items-center justify-between">
                  <span>14,549 VECTORS</span>
                  <ArrowRight size={12} className="text-slate-600 group-hover:text-cyan-400 transition-colors" />
                </div>
              </div>

              {/* Stage 03 */}
              <div className="p-6 lg:p-8 flex flex-col justify-between group hover:bg-[#0A111A]/60 transition-colors">
                <div>
                  <div className="text-xs font-mono text-cyan-400 font-semibold mb-3">03</div>
                  <div className="text-base font-bold tracking-tight text-white mb-2">ANALYSIS</div>
                  <p className="text-xs text-slate-400 leading-relaxed">
                    Multi-agent evaluation across market, customer, competitor, and finance domains.
                  </p>
                </div>
                <div className="mt-6 pt-4 border-t border-white/[0.04] text-[10px] font-mono text-slate-500 flex items-center justify-between">
                  <span>SPECIALIST AGENTS</span>
                  <ArrowRight size={12} className="text-slate-600 group-hover:text-cyan-400 transition-colors" />
                </div>
              </div>

              {/* Stage 04 */}
              <div className="p-6 lg:p-8 flex flex-col justify-between group hover:bg-[#0A111A]/60 transition-colors">
                <div>
                  <div className="text-xs font-mono text-cyan-400 font-semibold mb-3">04</div>
                  <div className="text-base font-bold tracking-tight text-white mb-2">RECONCILIATION</div>
                  <p className="text-xs text-slate-400 leading-relaxed">
                    Cross-perspective synthesis, conflict resolution, and deterministic math checks.
                  </p>
                </div>
                <div className="mt-6 pt-4 border-t border-white/[0.04] text-[10px] font-mono text-slate-500 flex items-center justify-between">
                  <span>CONFLICT AUDIT</span>
                  <ArrowRight size={12} className="text-slate-600 group-hover:text-cyan-400 transition-colors" />
                </div>
              </div>

              {/* Stage 05 */}
              <div className="p-6 lg:p-8 flex flex-col justify-between group hover:bg-[#0A111A]/60 transition-colors">
                <div>
                  <div className="text-xs font-mono text-cyan-400 font-semibold mb-3">05</div>
                  <div className="text-base font-bold tracking-tight text-white mb-2">DECISION</div>
                  <p className="text-xs text-slate-400 leading-relaxed">
                    Defensible executive recommendation with explicit provenance and confidence.
                  </p>
                </div>
                <div className="mt-6 pt-4 border-t border-white/[0.04] text-[10px] font-mono text-slate-500 flex items-center justify-between">
                  <span>EXECUTIVE ACTION</span>
                  <span className="w-1.5 h-1.5 rounded-full bg-cyan-400" />
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* ── SECTION 2 — MULTI-DIMENSIONAL PERSPECTIVE ─────────────────── */}
        <section className="py-20 md:py-28 border-b border-white/[0.08] bg-[#0A111A]/40">
          <div className="max-w-7xl mx-auto px-6">
            <div className="max-w-2xl mb-14">
              <span className="text-[11px] font-mono uppercase tracking-widest text-cyan-400 font-semibold block mb-2">
                MULTI-DIMENSIONAL PERSPECTIVE
              </span>
              <h2 className="text-3xl sm:text-4xl font-bold tracking-tight text-white leading-tight">
                ONE QUESTION.<br />MANY PERSPECTIVES.
              </h2>
            </div>

            {/* Visual Conceptual Flow Diagram */}
            <div className="p-8 md:p-12 border border-white/[0.08] bg-[#071019] relative">
              <div className="grid grid-cols-1 lg:grid-cols-11 gap-8 items-center">
                {/* 5 Perspectives (Left Column) */}
                <div className="lg:col-span-4 space-y-3">
                  <div className="text-[10px] font-mono uppercase tracking-wider text-slate-500 mb-2">
                    SOURCES & SPECIALIST DOMAINS
                  </div>

                  <div className="p-3 border border-white/[0.08] bg-[#0A111A] flex items-center justify-between">
                    <span className="text-xs font-medium text-slate-200">Company Documents (10-K)</span>
                    <span className="text-[10px] font-mono text-cyan-400">REAL_PUBLIC_DATA</span>
                  </div>

                  <div className="p-3 border border-white/[0.08] bg-[#0A111A] flex items-center justify-between">
                    <span className="text-xs font-medium text-slate-200">Market Intelligence</span>
                    <span className="text-[10px] font-mono text-slate-400">Industry & Demand</span>
                  </div>

                  <div className="p-3 border border-white/[0.08] bg-[#0A111A] flex items-center justify-between">
                    <span className="text-xs font-medium text-slate-200">Customer Evidence</span>
                    <span className="text-[10px] font-mono text-slate-400">Sentiment & Ratings</span>
                  </div>

                  <div className="p-3 border border-white/[0.08] bg-[#0A111A] flex items-center justify-between">
                    <span className="text-xs font-medium text-slate-200">Competitor Context</span>
                    <span className="text-[10px] font-mono text-slate-400">Positioning & Share</span>
                  </div>

                  <div className="p-3 border border-white/[0.08] bg-[#0A111A] flex items-center justify-between">
                    <span className="text-xs font-medium text-slate-200">Financial Analysis</span>
                    <span className="text-[10px] font-mono text-emerald-400">Deterministic Math</span>
                  </div>
                </div>

                {/* Connecting Core (Center Column) */}
                <div className="lg:col-span-3 flex flex-col items-center justify-center py-6">
                  <div className="w-full flex items-center justify-center">
                    <div className="w-px h-12 bg-white/[0.12] hidden lg:block mb-4" />
                  </div>
                  
                  <div className="w-20 h-20 rounded border border-cyan-500/40 bg-[#0E1722] flex flex-col items-center justify-center text-center shadow-lg relative">
                    <div className="w-2.5 h-2.5 rounded-full bg-cyan-400 absolute -top-1.5" />
                    <span className="text-lg font-bold tracking-tight text-white">IE</span>
                    <span className="text-[9px] font-mono text-cyan-400 tracking-wider uppercase">RECONCILE</span>
                  </div>

                  <div className="text-[11px] font-mono text-slate-400 mt-4 text-center">
                    Synthesizes conflicts &<br />calculates confidence
                  </div>
                </div>

                {/* Unified Output (Right Column) */}
                <div className="lg:col-span-4 space-y-3">
                  <div className="text-[10px] font-mono uppercase tracking-wider text-slate-500 mb-2">
                    EXECUTIVE OUTCOMES
                  </div>

                  <div className="p-4 border border-cyan-500/30 bg-[#0A111A] relative">
                    <div className="text-xs font-semibold text-white mb-1">Unified Analysis</div>
                    <p className="text-[11px] text-slate-400">
                      Multi-agent consensus with documented points of divergence and agreement.
                    </p>
                  </div>

                  <div className="p-4 border border-white/[0.08] bg-[#0A111A]">
                    <div className="text-xs font-semibold text-white mb-1">Clear Options</div>
                    <p className="text-[11px] text-slate-400">
                      Ranked strategic alternatives with associated risks and capital requirements.
                    </p>
                  </div>

                  <div className="p-4 border border-white/[0.08] bg-[#0A111A]">
                    <div className="text-xs font-semibold text-white mb-1">Defensible Decisions</div>
                    <p className="text-[11px] text-slate-400">
                      Complete provenance trails linking every recommendation to primary public records.
                    </p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* ── SECTION 3 — THE WORKSPACE (Authentic Product UI Showcase) ──── */}
        <section className="py-20 md:py-28 border-b border-white/[0.08]" id="workspace">
          <div className="max-w-7xl mx-auto px-6">
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 items-start">
              {/* Left: Headline + Explanatory Text */}
              <div className="lg:col-span-5 space-y-6">
                <div>
                  <span className="text-[11px] font-mono uppercase tracking-widest text-cyan-400 font-semibold block mb-2">
                    THE WORKSPACE
                  </span>
                  <h2 className="text-3xl sm:text-4xl font-bold tracking-tight text-white leading-tight">
                    AN OPERATING ENVIRONMENT FOR STRATEGIC DEFENSE.
                  </h2>
                </div>

                <p className="text-sm text-slate-300 leading-relaxed">
                  Decisions cannot rely on opaque summaries. The InsightEngine Decision Workspace renders every piece of retrieved evidence, specialist workstream, and deterministic calculation side-by-side with emerging recommendations.
                </p>

                <div className="pt-4 border-t border-white/[0.08] space-y-4">
                  <div className="flex items-start gap-3">
                    <div className="w-1.5 h-1.5 rounded-full bg-cyan-400 mt-1.5 shrink-0" />
                    <div>
                      <div className="text-xs font-semibold text-white">Auditable Lineage</div>
                      <div className="text-xs text-slate-400 mt-0.5">
                        Every sentence traces back to indexed Form 10-K sections or verified external indicators.
                      </div>
                    </div>
                  </div>

                  <div className="flex items-start gap-3">
                    <div className="w-1.5 h-1.5 rounded-full bg-cyan-400 mt-1.5 shrink-0" />
                    <div>
                      <div className="text-xs font-semibold text-white">Deterministic Financial Reasoning</div>
                      <div className="text-xs text-slate-400 mt-0.5">
                        All margin, revenue, and sensitivity calculations run in isolated Python environments.
                      </div>
                    </div>
                  </div>

                  <div className="flex items-start gap-3">
                    <div className="w-1.5 h-1.5 rounded-full bg-cyan-400 mt-1.5 shrink-0" />
                    <div>
                      <div className="text-xs font-semibold text-white">Human Decision Authority</div>
                      <div className="text-xs text-slate-400 mt-0.5">
                        Autonomous agents advise and reconcile. The human executive retains authority.
                      </div>
                    </div>
                  </div>
                </div>

                <div className="pt-2">
                  <Link
                    href={workspaceHref}
                    className="inline-flex items-center gap-2 text-xs font-medium text-cyan-400 hover:text-cyan-300 transition-colors"
                  >
                    <span>View Workspace in Action</span>
                    <ChevronRight size={14} />
                  </Link>
                </div>
              </div>

              {/* Right: Large Authentic Product UI */}
              <div className="lg:col-span-7">
                <div className="border border-white/[0.12] bg-[#0A111A] shadow-2xl rounded-sm overflow-hidden text-xs">
                  {/* Window Bar */}
                  <div className="px-4 py-3 bg-[#071019] border-b border-white/[0.08] flex items-center justify-between">
                    <div className="flex items-center gap-2.5">
                      <div className="w-2.5 h-2.5 rounded-full bg-emerald-500/80" />
                      <span className="font-mono text-[11px] text-slate-300 font-medium">
                        DECISION-042 // Omnichannel Fulfillment Capital Allocation
                      </span>
                    </div>
                    <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-cyan-500/10 border border-cyan-500/30 text-cyan-300">
                      REAL_PUBLIC_DATA
                    </span>
                  </div>

                  {/* UI Body */}
                  <div className="p-5 space-y-5 bg-[#0A111A]">
                    {/* Decision Header Strip */}
                    <div className="p-4 border border-white/[0.08] bg-[#0E1722] flex flex-col md:flex-row md:items-center justify-between gap-4">
                      <div>
                        <div className="text-[10px] font-mono text-slate-400 uppercase tracking-wider">
                          Strategic Query
                        </div>
                        <div className="text-sm font-semibold text-white mt-0.5">
                          How should Walmart allocate automated fulfillment capital across FY25?
                        </div>
                      </div>
                      <div className="flex items-center gap-3 shrink-0">
                        <div className="text-right">
                          <div className="text-[10px] font-mono text-slate-400 uppercase">Status</div>
                          <div className="text-xs font-mono text-cyan-400 font-semibold">RECONCILING</div>
                        </div>
                      </div>
                    </div>

                    {/* Workstream Matrix */}
                    <div>
                      <div className="text-[10px] font-mono text-slate-400 uppercase tracking-wider mb-2 flex items-center justify-between">
                        <span>Agent Pipeline Workstreams</span>
                        <span className="text-slate-400">5 of 5 Completed</span>
                      </div>
                      <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                        <div className="p-2.5 border border-white/[0.06] bg-[#071019]">
                          <div className="flex items-center justify-between text-[11px]">
                            <span className="text-slate-300 font-medium">CEO Planning</span>
                            <span className="text-emerald-400 font-mono text-[10px]">PASS</span>
                          </div>
                          <div className="text-[10px] text-slate-400 mt-1">Goal decomposed</div>
                        </div>

                        <div className="p-2.5 border border-white/[0.06] bg-[#071019]">
                          <div className="flex items-center justify-between text-[11px]">
                            <span className="text-slate-300 font-medium">Market Intel</span>
                            <span className="text-emerald-400 font-mono text-[10px]">PASS</span>
                          </div>
                          <div className="text-[10px] text-slate-400 mt-1">eCommerce demand</div>
                        </div>

                        <div className="p-2.5 border border-white/[0.06] bg-[#071019]">
                          <div className="flex items-center justify-between text-[11px]">
                            <span className="text-slate-300 font-medium">Customer Behavior</span>
                            <span className="text-emerald-400 font-mono text-[10px]">PASS</span>
                          </div>
                          <div className="text-[10px] text-slate-400 mt-1">Delivery speed index</div>
                        </div>

                        <div className="p-2.5 border border-white/[0.06] bg-[#071019]">
                          <div className="flex items-center justify-between text-[11px]">
                            <span className="text-slate-300 font-medium">Competitor Context</span>
                            <span className="text-emerald-400 font-mono text-[10px]">PASS</span>
                          </div>
                          <div className="text-[10px] text-slate-400 mt-1">Target & Amazon</div>
                        </div>

                        <div className="p-2.5 border border-white/[0.06] bg-[#071019]">
                          <div className="flex items-center justify-between text-[11px]">
                            <span className="text-slate-300 font-medium">Finance Analysis</span>
                            <span className="text-emerald-400 font-mono text-[10px]">CALC_OK</span>
                          </div>
                          <div className="text-[10px] text-slate-400 mt-1">Deterministic math</div>
                        </div>

                        <div className="p-2.5 border border-cyan-500/30 bg-[#071019]">
                          <div className="flex items-center justify-between text-[11px]">
                            <span className="text-cyan-300 font-medium">Recommendation</span>
                            <span className="text-cyan-400 font-mono text-[10px]">ACTIVE</span>
                          </div>
                          <div className="text-[10px] text-cyan-400/80 mt-1">Synthesis in progress</div>
                        </div>
                      </div>
                    </div>

                    {/* Evidence Inspector Drawer */}
                    <div className="p-3.5 border border-white/[0.08] bg-[#071019] space-y-2">
                      <div className="flex items-center justify-between">
                        <span className="text-[10px] font-mono uppercase tracking-wider text-cyan-400">
                          Active Evidence Citation
                        </span>
                        <span className="text-[10px] font-mono text-slate-400">
                          Form 10-K // Item 7 MD&A // p. 24
                        </span>
                      </div>
                      <div className="text-[11px] text-slate-300 font-mono bg-[#0A111A] p-3 border-l-2 border-cyan-500 border-y border-r border-white/[0.04]">
                        &quot;Supply chain automation investments continue to drive fulfillment unit cost reductions across our regional distribution network, enabling higher throughput and improved on-time inventory placement.&quot;
                      </div>
                      <div className="flex items-center justify-between text-[10px] text-slate-400 pt-1">
                        <span>Lineage: SEC EDGAR 0000104169-24-000033</span>
                        <span>Similarity Score: 0.884</span>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* ── SECTION 4 — GOVERNANCE ────────────────────────────────────── */}
        <section className="py-20 md:py-28 border-b border-white/[0.08] bg-[#0A111A]" id="governance">
          <div className="max-w-7xl mx-auto px-6">
            <div className="max-w-3xl mb-16">
              <span className="text-[11px] font-mono uppercase tracking-widest text-cyan-400 font-semibold block mb-2">
                GOVERNANCE & TRUST
              </span>
              <h2 className="text-3xl sm:text-4xl font-bold tracking-tight text-white">
                BUILT FOR DECISIONS THAT MUST BE DEFENSIBLE.
              </h2>
            </div>

            {/* Four Vertical Columns Separated by Thin Rules (No rounded cards) */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 border-t border-b border-white/[0.08] divide-y md:divide-y-0 md:divide-x divide-white/[0.08]">
              {/* Column 1 */}
              <div className="py-8 px-6 lg:px-8 flex flex-col justify-between">
                <div>
                  <div className="w-8 h-8 rounded-sm bg-[#0E1722] border border-white/[0.12] flex items-center justify-center text-cyan-400 mb-6">
                    <FileCheck size={16} />
                  </div>
                  <h3 className="text-sm font-bold tracking-tight text-white mb-2">
                    Evidence with Provenance
                  </h3>
                  <p className="text-xs text-slate-400 leading-relaxed">
                    Every data point, quotation, and trend is anchored to verified public filings with verifiable source URLs, retrieval timestamps, and exact document coordinates.
                  </p>
                </div>
                <div className="mt-8 pt-4 border-t border-white/[0.04] text-[10px] font-mono text-slate-400 uppercase">
                  CLASSIFICATION: REAL_PUBLIC_DATA
                </div>
              </div>

              {/* Column 2 */}
              <div className="py-8 px-6 lg:px-8 flex flex-col justify-between">
                <div>
                  <div className="w-8 h-8 rounded-sm bg-[#0E1722] border border-white/[0.12] flex items-center justify-center text-cyan-400 mb-6">
                    <Calculator size={16} />
                  </div>
                  <h3 className="text-sm font-bold tracking-tight text-white mb-2">
                    Deterministic Financial Reasoning
                  </h3>
                  <p className="text-xs text-slate-400 leading-relaxed">
                    Financial calculations, ratios, and sensitivities are never computed by LLM probability. All arithmetic executes in auditable Python runtimes with explicit formulas.
                  </p>
                </div>
                <div className="mt-8 pt-4 border-t border-white/[0.04] text-[10px] font-mono text-slate-400 uppercase">
                  NO LLM ARITHMETIC
                </div>
              </div>

              {/* Column 3 */}
              <div className="py-8 px-6 lg:px-8 flex flex-col justify-between">
                <div>
                  <div className="w-8 h-8 rounded-sm bg-[#0E1722] border border-white/[0.12] flex items-center justify-center text-cyan-400 mb-6">
                    <Sliders size={16} />
                  </div>
                  <h3 className="text-sm font-bold tracking-tight text-white mb-2">
                    Explicit Assumptions
                  </h3>
                  <p className="text-xs text-slate-400 leading-relaxed">
                    Hypothetical simulation inputs and scenario variables are strictly segregated from observed enterprise records, eliminating hallucinated business metrics.
                  </p>
                </div>
                <div className="mt-8 pt-4 border-t border-white/[0.04] text-[10px] font-mono text-slate-400 uppercase">
                  SIMULATION_ASSUMPTION
                </div>
              </div>

              {/* Column 4 */}
              <div className="py-8 px-6 lg:px-8 flex flex-col justify-between">
                <div>
                  <div className="w-8 h-8 rounded-sm bg-[#0E1722] border border-white/[0.12] flex items-center justify-center text-cyan-400 mb-6">
                    <UserCheck size={16} />
                  </div>
                  <h3 className="text-sm font-bold tracking-tight text-white mb-2">
                    Human Decision Authority
                  </h3>
                  <p className="text-xs text-slate-400 leading-relaxed">
                    InsightEngine serves the executive decision maker. The system orchestrates analysis and highlights strategic trade-offs, but never initiates autonomous execution.
                  </p>
                </div>
                <div className="mt-8 pt-4 border-t border-white/[0.04] text-[10px] font-mono text-slate-400 uppercase">
                  HUMAN-IN-THE-LOOP
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* ── SECTION 5 — KNOWLEDGE FOUNDATION ─────────────────────────── */}
        <section className="py-20 md:py-28 border-b border-white/[0.08]" id="knowledge">
          <div className="max-w-7xl mx-auto px-6">
            <div className="max-w-3xl mb-16">
              <span className="text-[11px] font-mono uppercase tracking-widest text-cyan-400 font-semibold block mb-2">
                KNOWLEDGE FOUNDATION
              </span>
              <h2 className="text-3xl sm:text-4xl font-bold tracking-tight text-white">
                REAL SOURCES. REAL CONTEXT.
              </h2>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-stretch">
              {/* Left: Explanation */}
              <div className="lg:col-span-4 p-8 border border-white/[0.08] bg-[#0A111A] flex flex-col justify-between">
                <div className="space-y-4">
                  <div className="text-[10px] font-mono text-cyan-400 uppercase tracking-widest">
                    UNIFIED REPOSITORY
                  </div>
                  <h3 className="text-xl font-bold text-white tracking-tight">
                    Walmart FY2024 Form 10-K
                  </h3>
                  <p className="text-xs text-slate-400 leading-relaxed">
                    InsightEngine maintains a single enterprise knowledge base in PostgreSQL and Qdrant. No fragmented knowledge silos, no unverified training scrapers.
                  </p>
                  <p className="text-xs text-slate-400 leading-relaxed">
                    Every vector embedding is linked directly to primary document text with immutable chunk hashes, page offsets, and SEC filing metadata.
                  </p>
                </div>

                <div className="pt-6 border-t border-white/[0.06]">
                  <Link
                    href="/knowledge-base"
                    className="inline-flex items-center gap-2 text-xs font-semibold text-cyan-400 hover:text-cyan-300 transition-colors"
                  >
                    <span>Browse Corpus in Knowledge Explorer</span>
                    <ArrowRight size={14} />
                  </Link>
                </div>
              </div>

              {/* Center: Walmart 10-K Document Visual */}
              <div className="lg:col-span-5 p-6 border border-white/[0.08] bg-[#071019] flex flex-col justify-between">
                <div>
                  <div className="flex items-center justify-between pb-4 mb-4 border-b border-white/[0.08]">
                    <div className="flex items-center gap-2">
                      <FileText size={14} className="text-cyan-400" />
                      <span className="text-xs font-mono text-slate-200">
                        UNITED STATES SECURITIES AND EXCHANGE COMMISSION
                      </span>
                    </div>
                    <span className="text-[10px] font-mono text-slate-400">WASHINGTON, D.C.</span>
                  </div>

                  <div className="space-y-3 font-mono text-[11px] text-slate-400 leading-relaxed">
                    <div className="text-center font-bold text-white text-xs tracking-wider pb-2 border-b border-white/[0.04]">
                      FORM 10-K // ANNUAL REPORT PURSUANT TO SECTION 13
                    </div>
                    <div className="text-slate-300">
                      WALMART INC. (Exact name of registrant as specified in its charter)
                    </div>
                    <div className="text-slate-400 text-[10px]">
                      Commission file number: 001-06991 | CIK: 0000104169
                    </div>
                    <div className="p-3 bg-[#0A111A] border border-white/[0.06] text-slate-300 text-[10px] space-y-1 mt-3">
                      <div className="font-semibold text-white">Item 1. Business</div>
                      <div>Item 1A. Risk Factors</div>
                      <div>Item 7. Management&apos;s Discussion and Analysis (MD&amp;A)</div>
                      <div>Item 8. Consolidated Financial Statements</div>
                    </div>
                  </div>
                </div>

                <div className="mt-6 pt-3 border-t border-white/[0.06] flex items-center justify-between text-[10px] font-mono text-slate-400">
                  <span>FISCAL YEAR ENDED JAN 31, 2024</span>
                  <span className="text-emerald-400">VERIFIED & INDEXED</span>
                </div>
              </div>

              {/* Right: Data Specification List */}
              <div className="lg:col-span-3 p-6 border border-white/[0.08] bg-[#0A111A] flex flex-col justify-between">
                <div>
                  <div className="text-[10px] font-mono text-slate-400 uppercase tracking-widest mb-4">
                    INDEX SPECIFICATIONS
                  </div>
                  <div className="space-y-4 font-mono text-xs divide-y divide-white/[0.06]">
                    <div className="flex justify-between items-center pt-2">
                      <span className="text-slate-400">PAGES</span>
                      <span className="text-white font-bold">100</span>
                    </div>
                    <div className="flex justify-between items-center pt-2">
                      <span className="text-slate-400">INDEXED CHUNKS</span>
                      <span className="text-cyan-400 font-bold">14,549</span>
                    </div>
                    <div className="flex justify-between items-center pt-2">
                      <span className="text-slate-400">QDRANT VECTORS</span>
                      <span className="text-white font-bold">14,549</span>
                    </div>
                    <div className="flex justify-between items-center pt-2">
                      <span className="text-slate-400">DIMENSIONS</span>
                      <span className="text-slate-300 font-bold">768</span>
                    </div>
                    <div className="flex justify-between items-center pt-2">
                      <span className="text-slate-400">PROVENANCE</span>
                      <span className="text-emerald-400 font-bold text-[10px]">REAL_PUBLIC_DATA</span>
                    </div>
                    <div className="flex justify-between items-center pt-2">
                      <span className="text-slate-400">SYNTHETIC DATA</span>
                      <span className="text-slate-300 font-bold">0</span>
                    </div>
                  </div>
                </div>

                <div className="mt-6 pt-4 border-t border-white/[0.06] text-[10px] font-mono text-slate-400">
                  COLLECTION: walmart_knowledge_base
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* ── SECTION 6 — FINAL CINEMATIC CTA ──────────────────────────── */}
        <section className="py-24 md:py-32 border-b border-white/[0.08] bg-[#071019] relative overflow-hidden">
          <div className="absolute inset-0 opacity-[0.04] pointer-events-none bg-[radial-gradient(#06b6d4_1px,transparent_1px)] [background-size:32px_32px]" />

          <div className="max-w-5xl mx-auto px-6 text-center relative">
            <h2 className="text-3xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight text-white leading-tight">
              TURN COMPLEX QUESTIONS
              <br />
              INTO CLEARER DECISIONS.
            </h2>
            <p className="mt-6 text-sm sm:text-base text-slate-400 max-w-xl mx-auto leading-relaxed">
              Equip executive leaders with auditable multi-agent intelligence anchored directly in verified corporate public data.
            </p>

            <div className="mt-10 flex flex-wrap items-center justify-center gap-4">
              <Link
                href="/signup"
                className="inline-flex items-center gap-2 px-7 py-3.5 rounded-sm bg-cyan-600 hover:bg-cyan-500 text-white font-medium text-xs tracking-wider transition-colors shadow-sm"
              >
                <span>GET STARTED</span>
                <ArrowRight size={14} />
              </Link>
              <Link
                href="/knowledge-base"
                className="inline-flex items-center gap-2 px-7 py-3.5 rounded-sm border border-white/[0.14] bg-[#0A111A] hover:bg-[#0E1722] text-slate-200 font-medium text-xs tracking-wider transition-colors"
              >
                <span>EXPLORE KNOWLEDGE BASE</span>
              </Link>
            </div>
          </div>
        </section>
      </main>

      {/* ── FOOTER (Darkest Background, Restrained, Accurate) ─────────── */}
      <footer className="py-16 bg-[#04080e] border-t border-white/[0.06]">
        <div className="max-w-7xl mx-auto px-6 flex flex-col md:flex-row items-start md:items-center justify-between gap-8">
          <div>
            <div className="flex items-center gap-2.5">
              <div className="w-5 h-5 rounded-sm bg-[#0E1722] border border-cyan-500/40 flex items-center justify-center text-cyan-400 font-bold text-[10px]">
                IE
              </div>
              <span className="font-semibold text-sm tracking-tight text-white">
                InsightEngine
              </span>
            </div>
            <div className="text-[10px] font-mono text-slate-400 mt-1 uppercase tracking-widest">
              Enterprise Decision Intelligence Platform
            </div>
          </div>

          <div className="flex flex-wrap gap-8 text-xs text-slate-400 font-medium">
            <a href="#product" className="hover:text-white transition-colors">
              Product
            </a>
            <a href="#workflow" className="hover:text-white transition-colors">
              Decision Workflow
            </a>
            <a href="#knowledge" className="hover:text-white transition-colors">
              Knowledge
            </a>
            <a href="#governance" className="hover:text-white transition-colors">
              Governance
            </a>
            <Link href="/privacy" className="hover:text-white transition-colors">
              Privacy
            </Link>
            <Link href="/terms" className="hover:text-white transition-colors">
              Terms
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
