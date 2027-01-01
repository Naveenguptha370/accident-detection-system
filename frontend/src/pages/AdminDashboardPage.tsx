import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Activity, AlertTriangle, Bell, Camera, CheckCircle2, ShieldAlert, XCircle } from 'lucide-react';
import { Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { api } from '../services/api';
import { useWebSocket } from '../hooks/useWebSocket';
import { LoadingState, StatCard, StatusBadge } from '../components/UI';

const COLORS = ['#10b981', '#f59e0b', '#f97316', '#ef4444'];

export const AdminDashboardPage: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [analytics, setAnalytics] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  const fetchAll = async () => {
    try {
      const [dashRes, anaRes] = await Promise.all([api.get('/dashboard/admin'), api.get('/dashboard/analytics')]);
      setData(dashRes.data);
      setAnalytics(anaRes.data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void fetchAll();
  }, []);

  useWebSocket('incidents', () => {
    void fetchAll();
  });

  if (loading || !data) return <LoadingState />;
  const t = data.totals;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Command Center Overview</h1>
          <p className="text-sm text-slate-400">Real-time cameras, temporal accident events, and response status.</p>
        </div>
        <Link to="/detection" className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-500">
          Run Temporal Analysis
        </Link>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label="Total Cameras" value={t.total_cameras} icon={<Camera className="h-5 w-5" />} hint={`${t.active_cameras} active / ${t.offline_cameras} offline`} />
        <StatCard label="Suspected Accidents" value={t.suspected_accidents} icon={<AlertTriangle className="h-5 w-5" />} accent="text-amber-400" hint="Awaiting human review" />
        <StatCard label="Verified Accidents" value={t.verified_accidents} icon={<ShieldAlert className="h-5 w-5" />} accent="text-red-400" hint={`${t.false_positives} false positives`} />
        <StatCard label="Pending Alerts" value={t.pending_alerts} icon={<Bell className="h-5 w-5" />} accent="text-orange-400" hint={`${t.resolved_incidents} resolved total`} />
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="glass-card p-5 lg:col-span-2">
          <h2 className="mb-4 flex items-center gap-2 text-sm font-semibold">
            <Activity className="h-4 w-4 text-brand-500" /> Daily Incident Trend (7 Days)
          </h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analytics?.daily_trends || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                <XAxis dataKey="date" stroke="#94a3b8" fontSize={12} />
                <YAxis stroke="#94a3b8" fontSize={12} allowDecimals={false} />
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155' }} />
                <Bar dataKey="incidents" fill="#3b82f6" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="glass-card p-5">
          <h2 className="mb-4 text-sm font-semibold">Severity Distribution</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={analytics?.severity_distribution || []} dataKey="count" nameKey="severity" innerRadius={48} outerRadius={80} label>
                  {(analytics?.severity_distribution || []).map((_: any, idx: number) => (
                    <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155' }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="glass-card overflow-hidden">
        <div className="flex items-center justify-between border-b border-slate-800 px-5 py-4">
          <h2 className="text-sm font-semibold">Recent Incidents</h2>
          <Link to="/history" className="text-xs font-medium text-brand-500 hover:underline">View All</Link>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-800 text-xs uppercase text-slate-400">
              <tr>
                <th className="px-5 py-3">Incident</th>
                <th className="px-5 py-3">Location</th>
                <th className="px-5 py-3">Severity</th>
                <th className="px-5 py-3">Status</th>
                <th className="px-5 py-3">Event Conf</th>
                <th className="px-5 py-3">Source</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {data.recent_incidents.map((inc: any) => (
                <tr key={inc.id} className="hover:bg-slate-800/30">
                  <td className="px-5 py-3 font-medium">
                    <Link to={`/incidents/${inc.id}`} className="text-brand-400 hover:underline">{inc.incident_code}</Link>
                  </td>
                  <td className="px-5 py-3 text-slate-300">{inc.location_description}</td>
                  <td className="px-5 py-3"><StatusBadge value={inc.severity} /></td>
                  <td className="px-5 py-3"><StatusBadge value={inc.status} /></td>
                  <td className="px-5 py-3">{(inc.event_confidence * 100).toFixed(0)}%</td>
                  <td className="px-5 py-3 text-xs text-slate-400">
                    {inc.is_synthetic_test ? (
                      <span className="inline-flex items-center gap-1 text-amber-400"><XCircle className="h-3.5 w-3.5" />Demo</span>
                    ) : (
                      <span className="inline-flex items-center gap-1 text-emerald-400"><CheckCircle2 className="h-3.5 w-3.5" />Live</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
