"use client";

import React from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "./AuthContext";
import { Loader2 } from "lucide-react";

interface ProtectedRouteProps {
  children: React.ReactNode;
  requireAdmin?: boolean;
}

/**
 * Frontend route guard. Redirects unauthenticated users to /login.
 * When requireAdmin is true, also checks for ADMIN role.
 *
 * Note: Backend authorization remains authoritative. This is a UX convenience
 * to prevent unauthenticated users from seeing a broken shell.
 */
export function ProtectedRoute({ children, requireAdmin = false }: ProtectedRouteProps) {
  const { user, loading } = useAuth();
  const router = useRouter();

  React.useEffect(() => {
    if (!loading && !user) {
      router.replace("/login");
    } else if (!loading && user && requireAdmin && user.role !== "ADMIN") {
      router.replace("/dashboard");
    }
  }, [loading, user, requireAdmin, router]);

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center" style={{ background: 'var(--ie-bg-base)' }}>
        <div className="flex flex-col items-center gap-3">
          <Loader2 size={24} className="animate-spin text-cyan-400" />
          <span className="text-xs text-slate-500">Verifying session…</span>
        </div>
      </div>
    );
  }

  if (!user) return null;
  if (requireAdmin && user.role !== "ADMIN") return null;

  return <>{children}</>;
}
