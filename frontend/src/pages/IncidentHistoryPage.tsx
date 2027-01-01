import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Search } from 'lucide-react';
import { api } from '../services/api';
import { Incident } from '../types';
import { LoadingState, StatusBadge } from '../components/UI';

export const IncidentHistoryPage: React.FC = () => {
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const params = new URLSearchParams();
    if (search) params.set('search', search);
    if (status) params.set('status', status);
    api.get<Incident[]>(`/incidents?${params.toString()}`).then((r) => {
      setIncidents(r.data);
      setLoading(false);
    });
  }, [search, status]);

  if (loading) return <LoadingState />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-2xl font-bold">Incident History</h1>
        <div className="flex gap-3">
          <div className="relative">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input placeholder="Search code or location..." value={search} onChange={(e) => setSearch(e.target.value)} className="rounded-lg border border-slate-700 bg-slate-900 py-2 pl-9 pr-3 text-sm" />
          </div>
          <select value={status} onChange={(e) => setStatus(e.target.value)} className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm">
            <option value="">All Statuses</option>
            <option value="PENDING_VERIFICATION">Pending</option>
            <option value="VERIFIED">Verified</option>
            <option value="RESPONDER_ASSIGNED">Assigned</option>
            <option value="IN_PROGRESS">In Progress</option>
            <option value="RESOLVED">Resolved</option>
            <option value="FALSE_POSITIVE">False Positive</option>
          </select>
        </div>
      </div>

      <div className="glass-card overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-slate-800 text-xs uppercase text-slate-400">
            <tr>
              <th className="px-5 py-3">Code</th>
              <th className="px-5 py-3">Location</th>
              <th className="px-5 py-3">Severity</th>
              <th className="px-5 py-3">Status</th>
              <th className="px-5 py-3">Detected At</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60">
            {incidents.map((inc) => (
              <tr key={inc.id} className="hover:bg-slate-800/30">
                <td className="px-5 py-3"><Link to={`/incidents/${inc.id}`} className="font-mono text-xs text-brand-400 hover:underline">{inc.incident_code}</Link></td>
                <td className="px-5 py-3">{inc.location_description}</td>
                <td className="px-5 py-3"><StatusBadge value={inc.severity} /></td>
                <td className="px-5 py-3"><StatusBadge value={inc.status} /></td>
                <td className="px-5 py-3 text-xs text-slate-400">{new Date(inc.detected_at).toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
