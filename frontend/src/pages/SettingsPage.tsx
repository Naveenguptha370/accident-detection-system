import React, { useEffect, useState } from 'react';
import { api } from '../services/api';
import { LoadingState } from '../components/UI';

export const SettingsPage: React.FC = () => {
  const [settings, setSettings] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get('/settings').then((r) => {
      setSettings(r.data);
      setLoading(false);
    });
  }, []);

  if (loading) return <LoadingState />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">System Settings &amp; Policies</h1>
        <p className="text-sm text-slate-400">Detection thresholds, retention policies, and safety guardrails.</p>
      </div>
      <div className="glass-card divide-y divide-slate-800">
        {settings.map((s) => (
          <div key={s.key} className="flex flex-wrap items-center justify-between gap-4 p-5">
            <div>
              <p className="font-mono text-sm font-semibold">{s.key}</p>
              <p className="text-xs text-slate-400">{s.description}</p>
            </div>
            <span className="rounded-lg bg-slate-800 px-3 py-1 font-mono text-xs text-brand-400">
              {String(s.value)}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
};
