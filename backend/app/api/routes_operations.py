"""Alerts, notifications, responders, dashboard, analytics, settings, and WebSocket endpoints."""

from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.roles import ADMIN_ONLY_ROLES, RESPONDER_ACCESS_ROLES
from app.database.session import get_db
from app.models import (
    AccidentIncident,
    AuditLog,
    Camera,
    DetectionEvent,
    EmergencyAlert,
    IncidentAssignment,
    IncidentUpdate,
    Notification,
    Responder,
    SystemSetting,
    User,
)
from app.notifications.ws_manager import ws_manager
from app.schemas.incident import (
    AlertAcknowledgeRequest,
    AlertOut,
    AssignmentActionRequest,
    NotificationOut,
    ResponderOut,
)

alerts_router = APIRouter(tags=["Alerts & Notifications"])
responders_router = APIRouter(prefix="/responders", tags=["Responders"])
dashboard_router = APIRouter(prefix="/dashboard", tags=["Dashboard & Analytics"])
settings_router = APIRouter(tags=["System Settings"])
ws_router = APIRouter(tags=["WebSockets"])


@alerts_router.get("/alerts", response_model=list[AlertOut])
def list_alerts(
    status_filter: str | None = Query(default=None, alias="status"),
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(EmergencyAlert)
    if status_filter:
        query = query.filter(EmergencyAlert.status == status_filter)
    rows = query.order_by(EmergencyAlert.created_at.desc()).limit(100).all()
    return [AlertOut.model_validate(r) for r in rows]


@alerts_router.post("/alerts/{alert_id}/acknowledge", response_model=AlertOut)
async def acknowledge_alert(
    alert_id: int,
    payload: AlertAcknowledgeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    alert = db.query(EmergencyAlert).filter(EmergencyAlert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.status = "acknowledged"
    alert.acknowledged_by = current_user.id
    alert.acknowledged_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(alert)
    await ws_manager.broadcast("alerts", "alert.acknowledged", {"id": alert.id, "alert_code": alert.alert_code, "by": current_user.username, "note": payload.note})
    return AlertOut.model_validate(alert)


@alerts_router.post("/alerts/{alert_id}/escalate", response_model=AlertOut)
async def escalate_alert(
    alert_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    alert = db.query(EmergencyAlert).filter(EmergencyAlert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.status = "escalated"
    alert.escalation_level += 1
    alert.escalated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(alert)
    await ws_manager.broadcast("alerts", "alert.escalated", {"id": alert.id, "level": alert.escalation_level, "by": current_user.username})
    return AlertOut.model_validate(alert)


@alerts_router.get("/notifications", response_model=list[NotificationOut])
def list_notifications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Notification)
        .filter((Notification.recipient_user_id == current_user.id) | (Notification.recipient_user_id.is_(None)))
        .order_by(Notification.created_at.desc())
        .limit(100)
        .all()
    )
    return [NotificationOut.model_validate(r) for r in rows]


@alerts_router.post("/notifications/{notification_id}/read", response_model=NotificationOut)
def mark_notification_read(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    notif = db.query(Notification).filter(Notification.id == notification_id).first()
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found")
    if notif.recipient_user_id not in (None, current_user.id):
        raise HTTPException(status_code=403, detail="Cannot modify another user's notification")
    notif.read_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(notif)
    return NotificationOut.model_validate(notif)


@responders_router.get("", response_model=list[ResponderOut])
def list_responders(
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return [ResponderOut.model_validate(r) for r in db.query(Responder).all()]


@responders_router.post("/assignments/{assignment_id}/action")
async def responder_assignment_action(
    assignment_id: int,
    payload: AssignmentActionRequest,
    current_user: User = Depends(require_roles(RESPONDER_ACCESS_ROLES)),
    db: Session = Depends(get_db),
):
    assignment = db.query(IncidentAssignment).filter(IncidentAssignment.id == assignment_id).first()
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")
    inc = db.query(AccidentIncident).filter(AccidentIncident.id == assignment.incident_id).first()
    resp = db.query(Responder).filter(Responder.id == assignment.responder_id).first()
    now = datetime.now(timezone.utc)

    assignment.assignment_status = payload.status
    if payload.note:
        assignment.notes = payload.note
    if payload.status == "accepted":
        assignment.accepted_at = now
        if inc:
            inc.status = "IN_PROGRESS"
    elif payload.status == "arrived":
        assignment.arrived_at = now
        if resp:
            resp.availability_status = "on_scene"
    elif payload.status == "completed":
        assignment.completed_at = now
        if inc:
            inc.status = "RESOLVED"
            inc.resolved_at = now
            inc.resolved_by = current_user.id
            inc.resolution_notes = payload.resolution_report or payload.note
        if resp:
            resp.active_incident_count = max(0, resp.active_incident_count - 1)
            resp.availability_status = "available" if resp.active_incident_count == 0 else "dispatched"

    if inc:
        db.add(
            IncidentUpdate(
                incident_id=inc.id,
                author_id=current_user.id,
                update_type=payload.status,
                new_status=inc.status,
                note=payload.resolution_report or payload.note or f"Responder updated assignment to {payload.status}",
            )
        )
    db.commit()
    await ws_manager.broadcast("incidents", "assignment.updated", {"assignment_id": assignment.id, "status": assignment.assignment_status})
    return {"id": assignment.id, "assignment_status": assignment.assignment_status, "incident_status": inc.status if inc else None}


@dashboard_router.get("/admin")
def admin_dashboard(
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cameras = db.query(Camera).all()
    incidents = db.query(AccidentIncident).all()
    alerts = db.query(EmergencyAlert).all()
    det_events = db.query(DetectionEvent).count()

    return {
        "totals": {
            "total_cameras": len(cameras),
            "active_cameras": sum(1 for c in cameras if c.status in ("online", "monitoring")),
            "offline_cameras": sum(1 for c in cameras if c.status in ("offline", "error")),
            "total_detected_events": det_events,
            "suspected_accidents": sum(1 for i in incidents if i.status == "PENDING_VERIFICATION"),
            "verified_accidents": sum(1 for i in incidents if i.classification == "verified_accident"),
            "false_positives": sum(1 for i in incidents if i.status == "FALSE_POSITIVE"),
            "pending_alerts": sum(1 for a in alerts if a.status in ("open", "escalated")),
            "resolved_incidents": sum(1 for i in incidents if i.status == "RESOLVED"),
        },
        "recent_incidents": [
            {
                "id": i.id,
                "incident_code": i.incident_code,
                "status": i.status,
                "severity": i.severity,
                "location_description": i.location_description,
                "event_confidence": i.event_confidence,
                "detected_at": i.detected_at.isoformat(),
                "is_synthetic_test": i.is_synthetic_test,
            }
            for i in sorted(incidents, key=lambda x: x.detected_at, reverse=True)[:10]
        ],
    }


@dashboard_router.get("/responder")
def responder_dashboard(
    current_user: User = Depends(require_roles(RESPONDER_ACCESS_ROLES)),
    db: Session = Depends(get_db),
):
    responder = db.query(Responder).filter(Responder.user_id == current_user.id).first()
    if responder:
        assignments = db.query(IncidentAssignment).filter(IncidentAssignment.responder_id == responder.id).all()
    else:
        assignments = db.query(IncidentAssignment).all()

    items = []
    for a in assignments:
        inc = db.query(AccidentIncident).filter(AccidentIncident.id == a.incident_id).first()
        if not inc:
            continue
        items.append({
            "assignment_id": a.id,
            "assignment_status": a.assignment_status,
            "assigned_at": a.assigned_at.isoformat(),
            "incident_id": inc.id,
            "incident_code": inc.incident_code,
            "status": inc.status,
            "severity": inc.severity,
            "location_description": inc.location_description,
            "latitude": inc.latitude,
            "longitude": inc.longitude,
            "summary": inc.summary,
            "is_synthetic_test": inc.is_synthetic_test,
        })
    return {
        "unit_code": responder.unit_code if responder else "COMMAND-VIEW",
        "availability_status": responder.availability_status if responder else "available",
        "assignments": items,
    }


@dashboard_router.get("/analytics")
def analytics_dashboard(
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    incidents = db.query(AccidentIncident).all()
    cameras = {c.id: c.camera_code for c in db.query(Camera).all()}
    now = datetime.now(timezone.utc)

    daily = Counter()
    for i in range(6, -1, -1):
        daily[(now - timedelta(days=i)).strftime("%Y-%m-%d")] = 0
    for inc in incidents:
        key = inc.detected_at.strftime("%Y-%m-%d")
        if key in daily:
            daily[key] += 1

    severity_dist = Counter(inc.severity for inc in incidents)
    status_dist = Counter(inc.status for inc in incidents)
    cam_dist = Counter(cameras.get(inc.camera_id, "Uploaded/Other") for inc in incidents)

    weekly = [{"week": f"W-{w}", "count": sum(1 for i in incidents if (now - i.detected_at.replace(tzinfo=timezone.utc if i.detected_at.tzinfo is None else i.detected_at.tzinfo)).days // 7 == w)} for w in range(3, -1, -1)]
    monthly = Counter(inc.detected_at.strftime("%Y-%m") for inc in incidents)

    return {
        "daily_trends": [{"date": k, "incidents": v} for k, v in daily.items()],
        "weekly_statistics": weekly,
        "monthly_statistics": [{"month": k, "incidents": v} for k, v in sorted(monthly.items())],
        "camera_statistics": [{"camera": k, "detections": v} for k, v in cam_dist.items()],
        "severity_distribution": [{"severity": k, "count": v} for k, v in severity_dist.items()],
        "status_distribution": [{"status": k, "count": v} for k, v in status_dist.items()],
    }


@settings_router.get("/settings")
def get_settings_list(
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.query(SystemSetting).order_by(SystemSetting.category, SystemSetting.key).all()
    return [
        {
            "key": r.key,
            "value": json.loads(r.value_json) if not r.is_secret else "***",
            "category": r.category,
            "description": r.description,
        }
        for r in rows
    ]


@settings_router.put("/settings/{key}")
def update_setting(
    key: str,
    payload: dict,
    admin: User = Depends(require_roles(ADMIN_ONLY_ROLES)),
    db: Session = Depends(get_db),
):
    row = db.query(SystemSetting).filter(SystemSetting.key == key).first()
    if not row:
        raise HTTPException(status_code=404, detail="Setting not found")
    row.value_json = json.dumps(payload.get("value"))
    row.updated_by = admin.id
    db.commit()
    return {"key": row.key, "value": json.loads(row.value_json)}


@settings_router.get("/audit-logs")
def list_audit_logs(
    limit: int = Query(default=50, ge=1, le=200),
    _: User = Depends(require_roles(ADMIN_ONLY_ROLES)),
    db: Session = Depends(get_db),
):
    rows = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()
    return [
        {
            "id": r.id,
            "actor_user_id": r.actor_user_id,
            "action": r.action,
            "resource_type": r.resource_type,
            "resource_id": r.resource_id,
            "status": r.status,
            "details": json.loads(r.details_json),
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


async def _handle_ws(channel: str, websocket: WebSocket) -> None:
    await ws_manager.connect(channel, websocket)
    try:
        while True:
            msg = await websocket.receive_text()
            if msg == "ping":
                await websocket.send_text(json.dumps({"channel": channel, "type": "pong"}))
    except WebSocketDisconnect:
        ws_manager.disconnect(channel, websocket)


@ws_router.websocket("/ws/monitoring")
async def ws_monitoring(websocket: WebSocket):
    await _handle_ws("monitoring", websocket)


@ws_router.websocket("/ws/alerts")
async def ws_alerts(websocket: WebSocket):
    await _handle_ws("alerts", websocket)


@ws_router.websocket("/ws/incidents")
async def ws_incidents(websocket: WebSocket):
    await _handle_ws("incidents", websocket)
