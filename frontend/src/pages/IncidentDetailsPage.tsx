import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, CheckCircle2, Download, Send, XCircle } from 'lucide-react';
import { api } from '../services/api';
import { Incident, ResponderItem } from '../types';
import { ErrorBanner, LoadingState, StatusBadge } from '../components/UI';

export const IncidentDetailsPage: React.FC = () => {
  const { id } = useParams();
  const [incident, setIncident] = useState<Incident | null>(null);
  const [responders, setResponders] = useState<ResponderItem[]>([]);
  const [selectedResponder, setSelectedResponder] = useState('');
  const [note, setNote] = useState('');
  const [error, setError] = useState('');

  const load = async () => {
    const [incRes, respRes] = await Promise.all([api.get<Incident>(`/incidents/${id}`), api.get<ResponderItem[]>('/responders')]);
    setIncident(incRes.data);
    setResponders(respRes.data);
    if (respRes.data[0]) setSelectedResponder(String(respRes.data[0].id));
  };

  useEffect(() => {
    void load();
  }, [id]);

  const act = async (path: string, body: any) => {
    setError('');
    try {
      await api.post(path, body);
      await load();
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Action failed.');
    }
  };

  const downloadReport = async () => {
    const res = await api.get(`/incidents/${id}/report`, { responseType: 'blob' });
    const url = URL.createObjectURL(res.data);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${incident?.incident_code || 'incident'}_report.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  if (!incident) return <LoadingState />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link to="/history" className="inline-flex items-center gap-2 text-sm text-slate-400 hover:text-white">
          <ArrowLeft className="h-4 w-4" /> Back to Incidents
        </Link>
        <button onClick={downloadReport} className="inline-flex items-center gap-2 rounded-lg border border-slate-700 px-3 py-1.5 text-xs font-medium hover:bg-slate-800">
          <Download className="h-3.5 w-3.5" /> Export JSON Report
        </button>
      </div>

      {error && <ErrorBanner message={error} />}

      <div className="glass-card p-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="font-mono text-xs text-slate-400">{incident.incident_code}</p>
            <h1 className="mt-1 text-2xl font-bold">{incident.location_description}</h1>
          </div>
          <div className="flex gap-2">
            <StatusBadge value={incident.severity} />
            <StatusBadge value={incident.status} />
          </div>
        </div>
        <p className="mt-4 text-sm text-slate-300">{incident.summary}</p>
        <div className="mt-5 grid gap-3 text-sm sm:grid-cols-4">
          <div className="rounded-lg bg-slate-800/50 p-3"><span className="text-xs text-slate-400">Detection Conf</span><p className="font-bold">{(incident.detection_confidence * 100).toFixed(1)}%</p></div>
          <div className="rounded-lg bg-slate-800/50 p-3"><span className="text-xs text-slate-400">Event Conf</span><p className="font-bold">{(incident.event_confidence * 100).toFixed(1)}%</p></div>
          <div className="rounded-lg bg-slate-800/50 p-3"><span className="text-xs text-slate-400">Evidence Frames</span><p className="font-bold">{incident.evidence_frame_count}</p></div>
          <div className="rounded-lg bg-slate-800/50 p-3"><span className="text-xs text-slate-400">Coordinates</span><p className="font-mono text-xs">{incident.latitude?.toFixed(4)}, {incident.longitude?.toFixed(4)}</p></div>
        </div>

        <div className="mt-6 flex flex-wrap gap-3 border-t border-slate-800 pt-5">
          <input placeholder="Verification / dispatch note..." value={note} onChange={(e) => setNote(e.target.value)} className="flex-1 rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm" />
          <button onClick={() => act(`/incidents/${incident.id}/verify`, { note: note || 'Verified after review.', notify_external: false })} className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-4 py-2 text-xs font-semibold text-white">
            <CheckCircle2 className="h-4 w-4" /> Verify Incident
          </button>
          <button onClick={() => act(`/incidents/${incident.id}/reject`, { reason: note || 'False positive.' })} className="inline-flex items-center gap-1.5 rounded-lg bg-slate-700 px-4 py-2 text-xs font-semibold text-white">
            <XCircle className="h-4 w-4" /> False Positive
          </button>
          <select value={selectedResponder} onChange={(e) => setSelectedResponder(e.target.value)} className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs">
            {responders.map((r) => <option key={r.id} value={r.id}>{r.unit_code} ({r.availability_status})</option>)}
          </select>
          <button onClick={() => act(`/incidents/${incident.id}/assign`, { responder_id: Number(selectedResponder), notes: note })} className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-4 py-2 text-xs font-semibold text-white">
            <Send className="h-4 w-4" /> Assign Responder
          </button>
        </div>
      </div>

      <div className="glass-card p-6">
        <h2 className="mb-4 text-sm font-semibold">Audit Timeline</h2>
        <div className="space-y-3">
          {incident.updates.map((u) => (
            <div key={u.id} className="rounded-lg border border-slate-800 bg-slate-900/50 p-3 text-sm">
              <div className="flex items-center justify-between text-xs text-slate-400">
                <span className="font-semibold uppercase">{u.update_type}</span>
                <span>{new Date(u.created_at).toLocaleString()}</span>
              </div>
              <p className="mt-1 text-slate-200">{u.note}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
