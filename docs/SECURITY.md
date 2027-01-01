# Security & Privacy Policy

- **Password Security:** Bcrypt hashing with per-user salt (12 rounds).
- **Token Security:** Signed HS256 JWT access tokens (30m default) + separate refresh tokens (7d default).
- **RBAC:** Enforced on all management, verification, assignment, responder, and audit endpoints.
- **RTSP Credential Protection:** Stream URLs are encrypted at rest (Fernet/HMAC) and automatically redacted in API responses and application logs.
- **Upload Security:** Filename sanitization, extension allowlist, MIME verification, and configurable max size limit.
- **Rate Limiting:** Per-IP sliding-window middleware (`X-RateLimit-*` headers).
- **Human-in-the-Loop Dispatch:** External emergency notification and responder dispatch are blocked until explicit human verification occurs.
- **Privacy:** Reports omit victim PII; retention policies are tracked for videos and snapshots.
