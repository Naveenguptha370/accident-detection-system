# Architecture Overview

## System Components
1. **Frontend (`frontend/`):** React 18 + TypeScript + Vite + Tailwind CSS + Framer Motion + Recharts + Leaflet + Axios + WebSocket hooks.
2. **Backend API (`backend/app/`):** FastAPI REST + WebSockets (`/ws/monitoring`, `/ws/alerts`, `/ws/incidents`), JWT RBAC middleware, sliding-window rate limiter, structured credential-redacting logs.
3. **AI & Temporal Detection Engine (`backend/app/detection/` & `ai_engine/`):**
   - Stage 1: Vehicle detection (`VehicleDetector`: Ultralytics YOLO -> OpenCV MOG2 fallback -> NumPy frame-difference fallback).
   - Stage 2: Multi-object IoU + centroid tracker (`VehicleTracker`) computing velocity, speed, heading, and stopped duration.
   - Stages 3–4: Pairwise bbox overlap, normalized proximity, deceleration drop, and heading delta extraction.
   - Stages 5–6: Rolling temporal window aggregation preventing single-frame spikes from triggering accidents.
   - Stage 7: Suspected accident generation + annotated PNG evidence capture with SHA-256 hash.
4. **Database (`SQLite` + SQLAlchemy 2.0 + Alembic):** 17 normalized tables storing metadata only; media/evidence stored in `./storage/`.
5. **Notification Layer:** In-app persistence, WebSocket broadcast, SMTP email, pluggable SMS hook, and webhook dispatcher.

## Safety Invariant
AI output always lands in `PENDING_VERIFICATION` with `human_verification_required=True`. The API rejects responder dispatch (`POST /api/incidents/{id}/assign`) until an authorized human verifies the incident.
