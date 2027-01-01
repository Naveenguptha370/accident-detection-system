import React from 'react';
import { Link } from 'react-router-dom';
import { ShieldAlert } from 'lucide-react';

export const NotFoundPage: React.FC = () => (
  <div className="flex min-h-screen flex-col items-center justify-center bg-slate-950 p-6 text-center text-slate-100">
    <ShieldAlert className="h-12 w-12 text-red-500" />
    <h1 className="mt-4 text-5xl font-extrabold">404</h1>
    <p className="mt-2 text-slate-400">The requested command center view could not be found.</p>
    <Link to="/" className="mt-6 rounded-lg bg-brand-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-brand-500">
      Return Home
    </Link>
  </div>
);
