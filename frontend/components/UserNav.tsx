"use client";

/**
 * UserNav — Minimal user navigation component for standalone pages.
 */

import Link from "next/link";
import React from "react";
import { useAuth } from "@/components/AuthContext";

export function UserNav() {
  const { user, loading } = useAuth();

  if (loading) {
    return <span className="inline-block w-14 h-4 rounded-sm bg-white/[0.05] animate-pulse" />;
  }

  if (user) {
    return (
      <div className="flex items-center gap-2">
        <Link
          href="/dashboard"
          className="text-xs font-medium text-white px-3 py-1.5 rounded-sm bg-cyan-600 hover:bg-cyan-500 transition-colors"
        >
          Dashboard
        </Link>
      </div>
    );
  }

  return (
    <div className="flex items-center gap-2">
      <Link
        href="/login"
        className="text-xs text-slate-400 hover:text-white px-3 py-1.5 rounded-sm hover:bg-white/[0.04] transition-colors"
      >
        Sign In
      </Link>
      <Link
        href="/signup"
        className="text-xs font-medium text-white px-3 py-1.5 rounded-sm bg-cyan-600 hover:bg-cyan-500 transition-colors"
      >
        Register
      </Link>
    </div>
  );
}
