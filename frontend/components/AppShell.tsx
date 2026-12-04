'use client';

import React, { useState, useRef, useEffect } from 'react';
import Link from 'next/link';
import { usePathname, useRouter } from 'next/navigation';
import { useAuth } from './AuthContext';
import { HealthBadge } from './HealthBadge';
import {
  LayoutDashboard,
  PlusCircle,
  BarChart3,
  Target,
  FlaskConical,
  FileText,
  Database,
  Shield,
  Users,
  BookOpen,
  RefreshCw,
  Settings as SettingsIcon,
  Activity,
  ClipboardList,
  ChevronRight,
  LogOut,
  User as UserIcon,
  Menu,
  X,
  Search,
  Bell,
} from 'lucide-react';

interface AppShellProps {
  children: React.ReactNode;
}

interface NavItem {
  name: string;
  href: string;
  icon: React.ReactNode;
}

export function AppShell({ children }: AppShellProps) {
  const pathname = usePathname();
  const router = useRouter();
  const { user, isAdmin, logout } = useAuth();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [userDropdownOpen, setUserDropdownOpen] = useState(false);
  const userMenuRef = useRef<HTMLDivElement>(null);

  // Close dropdown on outside click
  useEffect(() => {
    function handleClick(e: MouseEvent) {
      if (userMenuRef.current && !userMenuRef.current.contains(e.target as Node)) {
        setUserDropdownOpen(false);
      }
    }
    document.addEventListener('mousedown', handleClick);
    return () => document.removeEventListener('mousedown', handleClick);
  }, []);

  const workspaceNav: NavItem[] = [
    { name: 'Overview', href: '/dashboard', icon: <LayoutDashboard size={14} /> },
    { name: 'Decisions', href: '/analyses', icon: <Target size={14} /> },
    { name: 'New Decision', href: '/new-decision', icon: <PlusCircle size={14} /> },
    { name: 'Analyses', href: '/analyses', icon: <BarChart3 size={14} /> },
    { name: 'Recommendations', href: '/recommendations', icon: <Target size={14} /> },
    { name: 'Scenarios', href: '/simulation', icon: <FlaskConical size={14} /> },
    { name: 'Reports', href: '/reports', icon: <FileText size={14} /> },
  ];

  const knowledgeNav: NavItem[] = [
    { name: 'Knowledge Base', href: '/knowledge-base', icon: <Database size={14} /> },
  ];

  const adminNav: NavItem[] = [
    { name: 'Overview', href: '/admin', icon: <Shield size={14} /> },
    { name: 'Users', href: '/admin/users', icon: <Users size={14} /> },
    { name: 'Knowledge', href: '/admin/knowledge', icon: <BookOpen size={14} /> },
    { name: 'Ingestion', href: '/admin/ingestion', icon: <RefreshCw size={14} /> },
    { name: 'System', href: '/admin/system', icon: <Activity size={14} /> },
    { name: 'Audit', href: '/admin/audit', icon: <ClipboardList size={14} /> },
  ];

  const isActive = (href: string) => {
    if (href === '/dashboard' && pathname === '/dashboard') return true;
    if (href === '/admin' && pathname === '/admin') return true;
    if (href === '/analyses' && pathname.startsWith('/analyses')) return true;
    if (href !== '/admin' && href !== '/dashboard' && href !== '/analyses' && pathname.startsWith(href)) return true;
    return false;
  };

  const getBreadcrumbs = () => {
    const segments = pathname.split('/').filter(Boolean);
    if (segments.length === 0) return ['Workspace', 'Overview'];
    const names: Record<string, string> = {
      dashboard: 'Overview',
      'new-decision': 'New Decision',
      analyses: 'Analyses',
      recommendations: 'Recommendations',
      simulation: 'Scenarios',
      reports: 'Reports',
      'knowledge-base': 'Knowledge Base',
      admin: 'Admin Console',
      users: 'User Management',
      knowledge: 'Sources',
      ingestion: 'Ingestion Pipeline',
      system: 'System Health',
      audit: 'Audit Log',
      profile: 'User Profile',
      settings: 'Settings',
    };
    return segments.map((s) => names[s] || s);
  };

  const getPageTitle = () => {
    const segments = pathname.split('/').filter(Boolean);
    if (segments.length === 0 || segments[0] === 'dashboard') return 'Overview';
    const names: Record<string, string> = {
      'new-decision': 'New Strategic Decision',
      analyses: 'Decision Analyses',
      recommendations: 'Strategic Recommendations',
      simulation: 'Scenario Simulation',
      reports: 'Executive Reports',
      'knowledge-base': 'Enterprise Knowledge Base',
      admin: 'Admin Operations',
      users: 'User Administration',
      knowledge: 'Source Management',
      ingestion: 'Ingestion Pipeline',
      system: 'System Status',
      audit: 'Audit Trail',
      profile: 'User Profile',
      settings: 'Workspace Settings',
    };
    return names[segments[0]] || segments[0];
  };

  const handleLogout = async () => {
    await logout();
    router.push('/login');
  };

  const renderNavGroup = (title: string, items: NavItem[]) => (
    <div className="mb-5">
      <div className="px-3 mb-1.5 text-[10px] font-mono uppercase tracking-widest text-slate-400 font-semibold">
        {title}
      </div>
      <nav className="space-y-0.5">
        {items.map((item, idx) => {
          const active = isActive(item.href) && (item.name !== 'Decisions' || pathname.startsWith('/analyses'));
          return (
            <Link
              key={`${item.href}-${idx}`}
              href={item.href}
              onClick={() => setSidebarOpen(false)}
              className={`flex items-center gap-2.5 px-3 py-1.5 rounded-sm text-xs transition-colors ${
                active
                  ? 'bg-cyan-500/10 text-cyan-300 font-medium border-l-2 border-cyan-400 pl-2.5'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-white/[0.03]'
              }`}
            >
              <span className={active ? 'text-cyan-400' : 'text-slate-400'}>
                {item.icon}
              </span>
              <span className="truncate tracking-tight">{item.name}</span>
            </Link>
          );
        })}
      </nav>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-[#071019] text-[#e2e8f0]">
      {/* ── Mobile Sidebar Backdrop ───────────────────────────────────── */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 bg-black/80 z-40 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* ── Left Sidebar (230px quiet dark editorial surface) ─────────── */}
      <aside
        className={`fixed inset-y-0 left-0 z-50 w-[230px] bg-[#0A111A] border-r border-white/[0.08] flex flex-col justify-between transition-transform duration-200 ease-in-out lg:static lg:translate-x-0 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div>
          {/* Brand Header */}
          <div className="h-14 px-4 border-b border-white/[0.08] flex items-center justify-between">
            <Link href="/dashboard" className="flex items-center gap-2.5 group">
              <div className="w-6 h-6 rounded-sm bg-[#0E1722] border border-cyan-500/40 flex items-center justify-center text-cyan-400 font-bold text-xs tracking-wider group-hover:border-cyan-400 transition-colors">
                IE
              </div>
              <div className="flex flex-col">
                <span className="font-semibold text-xs tracking-tight text-white group-hover:text-cyan-200 transition-colors">
                  InsightEngine
                </span>
                <span className="text-[9px] text-slate-400 uppercase tracking-widest font-mono -mt-0.5">
                  Decision Intelligence
                </span>
              </div>
            </Link>
            <button
              onClick={() => setSidebarOpen(false)}
              className="lg:hidden text-slate-400 hover:text-white p-1"
            >
              <X size={15} />
            </button>
          </div>

          {/* Navigation Groups */}
          <div className="p-3 overflow-y-auto max-h-[calc(100vh-140px)]">
            {renderNavGroup('WORKSPACE', workspaceNav)}
            {renderNavGroup('KNOWLEDGE', knowledgeNav)}
            {isAdmin && renderNavGroup('ADMIN', adminNav)}
          </div>
        </div>

        {/* Bottom User Section */}
        <div className="p-3 border-t border-white/[0.08] bg-[#071019]">
          <div className="flex items-center justify-between gap-2">
            <Link
              href="/profile"
              className="flex items-center gap-2.5 min-w-0 flex-1 hover:opacity-90 transition-opacity"
            >
              <div className="w-7 h-7 rounded-sm bg-[#0E1722] border border-white/[0.1] flex items-center justify-center text-xs font-semibold text-cyan-400 shrink-0">
                {user?.first_name ? user.first_name.charAt(0).toUpperCase() : user?.email ? user.email.charAt(0).toUpperCase() : 'U'}
              </div>
              <div className="min-w-0 flex-1">
                <div className="text-xs font-medium text-white truncate">
                  {user?.first_name ? `${user.first_name} ${user.last_name || ''}` : 'Operator'}
                </div>
                <div className="text-[10px] font-mono text-slate-400 truncate">
                  {user?.role || 'USER'}
                </div>
              </div>
            </Link>

            <div className="flex items-center gap-0.5">
              <Link
                href="/settings"
                title="Settings"
                className="p-1.5 rounded-sm hover:bg-[#0E1722] text-slate-400 hover:text-slate-200 transition-colors"
              >
                <SettingsIcon size={14} />
              </Link>
              <button
                onClick={handleLogout}
                title="Sign out"
                className="p-1.5 rounded-sm hover:bg-[#0E1722] text-slate-400 hover:text-red-400 transition-colors"
              >
                <LogOut size={14} />
              </button>
            </div>
          </div>
        </div>
      </aside>

      {/* ── Main Canvas (Compact Topbar + Workspace) ──────────────────── */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Topbar (56px) */}
        <header className="h-14 bg-[#0A111A] border-b border-white/[0.08] px-4 sm:px-6 flex items-center justify-between sticky top-0 z-30">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden text-slate-400 hover:text-white p-1"
            >
              <Menu size={16} />
            </button>

            {/* Breadcrumb Navigation & Page Title */}
            <div className="flex items-center gap-2 text-xs">
              <div className="flex items-center gap-1.5 text-slate-400 font-mono text-[11px]">
                {getBreadcrumbs().map((crumb, i, arr) => (
                  <React.Fragment key={crumb}>
                    <span
                      className={
                        i === arr.length - 1
                          ? 'text-slate-200 font-semibold'
                          : 'text-slate-400'
                      }
                    >
                      {crumb}
                    </span>
                    {i < arr.length - 1 && (
                      <ChevronRight size={10} className="text-slate-600" />
                    )}
                  </React.Fragment>
                ))}
              </div>
            </div>
          </div>

          {/* Right Topbar Elements */}
          <div className="flex items-center gap-4">
            {/* Search Placeholder / Shortcut */}
            <div className="hidden md:flex items-center gap-2 px-2.5 py-1 rounded-sm border border-white/[0.08] bg-[#071019] text-slate-400 text-xs">
              <Search size={12} className="text-slate-400" />
              <span className="text-[11px] font-mono">Search decisions & knowledge...</span>
            </div>

            {/* Live Status Indicator */}
            <HealthBadge />

            {/* Notification */}
            <button
              title="Notifications"
              className="p-1.5 rounded-sm hover:bg-[#0E1722] text-slate-400 hover:text-slate-200 transition-colors relative"
            >
              <Bell size={14} />
              <span className="w-1.5 h-1.5 rounded-full bg-cyan-400 absolute top-1 right-1" />
            </button>

            {/* User Dropdown */}
            <div className="relative" ref={userMenuRef}>
              <button
                onClick={() => setUserDropdownOpen(!userDropdownOpen)}
                className="flex items-center gap-2 p-1 rounded-sm hover:bg-[#0E1722] transition-colors"
              >
                <div className="w-6 h-6 rounded-sm bg-[#0E1722] border border-cyan-500/30 flex items-center justify-center text-[10px] font-semibold text-cyan-400">
                  {user?.first_name ? user.first_name.charAt(0).toUpperCase() : 'U'}
                </div>
                <span className="text-xs text-slate-300 font-medium hidden md:inline">
                  {user?.first_name || user?.email || 'Account'}
                </span>
              </button>

              {userDropdownOpen && (
                <div className="absolute right-0 mt-2 w-52 rounded-sm bg-[#0E1722] border border-white/[0.1] shadow-2xl py-1 z-50 text-xs">
                  <div className="px-3 py-2 border-b border-white/[0.06]">
                    <div className="font-semibold text-white">
                      {user?.first_name ? `${user.first_name} ${user.last_name || ''}` : 'Authenticated'}
                    </div>
                    <div className="text-[10px] text-slate-400 font-mono truncate">{user?.email}</div>
                  </div>
                  <Link
                    href="/profile"
                    onClick={() => setUserDropdownOpen(false)}
                    className="flex items-center gap-2 px-3 py-2 text-slate-300 hover:bg-[#142030] hover:text-white transition-colors"
                  >
                    <UserIcon size={13} />
                    <span>Profile</span>
                  </Link>
                  <Link
                    href="/settings"
                    onClick={() => setUserDropdownOpen(false)}
                    className="flex items-center gap-2 px-3 py-2 text-slate-300 hover:bg-[#142030] hover:text-white transition-colors"
                  >
                    <SettingsIcon size={13} />
                    <span>Settings</span>
                  </Link>
                  <div className="border-t border-white/[0.06] mt-1 pt-1">
                    <button
                      onClick={handleLogout}
                      className="w-full flex items-center gap-2 px-3 py-2 text-red-400 hover:bg-[#142030] transition-colors text-left"
                    >
                      <LogOut size={13} />
                      <span>Sign Out</span>
                    </button>
                  </div>
                </div>
              )}
            </div>
          </div>
        </header>

        {/* Workspace Body */}
        <main className="flex-1 p-4 sm:p-6 max-w-[1440px] w-full mx-auto">
          {children}
        </main>
      </div>
    </div>
  );
}
