# API Documentation

Interactive OpenAPI / Swagger UI is served at `/docs` when running the backend.

## Authentication
- `POST /api/auth/register` — Register new user account.
- `POST /api/auth/login` — Authenticate and issue JWT access + refresh tokens.
- `POST /api/auth/logout` — Record logout audit event.
- `POST /api/auth/refresh` — Rotate access token via refresh token.
- `POST /api/auth/password-reset/request` & `/confirm` — Tokenized password reset.
- `GET /api/auth/me` & `PUT /api/auth/profile` — Profile management.

## Cameras & Video
- `POST|GET /api/cameras`, `GET|PUT|DELETE /api/cameras/{id}` — CRUD with masked RTSP URLs.
- `POST /api/video/upload` — Secure file upload (extension + MIME + size validation).
- `POST /api/video/process` — Run detection pipeline on uploaded source.
- `POST /api/video/start-monitoring` & `/stop-monitoring` — Toggle live camera monitoring.

## Detection & Incidents
- `POST /api/detection/analyze` — Run 7-stage temporal analysis over frame sequences.
- `GET /api/detection/events`, `GET /api/detection/events/{id}` — Query events.
- `GET /api/incidents`, `GET /api/incidents/{id}` — Filter and inspect incidents.
- `POST /api/incidents/{id}/verify` — Human verification (optional external alerts).
- `POST /api/incidents/{id}/reject` — Mark as false positive.
- `PUT /api/incidents/{id}/status` — Transition workflow state.
- `POST /api/incidents/{id}/assign` — Assign responder (requires prior verification).
- `GET /api/incidents/{id}/evidence/{evidence_id}` — Protected evidence download.
- `GET /api/incidents/{id}/report` — Export privacy-aware JSON report.

## Alerts, Responders, Dashboards & WebSockets
- `GET /api/alerts`, `POST /api/alerts/{id}/acknowledge`, `/escalate`
- `GET /api/notifications`, `POST /api/notifications/{id}/read`
- `GET /api/responders`, `POST /api/responders/assignments/{id}/action`
- `GET /api/dashboard/admin`, `/responder`, `/analytics`
- `GET /api/settings`, `PUT /api/settings/{key}`, `GET /api/audit-logs`
- WebSockets: `/ws/monitoring`, `/ws/alerts`, `/ws/incidents`
