import React from "react";
import { Info } from "lucide-react";

interface PendingBannerProps {
  title: string;
  description?: string;
  phase?: string;
}

export function PendingBanner({ title, description, phase }: PendingBannerProps) {
  return (
    <div
      className="flex items-start gap-2.5 px-3 py-2.5 rounded-md text-xs"
      style={{
        background: 'var(--ie-warning-muted)',
        borderLeft: '3px solid var(--ie-warning)',
      }}
    >
      <Info size={14} className="text-amber-500 flex-shrink-0 mt-0.5" />
      <div className="min-w-0">
        <div className="flex items-center gap-2 flex-wrap">
          <span className="font-medium text-slate-200">{title}</span>
          {phase && (
            <span className="text-[9px] uppercase font-semibold tracking-wider px-1.5 py-0.5 rounded bg-amber-500/15 text-amber-400 border border-amber-500/20">
              {phase}
            </span>
          )}
        </div>
        {description && (
          <p className="text-[11px] text-slate-400 mt-0.5 leading-relaxed">{description}</p>
        )}
      </div>
    </div>
  );
}
