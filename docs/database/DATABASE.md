# SQLite Database Schema (17 Tables)

All tables use SQLAlchemy 2.0 ORM with foreign keys (`PRAGMA foreign_keys=ON`), WAL mode, indexes, unique constraints, and UTC timestamps. Migrations are managed via Alembic (`backend/migrations/`).

1. `users` — Auth credentials, role, active state, password reset hash/expiry.
2. `user_profiles` — Full name, phone, badge number, department, theme & notification prefs.
3. `cameras` — Camera code, encrypted stream URL, stream type, status, monitoring flag, FPS/resolution.
4. `camera_locations` — Fixed GPS coordinates (`fixed_config`) or authorized mobile GPS (`mobile_gps`).
5. `video_sources` — Uploaded clip metadata and filesystem paths (videos never stored as SQLite BLOBs).
6. `detection_events` — Per-analysis classification, confidence, vehicle count, processing latency.
7. `detected_vehicles` — Tracked vehicle bbox, center, velocity, speed, heading, stopped flag.
8. `accident_incidents` — Incident lifecycle state, severity, confidence, coordinates, verification & resolution audit.
9. `incident_evidence` — Annotated snapshot/clip metadata, SHA-256 hash, retention expiry.
10. `emergency_alerts` — Alert state, human-confirmation flag, acknowledgment, escalation level.
11. `notifications` — Multi-channel delivery log (`in_app`, `email`, `sms`, `webhook`).
12. `responders` — Responder unit code, type, availability, coordinates, radio channel.
13. `incident_assignments` — Dispatch tracking (`assigned`, `accepted`, `en_route`, `arrived`, `completed`).
14. `incident_updates` — Complete immutable incident timeline.
15. `audit_logs` — Security & administrative audit trail.
16. `system_settings` — Configurable thresholds and retention policies.
17. `model_versions` — Registered CV model versions, weights paths, classes, and evaluation metrics.
