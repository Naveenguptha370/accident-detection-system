"""Incident management, verification, assignment, evidence access, and report export endpoints."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, record_audit_log, require_roles
from app.core.roles import INCIDENT_ASSIGN_ROLES, INCIDENT_READ_ROLES, INCIDENT_VERIFY_ROLES
from app.database.session import get_db
from app.models import (
    AccidentIncident,
    EmergencyAlert,
    IncidentAssignment,
    IncidentEvidence,
    IncidentUpdate,
    Responder,
    User,
)
from app.notifications.dispatcher import dispatch_alert_notifications
from app.notifications.ws_manager import ws_manager
from app.schemas.incident import (
    IncidentAssignRequest,
    IncidentOut,
    IncidentRejectRequest,
    IncidentStatusUpdateRequest,
    IncidentVerifyRequest,
)

router = APIRouter(prefix="/incidents", tags=["Incidents"])


@router.get("", response_model=list[IncidentOut])
def list_incidents(
    status_filter: str | None = Query(default=None, alias="status"),
    severity: str | None = Query(default=None),
    camera_id: int | None = Query(default=None),
    search: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    _: User = Depends(require_roles(INCIDENT_READ_ROLES)),
    db: Session = Depends(get_db),
):
    query = db.query(AccidentIncident)
    if status_filter:
        query = query.filter(AccidentIncident.status == status_filter)
    if severity:
        query = query.filter(AccidentIncident.severity == severity)
    if camera_id is not None:
        query = query.filter(AccidentIncident.camera_id == camera_id)
    if search:
        like = f"%{search.strip()}%"
        query = query.filter(
            AccidentIncident.incident_code.ilike(like)
            | AccidentIncident.location_description.ilike(like)
            | AccidentIncident.summary.ilike(like)
        )
    rows = query.order_by(AccidentIncident.detected_at.desc()).limit(limit).all()
    return [IncidentOut.model_validate(r) for r in rows]


@router.get("/{incident_id}", response_model=IncidentOut)
def get_incident(
    incident_id: int,
    _: User = Depends(require_roles(INCIDENT_READ_ROLES)),
    db: Session = Depends(get_db),
):
    inc = db.query(AccidentIncident).filter(AccidentIncident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found")
    return IncidentOut.model_validate(inc)


@router.post("/{incident_id}/verify", response_model=IncidentOut)
async def verify_incident(
    incident_id: int,
    payload: IncidentVerifyRequest,
    request: Request,
    current_user: User = Depends(require_roles(INCIDENT_VERIFY_ROLES)),
    db: Session = Depends(get_db),
):
    inc = db.query(AccidentIncident).filter(AccidentIncident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found")

    prev = inc.status
    inc.status = "VERIFIED"
    inc.classification = "verified_accident"
    inc.verified_at = datetime.now(timezone.utc)
    inc.verified_by = current_user.id
    inc.human_verification_required = False
    if payload.severity:
        inc.severity = payload.severity

    db.add(
        IncidentUpdate(
            incident_id=inc.id,
            author_id=current_user.id,
            update_type="verification",
            previous_status=prev,
            new_status="VERIFIED",
            note=payload.note,
        )
    )

    alert = db.query(EmergencyAlert).filter(EmergencyAlert.incident_id == inc.id).first()
    if alert and payload.notify_external:
        alert.requires_human_confirmation = False
        recipients = db.query(User).filter(User.is_active.is_(True)).all()
        dispatch_alert_notifications(
            db, alert,
            {
                "incident_id": inc.id,
                "incident_code": inc.incident_code,
                "location_description": inc.location_description,
                "detected_at": inc.detected_at.isoformat(),
                "severity": inc.severity,
                "status": inc.status,
                "verified_by": current_user.username,
            },
            recipients,
            include_external=True,
        )

    db.commit()
    db.refresh(inc)
    record_audit_log(db, "incident.verify", "incident", inc.id, actor_user_id=current_user.id, request=request, details={"notify_external": payload.notify_external})
    await ws_manager.broadcast("incidents", "incident.verified", {"id": inc.id, "incident_code": inc.incident_code, "status": inc.status})
    return IncidentOut.model_validate(inc)


@router.post("/{incident_id}/reject", response_model=IncidentOut)
async def reject_incident(
    incident_id: int,
    payload: IncidentRejectRequest,
    request: Request,
    current_user: User = Depends(require_roles(INCIDENT_VERIFY_ROLES)),
    db: Session = Depends(get_db),
):
    inc = db.query(AccidentIncident).filter(AccidentIncident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found")

    prev = inc.status
    inc.status = "FALSE_POSITIVE"
    inc.classification = "false_positive"
    inc.verified_at = datetime.now(timezone.utc)
    inc.verified_by = current_user.id
    inc.resolution_notes = payload.reason

    for alert in db.query(EmergencyAlert).filter(EmergencyAlert.incident_id == inc.id).all():
        alert.status = "dismissed"

    db.add(
        IncidentUpdate(
            incident_id=inc.id,
            author_id=current_user.id,
            update_type="verification",
            previous_status=prev,
            new_status="FALSE_POSITIVE",
            note=payload.reason,
        )
    )
    db.commit()
    db.refresh(inc)
    record_audit_log(db, "incident.reject", "incident", inc.id, actor_user_id=current_user.id, request=request)
    await ws_manager.broadcast("incidents", "incident.updated", {"id": inc.id, "status": inc.status})
    return IncidentOut.model_validate(inc)


@router.put("/{incident_id}/status", response_model=IncidentOut)
async def update_incident_status(
    incident_id: int,
    payload: IncidentStatusUpdateRequest,
    request: Request,
    current_user: User = Depends(require_roles(INCIDENT_READ_ROLES)),
    db: Session = Depends(get_db),
):
    inc = db.query(AccidentIncident).filter(AccidentIncident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found")

    prev = inc.status
    inc.status = payload.status
    if payload.resolution_notes is not None:
        inc.resolution_notes = payload.resolution_notes
    if payload.status == "RESOLVED":
        inc.resolved_at = datetime.now(timezone.utc)
        inc.resolved_by = current_user.id
        for alert in db.query(EmergencyAlert).filter(EmergencyAlert.incident_id == inc.id).all():
            alert.status = "resolved"

    db.add(
        IncidentUpdate(
            incident_id=inc.id,
            author_id=current_user.id,
            update_type="status_change",
            previous_status=prev,
            new_status=payload.status,
            note=payload.note or f"Status transitioned from {prev} to {payload.status}",
        )
    )
    db.commit()
    db.refresh(inc)
    record_audit_log(db, "incident.status_update", "incident", inc.id, actor_user_id=current_user.id, request=request, details={"from": prev, "to": payload.status})
    await ws_manager.broadcast("incidents", "incident.updated", {"id": inc.id, "status": inc.status})
    return IncidentOut.model_validate(inc)


@router.post("/{incident_id}/assign", response_model=IncidentOut)
async def assign_responder(
    incident_id: int,
    payload: IncidentAssignRequest,
    request: Request,
    current_user: User = Depends(require_roles(INCIDENT_ASSIGN_ROLES)),
    db: Session = Depends(get_db),
):
    inc = db.query(AccidentIncident).filter(AccidentIncident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found")
    responder = db.query(Responder).filter(Responder.id == payload.responder_id).first()
    if not responder:
        raise HTTPException(status_code=404, detail="Responder not found")

    if inc.status == "PENDING_VERIFICATION":
        raise HTTPException(
            status_code=400,
            detail="Human verification is required before dispatching responders to a suspected accident.",
        )

    assignment = IncidentAssignment(
        incident_id=inc.id,
        responder_id=responder.id,
        assigned_by=current_user.id,
        assignment_status="assigned",
        notes=payload.notes,
    )
    db.add(assignment)
    prev = inc.status
    inc.status = "RESPONDER_ASSIGNED"
    responder.active_incident_count += 1
    responder.availability_status = "dispatched"
    db.add(
        IncidentUpdate(
            incident_id=inc.id,
            author_id=current_user.id,
            update_type="assignment",
            previous_status=prev,
            new_status="RESPONDER_ASSIGNED",
            note=f"Assigned unit {responder.unit_code}. {payload.notes}",
        )
    )
    db.commit()
    db.refresh(inc)
    record_audit_log(db, "incident.assign", "incident", inc.id, actor_user_id=current_user.id, request=request, details={"responder_id": responder.id})
    await ws_manager.broadcast("incidents", "incident.assigned", {"id": inc.id, "responder_id": responder.id, "unit_code": responder.unit_code})
    return IncidentOut.model_validate(inc)


@router.get("/{incident_id}/evidence/{evidence_id}")
def get_evidence_file(
    incident_id: int,
    evidence_id: int,
    _: User = Depends(require_roles(INCIDENT_READ_ROLES)),
    db: Session = Depends(get_db),
):
    ev = db.query(IncidentEvidence).filter(
        IncidentEvidence.id == evidence_id,
        IncidentEvidence.incident_id == incident_id,
    ).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Evidence record not found")
    path = Path(ev.file_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Evidence file missing from storage")
    return FileResponse(path, media_type=ev.mime_type, filename=path.name)


@router.get("/{incident_id}/report")
def download_incident_report(
    incident_id: int,
    _: User = Depends(require_roles(INCIDENT_READ_ROLES)),
    db: Session = Depends(get_db),
):
    inc = db.query(AccidentIncident).filter(AccidentIncident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found")
    report = {
        "report_generated_at": datetime.now(timezone.utc).isoformat(),
        "incident": json.loads(IncidentOut.model_validate(inc).model_dump_json()),
        "privacy_notice": "No sensitive victim PII is included in automated incident reports.",
    }
    return JSONResponse(
        content=report,
        headers={"Content-Disposition": f'attachment; filename="{inc.incident_code}_report.json"'},
    )
