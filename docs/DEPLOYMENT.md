# Deployment Guide

## Docker Compose (Recommended)
1. Copy `.env.example` to `.env` and replace `SECRET_KEY` and `CREDENTIAL_ENCRYPTION_KEY`.
2. Run `docker compose up --build -d`.
3. Verify `http://localhost:8000/api/health` returns `{"status":"ok"}`.
4. Open `http://localhost:5173`.

## Production Checklist
- Put Nginx / Caddy with TLS in front of FastAPI and the static frontend build.
- Rotate JWT secrets and enable SMTP / SMS provider credentials via secret manager.
- Use Alembic (`alembic upgrade head`) on every release.
- Install `opencv-python-headless`, `torch`, and `ultralytics` inside GPU worker images when running live RTSP YOLO inference.
