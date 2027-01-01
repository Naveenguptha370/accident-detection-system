import React from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import { Activity, Bell, Camera, CheckCircle2, MapPin, ShieldAlert } from 'lucide-react';

export const LandingPage: React.FC = () => (
  <div className="min-h-screen bg-slate-950 text-slate-100">
    <header className="mx-auto flex max-w-7xl items-center justify-between px-6 py-5">
      <div className="flex items-center gap-2.5 text-lg font-bold">
        <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-red-600">
          <ShieldAlert className="h-5 w-5 text-white" />
        </span>
        SentinelRoad AI
      </div>
      <div className="flex items-center gap-3">
        <Link to="/login" className="rounded-lg px-4 py-2 text-sm font-medium text-slate-300 hover:text-white">
          Sign In
        </Link>
        <Link to="/register" className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-500">
          Get Started
        </Link>
      </div>
    </header>

    <section className="mx-auto max-w-7xl px-6 py-20 text-center">
      <motion.div initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.45 }}>
        <span className="inline-block rounded-full border border-blue-500/30 bg-blue-500/10 px-4 py-1 text-xs font-semibold text-blue-400">
          Multi-Stage Temporal Computer Vision &bull; Human-in-the-Loop Dispatch
        </span>
        <h1 className="mx-auto mt-6 max-w-4xl text-4xl font-extrabold tracking-tight sm:text-6xl">
          Real-Time Road Accident Detection &amp; Emergency Response Platform
        </h1>
        <p className="mx-auto mt-6 max-w-2xl text-lg text-slate-400">
          Monitor authorized CCTV streams, track vehicle trajectories with YOLO &amp; OpenCV, score multi-frame
          collision evidence, and route verified alerts with GPS coordinates to responders.
        </p>
        <div className="mt-9 flex flex-wrap justify-center gap-4">
          <Link to="/login" className="rounded-xl bg-brand-600 px-7 py-3 text-sm font-semibold text-white hover:bg-brand-500">
            Launch Command Center
          </Link>
          <Link to="/register" className="rounded-xl border border-slate-700 px-7 py-3 text-sm font-semibold text-slate-200 hover:bg-slate-900">
            Register Operator Account
          </Link>
        </div>
      </motion.div>

      <div className="mt-20 grid gap-6 text-left sm:grid-cols-2 lg:grid-cols-3">
        {[
          { icon: Camera, title: 'Live CCTV & Video Upload', desc: 'Encrypted RTSP stream management, offline resilience, and frame extraction.' },
          { icon: Activity, title: '7-Stage Temporal Engine', desc: 'Never declares an accident from one frame—fuses overlap, deceleration, and heading delta.' },
          { icon: CheckCircle2, title: 'Mandatory Human Verification', desc: 'Explicit separation between suspected detections and verified emergency dispatch.' },
          { icon: MapPin, title: 'Interactive GPS Incident Map', desc: 'Leaflet + OpenStreetMap view using configured camera coordinates and live filters.' },
          { icon: Bell, title: 'Multi-Channel Alerts', desc: 'Real-time WebSockets, in-app center, SMTP email, and configurable SMS hooks.' },
          { icon: ShieldAlert, title: 'Role-Based Security', desc: 'JWT auth, bcrypt hashing, audit logs, and dedicated Responder dispatch desk.' },
        ].map(({ icon: Icon, title, desc }) => (
          <div key={title} className="glass-card p-6">
            <Icon className="h-6 w-6 text-brand-500" />
            <h3 className="mt-4 text-base font-semibold text-white">{title}</h3>
            <p className="mt-2 text-sm text-slate-400">{desc}</p>
          </div>
        ))}
      </div>
    </section>
  </div>
);
