'use client';

import React from 'react';
import { AppShell } from '@/components/AppShell';
import { ProtectedRoute } from '@/components/ProtectedRoute';
import { PageHeader } from '@/components/ui/PageHeader';
import { SectionHeader } from '@/components/ui/SectionHeader';
import { StatusBadge } from '@/components/ui/StatusBadge';
import {
  Shield, Cpu, Database, Bell, Key, Sparkles, CheckCircle2,
} from 'lucide-react';

export default function SettingsPage() {
  return (
    <ProtectedRoute>
      <AppShell>
        <div className="space-y-6 max-w-4xl mx-auto">
          <PageHeader
            title="System Settings & Governance"
            subtitle="Platform guardrails, deterministic arithmetic enforcement, and vector retrieval policies"
          />

          {/* Section 1: Non-Negotiable Governance Rules */}
          <div
            className="p-5 rounded-lg border space-y-4"
            style={{
              borderColor: 'var(--ie-border-subtle)',
              background: 'var(--ie-bg-surface)',
            }}
          >
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Shield size={16} className="text-cyan-400" />
                <h3 className="text-xs font-semibold text-slate-200">
                  Data Provenance & Safety Rules (AGENTS.md)
                </h3>
              </div>
              <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                Active & Enforced
              </span>
            </div>
            <p className="text-[11px] text-slate-400">
              InsightEngine strictly enforces provenance classification on all facts, figures, and agent assertions.
            </p>

            <div className="space-y-2.5 text-xs">
              <div
                className="p-3 rounded-md border flex items-center justify-between"
                style={{
                  borderColor: 'var(--ie-border-subtle)',
                  background: 'var(--ie-bg-elevated)',
                }}
              >
                <div>
                  <div className="font-medium text-slate-200">Strict Provenance Tagging</div>
                  <div className="text-[11px] text-slate-400">
                    Require every data point to carry REAL_PUBLIC_DATA, DERIVED_DATA, SYNTHETIC_DATA, or SIMULATION_ASSUMPTION.
                  </div>
                </div>
                <StatusBadge status="verified" label="Always Enforced" size="sm" />
              </div>

              <div
                className="p-3 rounded-md border flex items-center justify-between"
                style={{
                  borderColor: 'var(--ie-border-subtle)',
                  background: 'var(--ie-bg-elevated)',
                }}
              >
                <div>
                  <div className="font-medium text-slate-200">Deterministic Financial Arithmetic</div>
                  <div className="text-[11px] text-slate-400">
                    Prohibit LLM arithmetic. Route all margin, revenue, and cost calculations to deterministic Python backend.
                  </div>
                </div>
                <StatusBadge status="verified" label="Always Enforced" size="sm" />
              </div>

              <div
                className="p-3 rounded-md border flex items-center justify-between"
                style={{
                  borderColor: 'var(--ie-border-subtle)',
                  background: 'var(--ie-bg-elevated)',
                }}
              >
                <div>
                  <div className="font-medium text-slate-200">Simulation Isolation Sandbox</div>
                  <div className="text-[11px] text-slate-400">
                    Ensure what-if scenario parameter changes never mutate underlying knowledge stores or live records.
                  </div>
                </div>
                <StatusBadge status="verified" label="Always Enforced" size="sm" />
              </div>
            </div>
          </div>

          {/* Section 2: Retrieval & Model Configuration (Read-Only / Coming Soon) */}
          <div
            className="p-5 rounded-lg border space-y-4"
            style={{
              borderColor: 'var(--ie-border-subtle)',
              background: 'var(--ie-bg-surface)',
            }}
          >
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Database size={16} className="text-cyan-400" />
                <h3 className="text-xs font-semibold text-slate-200">
                  Embedding & Vector Retrieval Parameters
                </h3>
              </div>
              <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-slate-800 text-slate-400">
                System Default
              </span>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
              <div
                className="p-3 rounded-md border space-y-1"
                style={{
                  borderColor: 'var(--ie-border-subtle)',
                  background: 'var(--ie-bg-elevated)',
                }}
              >
                <span className="text-[10px] text-slate-500 font-mono">Embedding Model</span>
                <div className="font-semibold text-slate-200">gemini-embedding-2</div>
                <span className="text-[10px] text-slate-400">768 dimensions</span>
              </div>

              <div
                className="p-3 rounded-md border space-y-1"
                style={{
                  borderColor: 'var(--ie-border-subtle)',
                  background: 'var(--ie-bg-elevated)',
                }}
              >
                <span className="text-[10px] text-slate-500 font-mono">Distance Metric</span>
                <div className="font-semibold text-slate-200">Cosine Similarity</div>
                <span className="text-[10px] text-slate-400">Qdrant collection</span>
              </div>

              <div
                className="p-3 rounded-md border space-y-1"
                style={{
                  borderColor: 'var(--ie-border-subtle)',
                  background: 'var(--ie-bg-elevated)',
                }}
              >
                <span className="text-[10px] text-slate-500 font-mono">Top-K Chunks Default</span>
                <div className="font-semibold text-slate-200">5 Chunks</div>
                <span className="text-[10px] text-slate-400">Score threshold: 0.70</span>
              </div>
            </div>
          </div>

          {/* Section 3: Notification & Webhook Preferences */}
          <div
            className="p-5 rounded-lg border space-y-4"
            style={{
              borderColor: 'var(--ie-border-subtle)',
              background: 'var(--ie-bg-surface)',
            }}
          >
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Bell size={16} className="text-amber-400" />
                <h3 className="text-xs font-semibold text-slate-200">
                  Executive Notification Preferences
                </h3>
              </div>
              <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-slate-800 text-slate-500">
                Coming soon
              </span>
            </div>
            <p className="text-[11px] text-slate-500">
              Webhook delivery and email briefing digests upon completion of multi-agent recommendation cycles are coming soon in future release phases.
            </p>
          </div>
        </div>
      </AppShell>
    </ProtectedRoute>
  );
}
