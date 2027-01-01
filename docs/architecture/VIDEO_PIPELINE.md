# Video Processing Pipeline

Supported upload formats: `.mp4`, `.avi`, `.mov`, `.mkv`, `.webm`.
Files are stored under `storage/uploads/` with sanitized names and tracked via `video_sources` metadata in SQLite.

## RTSP Stream Resilience
Unavailable or interrupted streams transition camera status cleanly to `offline`/`error` without crashing the API worker. Sample rate is configurable via `sample_every_n_frames`.

## Retention Policy
Raw uploaded videos default to 30-day retention and annotated PNG evidence snapshots default to 90-day retention (`retention_expires_at` column).

## Privacy Checklist
- Anonymize faces and license plates in stored training clips.
- Never expose live RTSP endpoints publicly.

