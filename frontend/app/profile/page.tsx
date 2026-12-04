'use client';

import React from 'react';
import Link from 'next/link';
import { AppShell } from '@/components/AppShell';
import { ProtectedRoute } from '@/components/ProtectedRoute';
import { PageHeader } from '@/components/ui/PageHeader';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { useAuth } from '@/components/AuthContext';
import {
  User as UserIcon, Shield, Mail, Calendar, Key, CheckCircle, Lock,
} from 'lucide-react';

export default function ProfilePage() {
  const { user } = useAuth();

  return (
    <ProtectedRoute>
      <AppShell>
        <div className="space-y-6 max-w-4xl mx-auto">
          <PageHeader
            title="User Profile"
            subtitle="View authenticated identity, security credentials, and role privileges"
          />

          {/* Profile Card */}
          <div
            className="rounded-lg border overflow-hidden"
            style={{
              borderColor: 'var(--ie-border-subtle)',
              background: 'var(--ie-bg-surface)',
            }}
          >
            {/* Header Banner */}
            <div
              className="p-6 border-b flex items-center gap-4"
              style={{
                borderColor: 'var(--ie-border-subtle)',
                background: 'var(--ie-bg-elevated)',
              }}
            >
              <div className="w-12 h-12 rounded-sm bg-[#071019] border border-cyan-500/30 flex items-center justify-center text-base font-bold text-cyan-400">
                {user?.first_name ? user.first_name.charAt(0).toUpperCase() : user?.email ? user.email.charAt(0).toUpperCase() : 'U'}
              </div>
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <h3 className="text-sm font-semibold text-slate-100">
                    {user?.first_name ? `${user.first_name} ${user.last_name || ''}` : 'Authenticated User'}
                  </h3>
                  <StatusBadge
                    status={user?.role === 'ADMIN' ? 'active' : 'operational'}
                    label={user?.role || 'USER'}
                    size="sm"
                  />
                </div>
                <p className="text-xs text-slate-400 font-mono">{user?.email || '—'}</p>
              </div>
            </div>

            {/* Account Details Form Grid */}
            <div className="p-6 space-y-6">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
                <div className="space-y-1.5">
                  <label className="text-slate-400 font-medium flex items-center gap-1.5">
                    <UserIcon size={13} className="text-slate-500" />
                    <span>User ID (UUID)</span>
                  </label>
                  <div
                    className="p-2.5 rounded-md border font-mono text-slate-300 select-all"
                    style={{
                      borderColor: 'var(--ie-border-subtle)',
                      background: 'var(--ie-bg-elevated)',
                    }}
                  >
                    {user?.id || '—'}
                  </div>
                </div>

                <div className="space-y-1.5">
                  <label className="text-slate-400 font-medium flex items-center gap-1.5">
                    <Mail size={13} className="text-slate-500" />
                    <span>Email Address</span>
                  </label>
                  <div
                    className="p-2.5 rounded-md border font-mono text-slate-300"
                    style={{
                      borderColor: 'var(--ie-border-subtle)',
                      background: 'var(--ie-bg-elevated)',
                    }}
                  >
                    {user?.email || '—'}
                  </div>
                </div>

                <div className="space-y-1.5">
                  <label className="text-slate-400 font-medium flex items-center gap-1.5">
                    <Shield size={13} className="text-slate-500" />
                    <span>Assigned Role</span>
                  </label>
                  <div
                    className="p-2.5 rounded-md border font-mono text-slate-300 flex items-center justify-between"
                    style={{
                      borderColor: 'var(--ie-border-subtle)',
                      background: 'var(--ie-bg-elevated)',
                    }}
                  >
                    <span>{user?.role || 'USER'}</span>
                    <span className="text-[10px] text-cyan-400 font-mono">
                      {user?.role === 'ADMIN' ? 'Full Platform Privileges' : 'Standard Analyst Access'}
                    </span>
                  </div>
                </div>

                <div className="space-y-1.5">
                  <label className="text-slate-400 font-medium flex items-center gap-1.5">
                    <CheckCircle size={13} className="text-slate-500" />
                    <span>Account Status</span>
                  </label>
                  <div
                    className="p-2.5 rounded-md border font-medium text-emerald-400"
                    style={{
                      borderColor: 'var(--ie-border-subtle)',
                      background: 'var(--ie-bg-elevated)',
                    }}
                  >
                    {user?.is_active ? 'Active & In Good Standing' : 'Inactive'}
                  </div>
                </div>

                <div className="space-y-1.5">
                  <label className="text-slate-400 font-medium flex items-center gap-1.5">
                    <Calendar size={13} className="text-slate-500" />
                    <span>Account Created</span>
                  </label>
                  <div
                    className="p-2.5 rounded-md border font-mono text-slate-400"
                    style={{
                      borderColor: 'var(--ie-border-subtle)',
                      background: 'var(--ie-bg-elevated)',
                    }}
                  >
                    {user?.created_at ? new Date(user.created_at).toLocaleString() : '—'}
                  </div>
                </div>

                <div className="space-y-1.5">
                  <label className="text-slate-400 font-medium flex items-center gap-1.5">
                    <Lock size={13} className="text-slate-500" />
                    <span>Session Security</span>
                  </label>
                  <div
                    className="p-2.5 rounded-md border font-mono text-slate-400"
                    style={{
                      borderColor: 'var(--ie-border-subtle)',
                      background: 'var(--ie-bg-elevated)',
                    }}
                  >
                    HTTP-Only JWT Cookie
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </AppShell>
    </ProtectedRoute>
  );
}
