import React from "react";

export const ConfidenceBar: React.FC<{ value: number; label?: string }> = ({ value, label }) => {
  const pct = Math.min(100, Math.max(0, Math.round(value * 100)));
  const color = pct >= 80 ? "bg-red-500" : pct >= 60 ? "bg-amber-500" : "bg-emerald-500";
  return (
    <div className="space-y-1">
      {label && <div className="flex justify-between text-xs text-slate-400"><span>{label}</span><span>{pct}%</span></div>}
      <div className="h-2 w-full rounded-full bg-slate-800">
        <div className={`h-2 rounded-full ${color}`} style={{ width: `${pct}%` }} />
      </div>
    </div>
  );
};
