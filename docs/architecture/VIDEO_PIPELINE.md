# Video Processing Pipeline

Supported upload formats: `.mp4`, `.avi`, `.mov`, `.mkv`, `.webm`.
Files are stored under `storage/uploads/` with sanitized names and tracked via `video_sources` metadata in SQLite.

## RTSP Stream Resilience
Unavailable or interrupted streams transition camera status cleanly to `offline`/`error` without crashing the API worker. Sample rate is configurable via `sample_every_n_frames`.

