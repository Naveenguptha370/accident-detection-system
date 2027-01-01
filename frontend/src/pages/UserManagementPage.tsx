import React, { useEffect, useState } from 'react';
import { api } from '../services/api';
import { User } from '../types';
import { ErrorBanner, LoadingState, StatusBadge } from '../components/UI';

export const UserManagementPage: React.FC = () => {
  const [users, setUsers] = useState<User[]>([]);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  const load = async () => {
    try {
      const { data } = await api.get<User[]>('/users');
      setUsers(data);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Administrator access required.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const toggleActive = async (u: User) => {
    await api.put(`/users/${u.id}`, { is_active: !u.is_active });
    await load();
  };

  if (loading) return <LoadingState />;
  if (error) return <ErrorBanner message={error} />;

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">User Management</h1>
      <div className="glass-card overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-slate-800 text-xs uppercase text-slate-400">
            <tr>
              <th className="px-5 py-3">Username</th>
              <th className="px-5 py-3">Email</th>
              <th className="px-5 py-3">Role</th>
              <th className="px-5 py-3">Status</th>
              <th className="px-5 py-3">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60">
            {users.map((u) => (
              <tr key={u.id}>
                <td className="px-5 py-3 font-medium">{u.username}</td>
                <td className="px-5 py-3 text-slate-400">{u.email}</td>
                <td className="px-5 py-3 text-xs">{u.role.replace(/_/g, ' ')}</td>
                <td className="px-5 py-3"><StatusBadge value={u.is_active ? 'online' : 'offline'} /></td>
                <td className="px-5 py-3">
                  <button onClick={() => toggleActive(u)} className="text-xs font-medium text-brand-400 hover:underline">
                    {u.is_active ? 'Deactivate' : 'Activate'}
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
