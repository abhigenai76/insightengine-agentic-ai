"use client";

import { useEffect, useState } from "react";
import { Activity } from "lucide-react";

type HealthStatus = "loading" | "connected" | "unavailable";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export function HealthBadge() {
  const [state, setStatus] = useState<HealthStatus>("loading");

  useEffect(() => {
    let cancelled = false;
    async function checkHealth() {
      try {
        const res = await fetch(`${API_BASE}/api/health`, {
          method: "GET",
          headers: { Accept: "application/json" },
          signal: AbortSignal.timeout(5000),
          cache: "no-store",
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        if (!cancelled) {
          setStatus(data.status === "ok" ? "connected" : "unavailable");
        }
      } catch {
        if (!cancelled) setStatus("unavailable");
      }
    }
    checkHealth();
    return () => { cancelled = true; };
  }, []);

  if (state === "loading") {
    return (
      <span
        id="backend-health-badge"
        aria-label="Checking backend connectivity"
        className="inline-flex items-center gap-1.5 px-2 py-1 rounded text-[11px] text-slate-500"
      >
        <span className="ie-shimmer inline-block w-10 h-2" />
      </span>
    );
  }

  if (state === "connected") {
    return (
      <span
        id="backend-health-badge"
        aria-label="Backend connected"
        className="inline-flex items-center gap-1.5 px-2 py-1 rounded text-[11px] font-medium"
        style={{ background: 'var(--ie-success-muted)', color: '#34d399' }}
        title="Backend API connected"
      >
        <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 ie-pulse" />
        API
      </span>
    );
  }

  return (
    <span
      id="backend-health-badge"
      aria-label="Backend unavailable"
      className="inline-flex items-center gap-1.5 px-2 py-1 rounded text-[11px] font-medium"
      style={{ background: 'var(--ie-danger-muted)', color: '#f87171' }}
      title="Backend API unavailable"
    >
      <span className="w-1.5 h-1.5 rounded-full bg-red-400" />
      API
    </span>
  );
}
