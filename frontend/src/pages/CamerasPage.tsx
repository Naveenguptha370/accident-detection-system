import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Plus, Trash2 } from 'lucide-react';
import { api } from '../services/api';
import { Camera } from '../types';
import { ErrorBanner, LoadingState, StatusBadge } from '../components/UI';

export const CamerasPage: React.FC = () => {
  const [cameras, setCameras] = useState<Camera[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({
    camera_code: '',
    name: '',
    stream_type: 'rtsp',
    stream_url: '',
    address: '',
    city: 'Hyderabad',
    latitude: 17.445,
    longitude: 78.375,
  });

  const load = async () => {
    try {
      const { data } = await api.get<Camera[]>('/cameras');
      setCameras(data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const createCamera = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    try {
      await api.post('/cameras', {
        camera_code: form.camera_code,
        name: form.name,
        stream_type: form.stream_type,
        stream_url: form.stream_url,
        location: {
          address: form.address,
          city: form.city,
          latitude: Number(form.latitude),
          longitude: Number(form.longitude),
          coordinate_source: 'fixed_config',
        },
      });
      setShowForm(false);
      setForm({ ...form, camera_code: '', name: '', stream_url: '', address: '' });
      await load();
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to register camera.');
    }
  };

  const removeCamera = async (id: number) => {
    setError('');
    try {
      await api.delete(`/cameras/${id}`);
      await load();
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Only administrators or operators can delete cameras.');
    }
  };

  if (loading) return <LoadingState />;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Camera Management</h1>
          <p className="text-sm text-slate-400">Configure authorized CCTV feeds with fixed GPS coordinates.</p>
        </div>
        <button onClick={() => setShowForm(!showForm)} className="flex items-center gap-2 rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white">
          <Plus className="h-4 w-4" /> Register Camera
        </button>
      </div>

      {error && <ErrorBanner message={error} />}

      {showForm && (
        <form onSubmit={createCamera} className="glass-card grid gap-4 p-5 md:grid-cols-3">
          <input required placeholder="Camera Code (e.g. CAM-010)" value={form.camera_code} onChange={(e) => setForm({ ...form, camera_code: e.target.value })} className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm" />
          <input required placeholder="Camera Name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm" />
          <select value={form.stream_type} onChange={(e) => setForm({ ...form, stream_type: e.target.value })} className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm">
            <option value="rtsp">RTSP</option>
            <option value="http">HTTP / HLS</option>
            <option value="file">File</option>
            <option value="mock">Mock Test</option>
          </select>
          <input placeholder="Stream URL (credentials encrypted)" value={form.stream_url} onChange={(e) => setForm({ ...form, stream_url: e.target.value })} className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm md:col-span-2" />
          <input placeholder="Address / Intersection" value={form.address} onChange={(e) => setForm({ ...form, address: e.target.value })} className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm" />
          <input type="number" step="0.0001" placeholder="Latitude" value={form.latitude} onChange={(e) => setForm({ ...form, latitude: Number(e.target.value) })} className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm" />
          <input type="number" step="0.0001" placeholder="Longitude" value={form.longitude} onChange={(e) => setForm({ ...form, longitude: Number(e.target.value) })} className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm" />
          <button type="submit" className="rounded-lg bg-emerald-600 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-500">Save Camera</button>
        </form>
      )}

      <div className="glass-card overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-slate-800 text-xs uppercase text-slate-400">
            <tr>
              <th className="px-5 py-3">Code</th>
              <th className="px-5 py-3">Name</th>
              <th className="px-5 py-3">Masked URL</th>
              <th className="px-5 py-3">Coordinates</th>
              <th className="px-5 py-3">Status</th>
              <th className="px-5 py-3">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60">
            {cameras.map((cam) => (
              <tr key={cam.id}>
                <td className="px-5 py-3 font-mono text-xs">{cam.camera_code}</td>
                <td className="px-5 py-3"><Link to={`/cameras/${cam.id}`} className="font-medium text-brand-400 hover:underline">{cam.name}</Link></td>
                <td className="px-5 py-3 text-xs text-slate-400">{cam.stream_url_masked || '—'}</td>
                <td className="px-5 py-3 text-xs">{cam.location ? `${cam.location.latitude.toFixed(4)}, ${cam.location.longitude.toFixed(4)}` : 'Unset'}</td>
                <td className="px-5 py-3"><StatusBadge value={cam.status} /></td>
                <td className="px-5 py-3">
                  <button onClick={() => removeCamera(cam.id)} className="text-red-400 hover:text-red-300" title="Delete camera">
                    <Trash2 className="h-4 w-4" />
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
