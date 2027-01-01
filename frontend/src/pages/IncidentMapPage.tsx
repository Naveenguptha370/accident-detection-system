import React, { useEffect, useState } from 'react';
import { api } from '../services/api';
import { Camera, Incident } from '../types';
import { LeafletIncidentMap } from '../components/LeafletIncidentMap';
import { LoadingState, StatusBadge } from '../components/UI';

export const IncidentMapPage: React.FC = () => {
  const [cameras, setCameras] = useState<Camera[]>([]);
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [statusFilter, setStatusFilter] = useState('');
  const [severityFilter, setSeverityFilter] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([api.get<Camera[]>('/cameras'), api.get<Incident[]>('/incidents')])
      .then(([c, i]) => {
        setCameras(c.data);
        setIncidents(i.data);
      })
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingState />;

  const filtered = incidents.filter((inc) => {
    if (statusFilter && inc.status !== statusFilter) return false;
    if (severityFilter && inc.severity !== severityFilter) return false;
    return true;
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Interactive GPS Incident Map</h1>
          <p className="text-sm text-slate-400">Uses fixed configured CCTV camera coordinates (never fabricated from video pixels).</p>
        </div>
        <div className="flex gap-3">
          <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm">
            <option value="">All Statuses</option>
            <option value="PENDING_VERIFICATION">Pending Verification</option>
            <option value="VERIFIED">Verified</option>
            <option value="RESPONDER_ASSIGNED">Responder Assigned</option>
            <option value="IN_PROGRESS">In Progress</option>
            <option value="RESOLVED">Resolved</option>
            <option value="FALSE_POSITIVE">False Positive</option>
          </select>
          <select value={severityFilter} onChange={(e) => setSeverityFilter(e.target.value)} className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm">
            <option value="">All Severities</option>
            <option value="critical">Critical</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
          </select>
        </div>
      </div>

      <LeafletIncidentMap cameras={cameras} incidents={filtered} height="520px" />

      <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
        {filtered.slice(0, 8).map((inc) => (
          <div key={inc.id} className="glass-card p-4 text-sm">
            <div className="flex items-center justify-between">
              <span className="font-mono text-xs font-semibold">{inc.incident_code}</span>
              <StatusBadge value={inc.severity} />
            </div>
            <p className="mt-1 truncate text-slate-300">{inc.location_description}</p>
            <p className="mt-1 font-mono text-[11px] text-slate-500">
              {inc.latitude?.toFixed(4)}, {inc.longitude?.toFixed(4)}
            </p>
          </div>
        ))}
      </div>
    </div>
  );
};
