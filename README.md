# SentinelRoad AI — Real-Time Accident Detection & Emergency Alert System

Production-grade road safety platform combining **FastAPI**, **React + TypeScript + Tailwind**, **SQLite + SQLAlchemy + Alembic**, **OpenCV / YOLO**, and a **7-stage temporal collision detection engine** with mandatory human-in-the-loop verification before emergency dispatch.

> **Safety Notice:** This platform **never** dispatches real emergency services automatically based solely on an AI prediction. Every suspected accident must be explicitly reviewed and verified by an authorized operator before responder dispatch or external notification.

## Problem Statement
Road accidents require rapid verification and responder coordination, yet single-frame object detectors frequently misclassify occlusions, braking, or shadows as collisions.

## Solution
SentinelRoad AI pairs vehicle detection and tracking with a rolling multi-frame temporal engine (overlap IoU, normalized proximity, sudden deceleration, heading delta, and abrupt stop fusion), persists metadata in a 17-table SQLite schema, displays fixed-camera GPS coordinates on an interactive Leaflet map, and routes alerts via WebSockets, in-app center, email, and configurable SMS hooks.

## Key Features
- **Authentication & RBAC:** JWT access + refresh tokens, bcrypt hashing, password reset, audit logs, 4 roles (`administrator`, `monitoring_operator`, `traffic_police`, `emergency_responder`).
- **Camera Management & RTSP Protection:** Server-side Fernet/HMAC encryption of RTSP URLs, credential masking on API responses and logs, online/offline/monitoring states.
- **Video Upload & Processing:** Validated uploads, OpenCV VideoCapture extraction, frame sampling, annotated snapshot evidence with SHA-256 hashes.
- **7-Stage Temporal Accident Detection Engine:** Explicitly prevents single-frame false positives by requiring sustained consecutive anomalous frames.
- **Emergency Alerts & Human Verification:** In-app, WebSocket, SMTP email, SMS, and webhook adapters; explicit separation of `normal_traffic`, `suspicious_movement`, `suspected_accident`, `verified_accident`, and `false_positive`.
- **Interactive GPS Map:** Leaflet + OpenStreetMap using configured fixed camera coordinates or authorized mobile GPS metadata.
- **20 React Pages:** Landing, Login, Register, Admin Dashboard, Live Monitoring, Cameras, Camera Details, Accident Engine, Incident Map, Incident Details, Verification Queue, Responder Desk, History, Notifications, Analytics, User Management, Settings, Profile, Reports, 404.

## Architecture
See [docs/architecture/ARCHITECTURE.md](docs/architecture/ARCHITECTURE.md).

## Quick Start (Local Development)

### Backend
```bash
cd backend
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```
API docs: `http://localhost:8000/docs`

Demo seed credentials (created automatically in development):
- **Admin:** `admin@sentinelroad.ai` / `Admin@1234`
- **Operator:** `operator@sentinelroad.ai` / `Operator@1234`
- **Traffic Police:** `police@sentinelroad.ai` / `Police@1234`
- **Responder:** `responder@sentinelroad.ai` / `Responder@1234`

### Frontend
```bash
cd frontend
npm install
npm run dev
```

### Docker Compose
```bash
cp .env.example .env
docker compose up --build
```

## Testing & Benchmark
```bash
cd backend && pytest -v
python ai_engine/evaluation/benchmark_temporal.py
cd frontend && npm run typecheck && npm test && npm run build
```

## Documentation
- [Architecture](docs/architecture/ARCHITECTURE.md)
- [Database Schema (17 Tables)](docs/database/DATABASE.md)
- [API Reference](docs/api/API_DOCUMENTATION.md)
- [Security & Privacy](docs/SECURITY.md)
- [Deployment Guide](docs/DEPLOYMENT.md)
- [Contributing](CONTRIBUTING.md)
- [Changelog](CHANGELOG.md)

## License
MIT License — see [LICENSE](LICENSE).
