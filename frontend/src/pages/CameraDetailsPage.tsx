import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, MapPin } from 'lucide-react';
import { api } from '../services/api';
import { Camera } from '../types';
import { LoadingState, StatusBadge } from '../components/UI';

export const CameraDetailsPage: React.FC = () => {
  const { id } = useParams();
  const [camera, setCamera] = useState<Camera | null>(null);

  useEffect(() => {
    api.get<Camera>(`/cameras/${id}`).then((res) => setCamera(res.data));
  }, [id]);

  if (!camera) return <LoadingState />;

  return (
    <div className="space-y-6">
      <Link to="/cameras" className="inline-flex items-center gap-2 text-sm text-slate-400 hover:text-white">
        <ArrowLeft className="h-4 w-4" /> Back to Cameras
      </Link>
      <div className="glass-card p-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="font-mono text-xs text-slate-400">{camera.camera_code}</p>
            <h1 className="mt-1 text-2xl font-bold">{camera.name}</h1>
          </div>
          <StatusBadge value={camera.status} />
        </div>
        <div className="mt-6 grid gap-4 md:grid-cols-2">
          <div className="rounded-lg bg-slate-800/50 p-4 text-sm">
            <p className="text-xs uppercase text-slate-400">Stream Source (Credentials Masked)</p>
            <p className="mt-1 font-mono text-xs break-all">{camera.stream_url_masked || 'Not configured'}</p>
            <p className="mt-3 text-xs text-slate-400">Type: {camera.stream_type} &bull; Resolution: {camera.resolution} &bull; Target FPS: {camera.fps_target}</p>
          </div>
          <div className="rounded-lg bg-slate-800/50 p-4 text-sm">
            <p className="flex items-center gap-1.5 text-xs uppercase text-slate-400"><MapPin className="h-3.5 w-3.5" /> Fixed Camera Location</p>
            <p className="mt-1">{camera.location?.intersection || camera.location?.address}</p>
            <p className="text-xs text-slate-400">{camera.location?.city}, {camera.location?.country}</p>
            <p className="mt-2 font-mono text-xs text-brand-400">
              {camera.location ? `${camera.location.latitude.toFixed(5)}, ${camera.location.longitude.toFixed(5)}` : 'No coordinates'} ({camera.location?.coordinate_source})
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};
