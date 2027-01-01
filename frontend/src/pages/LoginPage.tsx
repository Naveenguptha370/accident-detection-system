import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ShieldAlert } from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';
import { ErrorBanner } from '../components/UI';

export const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [identifier, setIdentifier] = useState('admin@sentinelroad.ai');
  const [password, setPassword] = useState('Admin@1234');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      await login(identifier, password);
      navigate('/dashboard');
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Login failed. Check credentials and backend status.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-950 p-6 text-slate-100">
      <div className="glass-card w-full max-w-md p-8">
        <div className="flex items-center gap-2.5 text-xl font-bold">
          <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-red-600">
            <ShieldAlert className="h-5 w-5 text-white" />
          </span>
          Sign in to SentinelRoad AI
        </div>
        <p className="mt-2 text-sm text-slate-400">Authorized operators, police, and responders only.</p>

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          {error && <ErrorBanner message={error} />}
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-400">Email or Username</label>
            <input
              type="text"
              required
              value={identifier}
              onChange={(e) => setIdentifier(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3.5 py-2.5 text-sm outline-none focus:border-brand-500"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-400">Password</label>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3.5 py-2.5 text-sm outline-none focus:border-brand-500"
            />
          </div>
          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-lg bg-brand-600 py-2.5 text-sm font-semibold text-white hover:bg-brand-500 disabled:opacity-60"
          >
            {submitting ? 'Authenticating...' : 'Sign In'}
          </button>
        </form>

        <div className="mt-5 rounded-lg bg-slate-800/60 p-3 text-xs text-slate-400">
          Demo seed accounts: <code>admin</code> / <code>Admin@1234</code>, <code>operator</code> / <code>Operator@1234</code>, <code>responder1</code> / <code>Responder@1234</code>
        </div>
        <p className="mt-4 text-center text-xs text-slate-400">
          No account? <Link to="/register" className="text-brand-500 hover:underline">Register here</Link>
        </p>
      </div>
    </div>
  );
};
