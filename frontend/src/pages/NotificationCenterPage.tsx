import React, { useEffect, useState } from 'react';
import { Bell, Check } from 'lucide-react';
import { api } from '../services/api';
import { AlertItem, NotificationItem } from '../types';
import { LoadingState, StatusBadge } from '../components/UI';

export const NotificationCenterPage: React.FC = () => {
  const [alerts, setAlerts] = useState<AlertItem[]>([]);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    try {
      const [a, n] = await Promise.all([api.get<AlertItem[]>('/alerts'), api.get<NotificationItem[]>('/notifications')]);
      setAlerts(a.data);
      setNotifications(n.data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const ack = async (id: number) => {
    await api.post(`/alerts/${id}/acknowledge`, { note: 'Acknowledged from notification center.' });
    await load();
  };

  const markRead = async (id: number) => {
    await api.post(`/notifications/${id}/read`);
    await load();
  };

  if (loading) return <LoadingState />;

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Alerts &amp; Notification Center</h1>
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="glass-card p-5 space-y-3">
          <h2 className="flex items-center gap-2 text-sm font-semibold"><Bell className="h-4 w-4 text-red-400" /> Emergency Alerts</h2>
          {alerts.map((a) => (
            <div key={a.id} className="rounded-lg border border-slate-800 bg-slate-900/50 p-4 text-sm">
              <div className="flex items-center justify-between">
                <span className="font-mono text-xs">{a.alert_code}</span>
                <StatusBadge value={a.status} />
              </div>
              <p className="mt-1 font-medium">{a.title}</p>
              <p className="mt-1 text-xs text-slate-400">{a.message}</p>
              {a.status === 'open' && (
                <button onClick={() => ack(a.id)} className="mt-3 inline-flex items-center gap-1 rounded bg-emerald-600 px-3 py-1 text-xs font-semibold text-white">
                  <Check className="h-3.5 w-3.5" /> Acknowledge
                </button>
              )}
            </div>
          ))}
        </div>

        <div className="glass-card p-5 space-y-3">
          <h2 className="text-sm font-semibold">Notification Log</h2>
          {notifications.map((n) => (
            <div key={n.id} className="flex items-start justify-between gap-3 rounded-lg border border-slate-800 bg-slate-900/50 p-4 text-sm">
              <div>
                <p className="font-medium">{n.subject}</p>
                <p className="text-xs text-slate-400">{n.channel.toUpperCase()} &bull; {n.status} &bull; {new Date(n.created_at).toLocaleString()}</p>
              </div>
              {!n.read_at && (
                <button onClick={() => markRead(n.id)} className="text-xs text-brand-400 hover:underline">Mark read</button>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
