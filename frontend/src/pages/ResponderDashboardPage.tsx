import React, { useEffect, useState } from 'react';
import { api } from '../services/api';
import { EmptyState, ErrorBanner, LoadingState, StatusBadge } from '../components/UI';

export const ResponderDashboardPage: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  const load = async () => {
    try {
      const res = await api.get('/dashboard/responder');
      setData(res.data);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Responder access required.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const updateAssignment = async (assignmentId: number, status: string) => {
    await api.post(`/responders/assignments/${assignmentId}/action`, {
      status,
      note: `Updated by unit to ${status}`,
      resolution_report: status === 'completed' ? 'Scene secured and cleared.' : undefined,
    });
    await load();
  };

  if (loading) return <LoadingState />;
  if (error) return <ErrorBanner message={error} />;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Emergency Responder Desk</h1>
          <p className="text-sm text-slate-400">Unit: {data.unit_code} &bull; Privacy-preserving dispatch view</p>
        </div>
        <StatusBadge value={data.availability_status} />
      </div>

      {data.assignments.length === 0 ? (
        <EmptyState title="No Active Assignments" subtitle="Dispatched incidents assigned to your unit will appear here." />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {data.assignments.map((a: any) => (
            <div key={a.assignment_id} className="glass-card space-y-3 p-5">
              <div className="flex items-center justify-between">
                <span className="font-mono text-sm font-semibold">{a.incident_code}</span>
                <StatusBadge value={a.assignment_status} />
              </div>
              <p className="font-medium">{a.location_description}</p>
              <p className="text-xs text-slate-400">{a.summary}</p>
              <p className="font-mono text-xs text-brand-400">
                GPS: {a.latitude?.toFixed(4)}, {a.longitude?.toFixed(4)}
              </p>
              <div className="flex flex-wrap gap-2 pt-2">
                <button onClick={() => updateAssignment(a.assignment_id, 'accepted')} className="rounded-lg bg-brand-600 px-3 py-1.5 text-xs font-semibold text-white">Accept</button>
                <button onClick={() => updateAssignment(a.assignment_id, 'arrived')} className="rounded-lg bg-amber-600 px-3 py-1.5 text-xs font-semibold text-white">Record Arrival</button>
                <button onClick={() => updateAssignment(a.assignment_id, 'completed')} className="rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white">Submit Resolution</button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
