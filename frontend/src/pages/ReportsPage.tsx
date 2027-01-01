import React, { useEffect, useState } from 'react';
import { Download } from 'lucide-react';
import { api } from '../services/api';
import { Incident } from '../types';
import { LoadingState, StatusBadge } from '../components/UI';

export const ReportsPage: React.FC = () => {
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get<Incident[]>('/incidents').then((r) => {
      setIncidents(r.data);
      setLoading(false);
    });
  }, []);

  const exportCsv = () => {
    const header = 'incident_code,status,severity,event_confidence,latitude,longitude,location,detected_at\n';
    const rows = incidents
      .map((i) => `${i.incident_code},${i.status},${i.severity},${i.event_confidence},${i.latitude ?? ''},${i.longitude ?? ''},"${i.location_description.replace(/"/g, '""')}",${i.detected_at}`)
      .join('\n');
    const blob = new Blob([header + rows], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'sentinelroad_incidents_report.csv';
    a.click();
    URL.revokeObjectURL(url);
  };

  if (loading) return <LoadingState />;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Incident Reports</h1>
          <p className="text-sm text-slate-400">Export privacy-aware CSV and per-incident JSON audit packages.</p>
        </div>
        <button onClick={exportCsv} className="inline-flex items-center gap-2 rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white">
          <Download className="h-4 w-4" /> Export CSV
        </button>
      </div>
      <div className="glass-card overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-slate-800 text-xs uppercase text-slate-400">
            <tr>
              <th className="px-5 py-3">Incident</th>
              <th className="px-5 py-3">Status</th>
              <th className="px-5 py-3">Severity</th>
              <th className="px-5 py-3">Synthetic?</th>
              <th className="px-5 py-3">Timestamp</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60">
            {incidents.map((i) => (
              <tr key={i.id}>
                <td className="px-5 py-3 font-mono text-xs">{i.incident_code}</td>
                <td className="px-5 py-3"><StatusBadge value={i.status} /></td>
                <td className="px-5 py-3"><StatusBadge value={i.severity} /></td>
                <td className="px-5 py-3 text-xs">{i.is_synthetic_test ? 'Demo' : 'Live'}</td>
                <td className="px-5 py-3 text-xs text-slate-400">{new Date(i.detected_at).toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
