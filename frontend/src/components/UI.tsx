import React from 'react';

const STATUS_STYLES: Record<string, string> = {
  DETECTED: 'bg-sky-500/15 text-sky-400 border-sky-500/30',
  PENDING_VERIFICATION: 'bg-amber-500/15 text-amber-400 border-amber-500/30',
  VERIFIED: 'bg-red-500/15 text-red-400 border-red-500/30',
  RESPONDER_ASSIGNED: 'bg-indigo-500/15 text-indigo-400 border-indigo-500/30',
  IN_PROGRESS: 'bg-purple-500/15 text-purple-400 border-purple-500/30',
  RESOLVED: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30',
  FALSE_POSITIVE: 'bg-slate-500/15 text-slate-400 border-slate-500/30',
  online: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30',
  monitoring: 'bg-blue-500/15 text-blue-400 border-blue-500/30',
  degraded: 'bg-amber-500/15 text-amber-400 border-amber-500/30',
  offline: 'bg-slate-500/15 text-slate-400 border-slate-500/30',
  error: 'bg-red-500/15 text-red-400 border-red-500/30',
  critical: 'bg-red-600/20 text-red-300 border-red-500/40',
  high: 'bg-orange-500/15 text-orange-400 border-orange-500/30',
  medium: 'bg-amber-500/15 text-amber-400 border-amber-500/30',
  low: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30',
  open: 'bg-red-500/15 text-red-400 border-red-500/30',
  acknowledged: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30',
  escalated: 'bg-orange-500/20 text-orange-300 border-orange-500/40',
};

export const StatusBadge: React.FC<{ value: string }> = ({ value }) => {
  const style = STATUS_STYLES[value] || 'bg-slate-500/15 text-slate-300 border-slate-500/30';
  return (
    <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium ${style}`}>
      {value.replace(/_/g, ' ')}
    </span>
  );
};

export const StatCard: React.FC<{
  label: string;
  value: string | number;
  icon: React.ReactNode;
  accent?: string;
  hint?: string;
}> = ({ label, value, icon, accent = 'text-brand-500', hint }) => (
  <div className="glass-card p-5 transition hover:border-brand-500/40">
    <div className="flex items-start justify-between">
      <div>
        <p className="text-xs font-medium uppercase tracking-wider text-slate-500 dark:text-slate-400">{label}</p>
        <p className="mt-2 text-2xl font-bold text-slate-900 dark:text-white">{value}</p>
        {hint && <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">{hint}</p>}
      </div>
      <div className={`rounded-lg bg-slate-100 p-2.5 dark:bg-slate-800 ${accent}`}>{icon}</div>
    </div>
  </div>
);

export const LoadingState: React.FC<{ label?: string }> = ({ label = 'Loading telemetry...' }) => (
  <div className="flex items-center justify-center gap-3 py-14 text-sm text-slate-400">
    <span className="h-4 w-4 animate-spin rounded-full border-2 border-brand-500 border-t-transparent" />
    <span>{label}</span>
  </div>
);

export const EmptyState: React.FC<{ title: string; subtitle: string; action?: React.ReactNode }> = ({
  title,
  subtitle,
  action,
}) => (
  <div className="glass-card flex flex-col items-center justify-center px-6 py-12 text-center">
    <h3 className="text-base font-semibold text-slate-900 dark:text-white">{title}</h3>
    <p className="mt-1 max-w-md text-sm text-slate-500 dark:text-slate-400">{subtitle}</p>
    {action && <div className="mt-4">{action}</div>}
  </div>
);

export const ErrorBanner: React.FC<{ message: string }> = ({ message }) => (
  <div className="rounded-lg border border-red-500/40 bg-red-500/10 px-4 py-3 text-sm text-red-400">
    {message}
  </div>
);
