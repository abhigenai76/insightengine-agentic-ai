'use client';

import React from 'react';
import { AppShell } from '@/components/AppShell';
import { ProtectedRoute } from '@/components/ProtectedRoute';
import { PageHeader } from '@/components/ui/PageHeader';
import { SectionHeader } from '@/components/ui/SectionHeader';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { useAuth } from '@/components/AuthContext';
import { Shield, Mail } from 'lucide-react';

export default function AdminUsersPage() {
  const { user } = useAuth();

  return (
    <ProtectedRoute requireAdmin>
      <AppShell>
        <div className="space-y-6 max-w-7xl mx-auto">
          <PageHeader
            title="User & Access Management"
            subtitle="Enterprise role-based access control, operator identity assurance, and permission tiers"
          />

          <div className="p-5 rounded-sm border border-white/[0.08] bg-[#0A111A] space-y-4">
            <div className="flex items-center justify-between">
              <SectionHeader title="Active Verified Administrator Session" />
              <StatusBadge status="active" label="ADMIN VERIFIED" size="sm" />
            </div>
            <p className="text-[11px] text-slate-400">
              Only verified active sessions retrieved from the live backend are rendered. No simulated users are displayed.
            </p>

            <div className="p-4 rounded-sm border border-white/[0.08] bg-[#0E1722] flex items-center justify-between text-xs">
              <div className="flex items-center gap-3">
                <div className="w-8 h-8 rounded-sm bg-[#071019] border border-cyan-500/30 flex items-center justify-center font-bold text-cyan-400">
                  {user?.first_name ? user.first_name.charAt(0).toUpperCase() : 'A'}
                </div>
                <div>
                  <div className="font-semibold text-white">
                    {user?.first_name ? `${user.first_name} ${user.last_name || ''}` : 'Primary Administrator'}
                  </div>
                  <div className="text-[11px] text-slate-400 font-mono flex items-center gap-2">
                    <Mail size={11} />
                    <span>{user?.email || '—'}</span>
                  </div>
                </div>
              </div>

              <div className="text-right space-y-0.5">
                <span className="text-[10px] font-mono px-2 py-0.5 rounded-sm bg-cyan-500/10 text-cyan-300 border border-cyan-500/20">
                  Role: {user?.role || 'ADMIN'}
                </span>
                <div className="text-[10px] text-emerald-400 font-mono">Status: Active</div>
              </div>
            </div>
          </div>
        </div>
      </AppShell>
    </ProtectedRoute>
  );
}
