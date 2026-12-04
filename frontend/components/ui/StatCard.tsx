import React from "react";

interface StatCardProps {
  label?: string;
  title?: string;
  value: string | number;
  icon?: React.ReactNode;
  subtitle?: string;
  sublabel?: string;
  provenance?: string;
  loading?: boolean;
}

export function StatCard({
  label,
  title,
  value,
  icon,
  sublabel,
  subtitle,
  provenance,
  loading = false,
}: StatCardProps) {
  const displayLabel = title || label || "Metric";
  const displaySublabel = subtitle || sublabel;

  return (
    <div className="p-4 border border-white/[0.08] bg-[#0A111A] rounded-sm flex flex-col justify-between">
      <div>
        <div className="flex items-center justify-between gap-2 mb-2">
          <span className="text-[10px] font-mono text-slate-400 uppercase tracking-widest">
            {displayLabel}
          </span>
          {icon && (
            <span className="text-slate-400 flex-shrink-0">{icon}</span>
          )}
        </div>
        {loading ? (
          <div className="h-6 w-20 rounded-sm bg-white/[0.05] animate-pulse my-0.5" />
        ) : (
          <div className="text-xl font-bold text-white tracking-tight font-mono">
            {typeof value === 'number' ? value.toLocaleString() : value}
          </div>
        )}
      </div>
      {(displaySublabel || provenance) && (
        <div className="mt-2.5 pt-2 flex items-center justify-between gap-2 border-t border-white/[0.06]">
          {displaySublabel && (
            <span className="text-[11px] text-slate-400 truncate">{displaySublabel}</span>
          )}
          {provenance && (
            <span className="text-[10px] font-mono px-1.5 py-0.5 rounded-sm bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 flex-shrink-0">
              {provenance}
            </span>
          )}
        </div>
      )}
    </div>
  );
}
