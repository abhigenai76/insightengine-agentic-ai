import React from "react";

interface StatusBadgeProps {
  status: string;
  label?: string;
  size?: "sm" | "md";
}

export function StatusBadge({ status, label, size = "sm" }: StatusBadgeProps) {
  const norm = status.toUpperCase().trim();

  let bg = "bg-[#0E1722]";
  let text = "text-slate-400";
  let border = "border-white/[0.08]";

  if (["COMPLETED", "VERIFIED", "LIVE", "REAL_PUBLIC_DATA", "OPERATIONAL", "CONNECTED", "AUTHORIZED", "ACTIVE"].includes(norm)) {
    bg = "bg-emerald-500/10"; text = "text-emerald-400"; border = "border-emerald-500/25";
  } else if (["PENDING", "QUEUED", "DRAFT", "STANDBY", "NOT_CONNECTED"].includes(norm)) {
    bg = "bg-amber-500/10"; text = "text-amber-400"; border = "border-amber-500/25";
  } else if (["IN_PROGRESS", "RUNNING"].includes(norm)) {
    bg = "bg-cyan-500/10"; text = "text-cyan-400"; border = "border-cyan-500/25";
  } else if (["FAILED", "DEGRADED", "UNAVAILABLE", "ARCHIVED"].includes(norm)) {
    bg = "bg-red-500/10"; text = "text-red-400"; border = "border-red-500/25";
  } else if (norm === "ADMIN") {
    bg = "bg-cyan-500/10"; text = "text-cyan-300"; border = "border-cyan-500/25";
  }

  const sizeClass = size === "sm" ? "text-[10px] px-1.5 py-0.5" : "text-xs px-2 py-0.5";

  return (
    <span className={`inline-flex items-center gap-1 font-mono tracking-wide rounded-sm border ${sizeClass} ${bg} ${text} ${border}`}>
      <span className="w-1 h-1 rounded-full bg-current opacity-80" />
      {label || status}
    </span>
  );
}
