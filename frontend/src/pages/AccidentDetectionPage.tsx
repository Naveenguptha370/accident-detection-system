import React, { useEffect, useState } from 'react';
import { Activity, Play } from 'lucide-react';
import { Line, LineChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { api } from '../services/api';
import { Camera } from '../types';
import { StatusBadge } from '../components/UI';

const DEMO_COLLISION_SEQUENCE = Array.from({ length: 10 }, (_, f) =>
  f < 4
    ? [
        { track_id: 1, vehicle_class: 'car', confidence: 0.93, bbox: [100 + f * 24, 150, 180 + f * 24, 200] },
        { track_id: 2, vehicle_class: 'car', confidence: 0.91, bbox: [280 - f * 22, 152, 360 - f * 22, 202] },
      ]
    : [
        { track_id: 1, vehicle_class: 'car', confidence: 0.93, bbox: [196, 150, 276, 200] },
        { track_id: 2, vehicle_class: 'car', confidence: 0.91, bbox: [212, 153, 292, 203] },
      ],
);

const DEMO_NORMAL_SEQUENCE = Array.from({ length: 8 }, (_, f) => [
  { track_id: 1, vehicle_class: 'car', confidence: 0.9, bbox: [40 + f * 22, 100, 120 + f * 22, 150] },
  { track_id: 2, vehicle_class: 'bus', confidence: 0.88, bbox: [280 + f * 18, 220, 400 + f * 18, 290] },
]);

export const AccidentDetectionPage: React.FC = () => {
  const [cameras, setCameras] = useState<Camera[]>([]);
  const [cameraId, setCameraId] = useState<string>('');
  const [result, setResult] = useState<any>(null);
  const [running, setRunning] = useState(false);

  useEffect(() => {
    api.get<Camera[]>('/cameras').then((r) => {
      setCameras(r.data);
      if (r.data[0]) setCameraId(String(r.data[0].id));
    });
  }, []);

  const runScenario = async (frames: any[]) => {
    setRunning(true);
    try {
      const { data } = await api.post('/detection/analyze', {
        camera_id: cameraId ? Number(cameraId) : undefined,
        fps: 10,
        is_synthetic_test: true,
        frames,
      });
      setResult(data);
    } finally {
      setRunning(false);
    }
  };

  const chartData = (result?.details?.frame_scores || []).map((score: number, idx: number) => ({
    frame: `F${idx}`,
    score: Number((score * 100).toFixed(1)),
  }));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">7-Stage Temporal Accident Engine</h1>
        <p className="text-sm text-slate-400">
          Evaluates multi-frame overlap, proximity, sudden deceleration, and trajectory shifts. Test sequences are explicitly tagged synthetic.
        </p>
      </div>

      <div className="glass-card flex flex-wrap items-center gap-4 p-5">
        <select value={cameraId} onChange={(e) => setCameraId(e.target.value)} className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm">
          {cameras.map((c) => <option key={c.id} value={c.id}>{c.camera_code} — {c.name}</option>)}
        </select>
        <button disabled={running} onClick={() => runScenario(DEMO_COLLISION_SEQUENCE)} className="flex items-center gap-2 rounded-lg bg-red-600 px-4 py-2 text-sm font-semibold text-white hover:bg-red-500 disabled:opacity-50">
          <Play className="h-4 w-4" /> Test Synthetic Collision
        </button>
        <button disabled={running} onClick={() => runScenario(DEMO_NORMAL_SEQUENCE)} className="flex items-center gap-2 rounded-lg bg-emerald-600 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-500 disabled:opacity-50">
          <Activity className="h-4 w-4" /> Test Normal Traffic
        </button>
      </div>

      {result && (
        <div className="grid gap-6 lg:grid-cols-2">
          <div className="glass-card space-y-3 p-6">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-semibold">Analysis Outcome</h2>
              <StatusBadge value={result.classification} />
            </div>
            <p className="text-sm text-slate-300">{result.summary}</p>
            <div className="grid grid-cols-2 gap-3 text-sm">
              <div className="rounded-lg bg-slate-800/60 p-3"><span className="text-xs text-slate-400">Event Confidence</span><p className="text-lg font-bold">{(result.event_confidence * 100).toFixed(1)}%</p></div>
              <div className="rounded-lg bg-slate-800/60 p-3"><span className="text-xs text-slate-400">Evidence Frames</span><p className="text-lg font-bold">{result.evidence_frame_count} / {result.frames_analyzed}</p></div>
              <div className="rounded-lg bg-slate-800/60 p-3"><span className="text-xs text-slate-400">Active Backend</span><p className="font-mono text-xs">{result.backend_used}</p></div>
              <div className="rounded-lg bg-slate-800/60 p-3"><span className="text-xs text-slate-400">Incident Generated</span><p className="font-mono text-xs">{result.incident_code || 'None (below threshold)'}</p></div>
            </div>
          </div>

          <div className="glass-card p-6">
            <h2 className="mb-4 text-sm font-semibold">Per-Frame Collision Evidence Score (%)</h2>
            <div className="h-60">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                  <XAxis dataKey="frame" stroke="#94a3b8" fontSize={12} />
                  <YAxis domain={[0, 100]} stroke="#94a3b8" fontSize={12} />
                  <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155' }} />
                  <Line type="monotone" dataKey="score" stroke="#ef4444" strokeWidth={2.5} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
