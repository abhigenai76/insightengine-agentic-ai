'use client';

import React, { useState, useEffect } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useAuth } from '@/components/AuthContext';
import { HealthBadge } from '@/components/HealthBadge';
import { ArrowRight, AlertCircle } from 'lucide-react';

export default function SignupPage() {
  const router = useRouter();
  const { user, signup, loading: authLoading } = useAuth();
  const [firstName, setFirstName] = useState('');
  const [lastName, setLastName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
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

    if (password !== confirmPassword) {
      setError('Passwords do not match.');
      return;
    }

    if (password.length < 8) {
      setError('Password must be at least 8 characters long.');
      return;
    }

    setLoading(true);

    try {
      const result = await signup(email, password, firstName, lastName);
      if (result.success) {
        router.push('/dashboard');
      } else {
        setError(result.error || 'Registration failed.');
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
                ANALYST REGISTRATION
              </span>
              <h1 className="text-4xl sm:text-5xl font-extrabold text-white tracking-tight leading-tight">
                Turn complex business questions into confident decisions.
              </h1>
              <p className="text-base text-slate-300 leading-relaxed max-w-md">
                Create an enterprise analyst account to formulate decision scenarios, query indexed SEC disclosures, and review multi-agent strategic briefs.
              </p>
            </div>

            {/* Platform Trust & Policy Specifications */}
            <div className="p-6 border border-white/[0.08] bg-[#0A111A] space-y-3 font-mono text-xs text-slate-400">
              <div className="flex items-center justify-between py-1 border-b border-white/[0.04]">
                <span>DEFAULT ACCESS TIER</span>
                <span className="text-cyan-400 font-bold">USER (Analyst)</span>
              </div>
              <div className="flex items-center justify-between py-1 border-b border-white/[0.04]">
                <span>VERIFIED REPOSITORY</span>
                <span className="text-white">Walmart FY2024 10-K</span>
              </div>
              <div className="flex items-center justify-between py-1 border-b border-white/[0.04]">
                <span>ARITHMETIC ENGINE</span>
                <span className="text-emerald-400">Deterministic Python</span>
              </div>
              <div className="flex items-center justify-between py-1">
                <span>SYNTHETIC POLLUTION</span>
                <span className="text-slate-300">0%</span>
              </div>
            </div>

            <div className="text-xs font-mono text-slate-400">
              Administrative role elevations require administrator review.
            </div>
          </div>

          {/* Right Column: Spacious Form */}
          <div className="lg:col-span-6">
            <div className="p-8 sm:p-10 border border-white/[0.12] bg-[#0A111A] rounded-sm shadow-xl space-y-6">
              <div>
                <h2 className="text-xl sm:text-2xl font-bold tracking-tight text-white">
                  Create your account
                </h2>
                <p className="text-xs text-slate-400 mt-1">
                  Fill in your details to initialize your workspace access.
                </p>
              </div>

              {error && (
                <div className="p-3.5 rounded-sm border border-red-500/30 bg-red-500/10 text-red-300 text-xs flex items-start gap-2.5">
                  <AlertCircle size={15} className="shrink-0 mt-0.5" />
                  <span>{error}</span>
                </div>
              )}

              <form onSubmit={handleSubmit} className="space-y-4">
                <div className="grid grid-cols-2 gap-3">
                  <div className="space-y-1.5">
                    <label className="text-xs font-medium text-slate-300">First Name</label>
                    <input
                      type="text"
                      required
                      value={firstName}
                      onChange={(e) => setFirstName(e.target.value)}
                      placeholder="Jane"
                      className="w-full px-3 py-2.5 bg-[#09121c] border border-white/[0.12] rounded-sm text-xs text-white placeholder:text-slate-500 focus:outline-none focus:border-cyan-500 transition-colors"
                    />
                  </div>
                  <div className="space-y-1.5">
                    <label className="text-xs font-medium text-slate-300">Last Name</label>
                    <input
                      type="text"
                      required
                      value={lastName}
                      onChange={(e) => setLastName(e.target.value)}
                      placeholder="Doe"
                      className="w-full px-3 py-2.5 bg-[#09121c] border border-white/[0.12] rounded-sm text-xs text-white placeholder:text-slate-500 focus:outline-none focus:border-cyan-500 transition-colors"
                    />
                  </div>
                </div>

                <div className="space-y-1.5">
                  <label className="text-xs font-medium text-slate-300">Work Email</label>
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="jane.doe@enterprise.com"
                    className="w-full px-3 py-2.5 bg-[#09121c] border border-white/[0.12] rounded-sm text-xs text-white placeholder:text-slate-500 focus:outline-none focus:border-cyan-500 transition-colors"
                  />
                </div>

                <div className="space-y-1.5">
                  <label className="text-xs font-medium text-slate-300">Password</label>
                  <input
                    type="password"
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Minimum 8 characters"
                    className="w-full px-3 py-2.5 bg-[#09121c] border border-white/[0.12] rounded-sm text-xs text-white placeholder:text-slate-500 focus:outline-none focus:border-cyan-500 transition-colors"
                  />
                </div>

                <div className="space-y-1.5">
                  <label className="text-xs font-medium text-slate-300">Confirm Password</label>
                  <input
                    type="password"
                    required
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    placeholder="Repeat password"
                    className="w-full px-3 py-2.5 bg-[#09121c] border border-white/[0.12] rounded-sm text-xs text-white placeholder:text-slate-500 focus:outline-none focus:border-cyan-500 transition-colors"
                  />
                </div>

                <button
                  type="submit"
                  disabled={loading}
                  className="w-full py-2.5 px-4 mt-2 rounded-sm bg-cyan-600 hover:bg-cyan-500 text-white font-medium text-xs tracking-wider transition-colors disabled:opacity-50 flex items-center justify-center gap-2 shadow-sm"
                >
                  {loading ? (
                    <span>Creating account...</span>
                  ) : (
                    <>
                      <span>Create account</span>
                      <ArrowRight size={14} />
                    </>
                  )}
                </button>
              </form>

              <div className="pt-4 border-t border-white/[0.08] text-center text-xs text-slate-400">
                Already have an account?{' '}
                <Link href="/login" className="text-cyan-400 hover:text-cyan-300 font-medium transition-colors">
                  Sign in
                </Link>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* ── Footer ────────────────────────────────────────────────────── */}
      <footer className="h-12 border-t border-white/[0.06] px-6 flex items-center justify-between text-[11px] font-mono text-slate-400 bg-[#04080e]">
        <span>InsightEngine // Registration</span>
        <span>ROLE: ANALYST (USER)</span>
      </footer>
    </div>
  );
}
