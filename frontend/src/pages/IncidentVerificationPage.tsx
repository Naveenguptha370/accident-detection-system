import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { CheckCircle2, XCircle } from 'lucide-react';
import { api } from '../services/api';
import { Incident } from '../types';
import { EmptyState, LoadingState, StatusBadge } from '../components/UI';

export const IncidentVerificationPage: React.FC = () => {
  const [items, setItems] = useState<Incident[]>([]);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    try {
      const { data } = await api.get<Incident[]>('/incidents?status=PENDING_VERIFICATION');
      setItems(data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const verify = async (id: number) => {
    await api.post(`/incidents/${id}/verify`, { note: 'Verified via queue.', notify_external: false });
    await load();
  };

  const reject = async (id: number) => {
    await api.post(`/incidents/${id}/reject`, { reason: 'Marked false positive via verification queue.' });
    await load();
  };

  if (loading) return <LoadingState />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Human Verification Queue</h1>
        <p className="text-sm text-slate-400">Suspected AI detections require explicit human review before responder dispatch.</p>
      </div>
      {items.length === 0 ? (
        <EmptyState title="Queue Clear" subtitle="All suspected accidents have been reviewed." />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {items.map((inc) => (
            <div key={inc.id} className="glass-card p-5 space-y-3">
              <div className="flex items-center justify-between">
                <Link to={`/incidents/${inc.id}`} className="font-mono text-sm font-semibold text-brand-400 hover:underline">{inc.incident_code}</Link>
                <StatusBadge value={inc.severity} />
              </div>
              <p className="text-sm font-medium">{inc.location_description}</p>
              <p className="text-xs text-slate-400">{inc.summary}</p>
              <p className="text-xs text-slate-500">Event conf: {(inc.event_confidence * 100).toFixed(0)}% &bull; Evidence frames: {inc.evidence_frame_count}</p>
              <div className="flex gap-3 pt-2">
                <button onClick={() => verify(inc.id)} className="flex flex-1 items-center justify-center gap-1.5 rounded-lg bg-emerald-600 py-2 text-xs font-semibold text-white">
                  <CheckCircle2 className="h-4 w-4" /> Confirm Accident
                </button>
                <button onClick={() => reject(inc.id)} className="flex flex-1 items-center justify-center gap-1.5 rounded-lg bg-slate-700 py-2 text-xs font-semibold text-white">
                  <XCircle className="h-4 w-4" /> False Positive
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
