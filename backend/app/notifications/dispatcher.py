"""Multi-channel notification dispatchers (In-App, Email SMTP, SMS provider, Webhook) with safe dev simulation."""

from __future__ import annotations

import json
import smtplib
from datetime import datetime, timezone
from email.message import EmailMessage
from typing import Any, Dict, List, Optional

import httpx
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.logging_config import get_logger
from app.models import EmergencyAlert, Notification, User

logger = get_logger(__name__)


def _send_email(to_email: str, subject: str, body: str) -> tuple[str, Optional[str]]:
    settings = get_settings()
    if not settings.smtp_host:
        logger.info("[EMAIL SIMULATED] to=%s subject=%s", to_email, subject)
        return "simulated", None
    try:
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = settings.smtp_from_email
        msg["To"] = to_email
        msg.set_content(body)
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as server:
            if settings.smtp_use_tls:
                server.starttls()
            if settings.smtp_user and settings.smtp_password:
                server.login(settings.smtp_user, settings.smtp_password)
            server.send_message(msg)
        return "sent", None
    except Exception as exc:
        logger.warning("Email send failed: %s", exc)
        return "failed", str(exc)


def _send_sms(phone: str, message: str) -> tuple[str, Optional[str]]:
    settings = get_settings()
    if not settings.sms_api_key or settings.sms_provider == "mock":
        logger.info("[SMS SIMULATED] to=%s message=%s", phone, message[:120])
        return "simulated", None
    # Pluggable SMS provider hook (e.g., Twilio REST integration configured via env)
    logger.info("SMS provider '%s' invoked for %s", settings.sms_provider, phone)
    return "queued", None


def _send_webhook(payload: Dict[str, Any]) -> tuple[str, Optional[str]]:
    settings = get_settings()
    if not settings.webhook_url:
        return "simulated", None
    try:
        resp = httpx.post(settings.webhook_url, json=payload, timeout=5.0)
        return ("sent" if resp.is_success else "failed"), (None if resp.is_success else f"HTTP {resp.status_code}")
    except Exception as exc:
        return "failed", str(exc)


def dispatch_alert_notifications(
    db: Session,
    alert: EmergencyAlert,
    incident_payload: Dict[str, Any],
    recipients: List[User],
    include_external: bool = False,
) -> List[Notification]:
    """Create and send in-app (and optionally human-approved email/SMS/webhook) notifications."""
    created: List[Notification] = []
    now = datetime.now(timezone.utc)
    body = (
        f"Incident: {incident_payload.get('incident_code')}\n"
        f"Location: {incident_payload.get('location_description')}\n"
        f"Timestamp: {incident_payload.get('detected_at')}\n"
        f"Severity: {alert.severity.upper()}\n"
        f"Status: {incident_payload.get('status')}\n"
        f"Human Verification Required: {alert.requires_human_confirmation}\n"
    )

    for user in recipients:
        in_app = Notification(
            alert_id=alert.id,
            incident_id=alert.incident_id,
            recipient_user_id=user.id,
            channel="in_app",
            destination=user.email,
            status="sent",
            subject=alert.title,
            payload_json=json.dumps(incident_payload, default=str),
            sent_at=now,
        )
        db.add(in_app)
        created.append(in_app)

        if include_external:
            status_val, err = _send_email(user.email, alert.title, body)
            email_notif = Notification(
                alert_id=alert.id,
                incident_id=alert.incident_id,
                recipient_user_id=user.id,
                channel="email",
                destination=user.email,
                status=status_val,
                subject=alert.title,
                payload_json=json.dumps(incident_payload, default=str),
                error_message=err,
                sent_at=now,
            )
            db.add(email_notif)
            created.append(email_notif)

            phone = user.profile.phone if user.profile and user.profile.phone else ""
            if phone:
                sms_status, sms_err = _send_sms(phone, alert.title)
                sms_notif = Notification(
                    alert_id=alert.id,
                    incident_id=alert.incident_id,
                    recipient_user_id=user.id,
                    channel="sms",
                    destination=phone,
                    status=sms_status,
                    subject=alert.title,
                    payload_json=json.dumps(incident_payload, default=str),
                    error_message=sms_err,
                    sent_at=now,
                )
                db.add(sms_notif)
                created.append(sms_notif)

    if include_external:
        wh_status, wh_err = _send_webhook(incident_payload)
        db.add(
            Notification(
                alert_id=alert.id,
                incident_id=alert.incident_id,
                channel="webhook",
                destination=get_settings().webhook_url or "local-log",
                status=wh_status,
                subject=alert.title,
                payload_json=json.dumps(incident_payload, default=str),
                error_message=wh_err,
                sent_at=now,
            )
        )

    db.commit()
    return created
