# Notification Channels

- **In-App & WebSocket:** always enabled for active operators.
- **Email (SMTP):** triggered on human verification when SMTP credentials are configured.
- **SMS & Webhook:** pluggable provider hooks with safe local dev simulation.

## Escalation Workflow
Unacknowledged alerts can be escalated via `POST /api/alerts/{id}/escalate`, incrementing `escalation_level` and broadcasting over `/ws/alerts`.

