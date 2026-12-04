'use client';

import React, { useState, useEffect } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useAuth } from '@/components/AuthContext';
import { HealthBadge } from '@/components/HealthBadge';
import { ArrowRight, Lock, Mail, AlertCircle, CheckCircle2 } from 'lucide-react';

export default function LoginPage() {
  const router = useRouter();
  const { user, login, loading: authLoading } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [rememberMe, setRememberMe] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // If already authenticated, redirect to dashboard
  useEffect(() => {
    if (!authLoading && user) {
      router.replace('/dashboard');
    }
  }, [user, authLoading, router]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);

    try {
      const result = await login(email, password);
      if (result.success) {
        router.push('/dashboard');
      } else {
        setError(result.error || 'Invalid email or password.');
      }
    } catch {
      setError('An unexpected error occurred. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#071019] text-[#e2e8f0] flex flex-col justify-between selection:bg-cyan-500/20 selection:text-cyan-200">
      {/* ── Top Header Bar ────────────────────────────────────────────── */}
      <header className="h-16 border-b border-white/[0.08] px-6 flex items-center justify-between bg-[#071019]/90">
        <Link href="/" className="flex items-center gap-3 group">
          <div className="w-7 h-7 rounded-sm bg-[#0E1722] border border-cyan-500/40 flex items-center justify-center text-cyan-400 font-bold text-xs tracking-wider group-hover:border-cyan-400 transition-colors">
            IE
          </div>
          <div className="flex flex-col">
            <span className="font-semibold text-xs tracking-tight text-white group-hover:text-cyan-200 transition-colors">
              InsightEngine
            </span>
            <span className="text-[9px] font-mono text-slate-400 uppercase tracking-widest -mt-0.5">
              Enterprise Decision Intelligence
            </span>
          </div>
        </Link>
        <HealthBadge />
      </header>

      {/* ── Editorial Split Container ─────────────────────────────────── */}
      <div className="flex-1 max-w-6xl w-full mx-auto px-6 py-12 flex items-center">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 lg:gap-16 w-full items-center">
          {/* Left Column: Dark Editorial Brand Statement */}
          <div className="lg:col-span-6 space-y-8">
            <div className="space-y-3">
              <span className="text-[11px] font-mono uppercase tracking-widest text-cyan-400 font-semibold">
                OPERATING ENVIRONMENT
              </span>
              <h1 className="text-4xl sm:text-5xl font-extrabold text-white tracking-tight leading-tight">
                Welcome back.
              </h1>
              <p className="text-base text-slate-300 leading-relaxed max-w-md">
                Continue building evidence-backed decisions.
              </p>
            </div>

            {/* Subtle Visual of Decision / Evidence / Analysis */}
            <div className="p-6 border border-white/[0.08] bg-[#0A111A] space-y-4">
              <div className="text-[10px] font-mono uppercase tracking-wider text-slate-400">
                DECISION CONTINUUM
              </div>

              <div className="space-y-3">
                <div className="p-3 border border-white/[0.06] bg-[#071019] flex items-center justify-between">
                  <div>
                    <div className="text-[10px] font-mono text-cyan-400">STAGE 01 // DEFINITION</div>
                    <div className="text-xs font-medium text-white mt-0.5">Decision Formulation</div>
                  </div>
                  <span className="w-1.5 h-1.5 rounded-full bg-cyan-400" />
                </div>

                <div className="p-3 border border-white/[0.06] bg-[#071019] flex items-center justify-between">
                  <div>
                    <div className="text-[10px] font-mono text-cyan-400">STAGE 02 // RETRIEVAL</div>
                    <div className="text-xs font-medium text-white mt-0.5">Form 10-K Evidence Anchor</div>
                  </div>
                  <span className="text-[10px] font-mono text-slate-400">14,549 CHUNKS</span>
                </div>

                <div className="p-3 border border-white/[0.06] bg-[#071019] flex items-center justify-between">
                  <div>
                    <div className="text-[10px] font-mono text-cyan-400">STAGE 03 // MULTI-AGENT</div>
                    <div className="text-xs font-medium text-white mt-0.5">Specialist Analysis & Reconciliation</div>
                  </div>
                  <span className="text-[10px] font-mono text-emerald-400">AUDITED</span>
                </div>
              </div>
            </div>

            <div className="text-xs font-mono text-slate-400">
              Corpus: <span className="text-slate-200">Walmart FY2024 Form 10-K</span> (100 pages, 0 synthetic)
            </div>
          </div>

          {/* Right Column: Clean, Spacious Sign In Form */}
          <div className="lg:col-span-6">
            <div className="p-8 sm:p-10 border border-white/[0.12] bg-[#0A111A] rounded-sm shadow-xl space-y-6">
              <div>
                <h2 className="text-xl sm:text-2xl font-bold tracking-tight text-white">
                  Sign in to InsightEngine
                </h2>
                <p className="text-xs text-slate-400 mt-1">
                  Enter your enterprise credentials to access the workspace.
                </p>
              </div>

              {error && (
                <div className="p-3.5 rounded-sm border border-red-500/30 bg-red-500/10 text-red-300 text-xs flex items-start gap-2.5">
                  <AlertCircle size={15} className="shrink-0 mt-0.5" />
                  <span>{error}</span>
                </div>
              )}

              <form onSubmit={handleSubmit} className="space-y-4">
                <div className="space-y-1.5">
                  <label className="text-xs font-medium text-slate-300">Work Email</label>
                  <div className="relative">
                    <input
                      type="email"
                      required
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      placeholder="analyst@enterprise.com"
                      className="w-full px-3 py-2.5 bg-[#09121c] border border-white/[0.12] rounded-sm text-xs text-white placeholder:text-slate-500 focus:outline-none focus:border-cyan-500 transition-colors"
                    />
                  </div>
                </div>

                <div className="space-y-1.5">
                  <div className="flex items-center justify-between">
                    <label className="text-xs font-medium text-slate-300">Password</label>
                    <a
                      href="#"
                      onClick={(e) => {
                        e.preventDefault();
                        setError('Password reset is managed by your system administrator.');
                      }}
                      className="text-[11px] text-cyan-400 hover:text-cyan-300 transition-colors"
                    >
                      Forgot password?
                    </a>
                  </div>
                  <div className="relative">
                    <input
                      type="password"
                      required
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      placeholder="••••••••••••"
                      className="w-full px-3 py-2.5 bg-[#09121c] border border-white/[0.12] rounded-sm text-xs text-white placeholder:text-slate-500 focus:outline-none focus:border-cyan-500 transition-colors"
                    />
                  </div>
                </div>

                <div className="flex items-center justify-between pt-1">
                  <label className="flex items-center gap-2 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={rememberMe}
                      onChange={(e) => setRememberMe(e.target.checked)}
                      className="rounded-sm bg-[#09121c] border-white/[0.14] text-cyan-500 focus:ring-0 focus:ring-offset-0 h-3.5 w-3.5"
                    />
                    <span className="text-xs text-slate-400">Remember me</span>
                  </label>
                </div>

                <button
                  type="submit"
                  disabled={loading}
                  className="w-full py-2.5 px-4 rounded-sm bg-cyan-600 hover:bg-cyan-500 text-white font-medium text-xs tracking-wider transition-colors disabled:opacity-50 flex items-center justify-center gap-2 shadow-sm"
                >
                  {loading ? (
                    <span>Authenticating...</span>
                  ) : (
                    <>
                      <span>Sign in</span>
                      <ArrowRight size={14} />
                    </>
                  )}
                </button>
              </form>

              <div className="pt-4 border-t border-white/[0.08] text-center text-xs text-slate-400">
                Don&apos;t have an account?{' '}
                <Link href="/signup" className="text-cyan-400 hover:text-cyan-300 font-medium transition-colors">
                  Create an account
                </Link>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* ── Footer ────────────────────────────────────────────────────── */}
      <footer className="h-12 border-t border-white/[0.06] px-6 flex items-center justify-between text-[11px] font-mono text-slate-400 bg-[#04080e]">
        <span>InsightEngine // Decision Intelligence</span>
        <span>AUDITED ENTERPRISE ACCESS</span>
      </footer>
    </div>
  );
}
