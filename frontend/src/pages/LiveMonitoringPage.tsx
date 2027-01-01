import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Play, Radio, Square, Upload } from 'lucide-react';
import { api } from '../services/api';
import { Camera } from '../types';
import { ErrorBanner, LoadingState, StatusBadge } from '../components/UI';

export const LiveMonitoringPage: React.FC = () => {
  const [cameras, setCameras] = useState<Camera[]>([]);
  const [loading, setLoading] = useState(true);
  const [file, setFile] = useState<File | null>(null);
  const [selectedCam, setSelectedCam] = useState<string>('');
  const [statusMsg, setStatusMsg] = useState('');
  const [error, setError] = useState('');

  const loadCameras = async () => {
    try {
      const { data } = await api.get<Camera[]>('/cameras');
      setCameras(data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadCameras();
  }, []);

  const toggleMonitor = async (cam: Camera) => {
    setError('');
    try {
      const endpoint = cam.is_monitoring ? '/video/stop-monitoring' : '/video/start-monitoring';
      await api.post(endpoint, { camera_id: cam.id });
      await loadCameras();
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Unable to change monitoring state.');
    }
  };

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;
    setError('');
    setStatusMsg('Uploading and analyzing video...');
    try {
      const formData = new FormData();
      formData.append('file', file);
      if (selectedCam) formData.append('camera_id', selectedCam);
      const { data: uploaded } = await api.post('/video/upload', formData);
      const { data: processed } = await api.post('/video/process', {
        video_source_id: uploaded.id,
        camera_id: selectedCam ? Number(selectedCam) : undefined,
      });
      setStatusMsg(`Processed ${uploaded.filename}: ${processed.classification} (conf=${(processed.event_confidence * 100).toFixed(0)}%, backend=${processed.backend_used})`);
      setFile(null);
    } catch (err: any) {
      setStatusMsg('');
      setError(err?.response?.data?.detail || 'Video upload or processing failed.');
    }
  };

  if (loading) return <LoadingState />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Live Monitoring &amp; Video Processing</h1>
        <p className="text-sm text-slate-400">RTSP credentials are encrypted server-side and masked before reaching the browser.</p>
      </div>

      {error && <ErrorBanner message={error} />}
      {statusMsg && <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-400">{statusMsg}</div>}

      <form onSubmit={handleUpload} className="glass-card flex flex-wrap items-center gap-4 p-5">
        <Upload className="h-5 w-5 text-brand-500" />
        <input
          type="file"
          accept=".mp4,.avi,.mov,.mkv,.webm"
          onChange={(e) => setFile(e.target.files?.[0] || null)}
          className="text-sm text-slate-300"
        />
        <select
          value={selectedCam}
          onChange={(e) => setSelectedCam(e.target.value)}
          className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm"
        >
          <option value="">No linked camera</option>
          {cameras.map((c) => (
            <option key={c.id} value={c.id}>{c.camera_code} — {c.name}</option>
          ))}
        </select>
        <button type="submit" disabled={!file} className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-500 disabled:opacity-50">
          Upload &amp; Process
        </button>
      </form>

      <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">
        {cameras.map((cam) => (
          <div key={cam.id} className="glass-card overflow-hidden">
            <div className="relative flex h-40 items-center justify-center bg-slate-900">
              <Radio className={`h-10 w-10 ${cam.is_monitoring ? 'animate-pulse text-red-500' : 'text-slate-600'}`} />
              <span className="absolute left-3 top-3 rounded bg-slate-950/80 px-2 py-0.5 text-xs font-mono text-slate-300">{cam.camera_code}</span>
              <div className="absolute right-3 top-3"><StatusBadge value={cam.status} /></div>
              <span className="absolute bottom-2 left-3 text-[11px] text-slate-500">{cam.resolution} &bull; {cam.fps_target} FPS</span>
            </div>
            <div className="p-4">
              <Link to={`/cameras/${cam.id}`} className="font-semibold hover:text-brand-400">{cam.name}</Link>
              <p className="mt-1 truncate text-xs text-slate-400">{cam.stream_url_masked || 'Stream URL hidden'}</p>
              <p className="mt-1 text-xs text-slate-500">{cam.location?.intersection || cam.location?.address || 'Unconfigured location'}</p>
              <button
                onClick={() => toggleMonitor(cam)}
                className={`mt-4 flex w-full items-center justify-center gap-2 rounded-lg py-2 text-xs font-semibold ${
                  cam.is_monitoring ? 'bg-red-600/20 text-red-400 hover:bg-red-600/30' : 'bg-brand-600 text-white hover:bg-brand-500'
                }`}
              >
                {cam.is_monitoring ? <><Square className="h-3.5 w-3.5" /> Stop Monitoring</> : <><Play className="h-3.5 w-3.5" /> Start Monitoring</>}
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
