"""Detection analysis and detection event query endpoints."""

from __future__ import annotations

import json
import secrets
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.roles import INCIDENT_READ_ROLES
from app.database.session import get_db
from app.detection.pipeline import DetectionPipeline, capture_evidence_snapshot
from app.detection.vehicle_detector import VehicleDetection
from app.models import (
    AccidentIncident,
    Camera,
    DetectedVehicle,
    DetectionEvent,
    EmergencyAlert,
    IncidentEvidence,
    IncidentUpdate,
    User,
)
from app.notifications.dispatcher import dispatch_alert_notifications
from app.notifications.ws_manager import ws_manager
from app.schemas.detection import (
    DetectionAnalyzeResult,
    DetectionEventOut,
    FrameSequenceAnalyzeRequest,
)

router = APIRouter(prefix="/detection", tags=["Accident Detection"])


@router.post("/analyze", response_model=DetectionAnalyzeResult)
async def analyze_detection_sequence(
    payload: FrameSequenceAnalyzeRequest,
    current_user: User = Depends(require_roles(INCIDENT_READ_ROLES)),
    db: Session = Depends(get_db),
):
    """Run multi-stage temporal collision analysis over a sequence of frame detections."""
    frame_dets = [
        [
            VehicleDetection(
                vehicle_class=v.vehicle_class,
                confidence=v.confidence,
                bbox=tuple(v.bbox),  # type: ignore[arg-type]
                track_id=v.track_id,
            )
            for v in frame
        ]
        for frame in payload.frames
    ]
    pipeline = DetectionPipeline(confidence_threshold=payload.confidence_threshold)
    result, peak_tracks, meta = pipeline.analyze_structured_frames(frame_dets, fps=payload.fps)

    cam = db.query(Camera).filter(Camera.id == payload.camera_id).first() if payload.camera_id else None
    det_event = DetectionEvent(
        camera_id=cam.id if cam else None,
        video_source_id=payload.video_source_id,
        frame_index=result.peak_frame_index,
        classification=result.classification,
        confidence=result.event_confidence,
        vehicle_count=len(peak_tracks),
        processing_ms=meta["processing_ms"],
        metadata_json=json.dumps({
            **meta,
            "reasons": result.reasons,
            "frame_scores": result.frame_scores,
            "is_synthetic_test": payload.is_synthetic_test,
        }),
    )
    db.add(det_event)
    db.flush()

    for track in peak_tracks:
        cx, cy = track.center
        db.add(
            DetectedVehicle(
                detection_event_id=det_event.id,
                track_id=track.track_id,
                vehicle_class=track.vehicle_class,
                confidence=track.confidence,
                bbox_x1=track.bbox[0],
                bbox_y1=track.bbox[1],
                bbox_x2=track.bbox[2],
                bbox_y2=track.bbox[3],
                center_x=cx,
                center_y=cy,
                velocity_x=track.velocity_x,
                velocity_y=track.velocity_y,
                speed_px_s=track.speed_px_s,
                heading_deg=track.heading_deg,
                is_stopped=track.is_stopped,
            )
        )

    incident_id = None
    incident_code = None
    if result.classification == "suspected_accident":
        loc = cam.location if cam else None
        incident_code = f"INC-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{secrets.token_hex(3).upper()}"
        inc = AccidentIncident(
            incident_code=incident_code,
            camera_id=cam.id if cam else None,
            video_source_id=payload.video_source_id,
            detection_event_id=det_event.id,
            status="PENDING_VERIFICATION",
            severity=result.severity,
            classification="suspected_accident",
            detection_confidence=result.detection_confidence,
            event_confidence=result.event_confidence,
            evidence_frame_count=result.evidence_frame_count,
            latitude=loc.latitude if loc else None,
            longitude=loc.longitude if loc else None,
            location_description=(
                f"{loc.intersection or loc.address}, {loc.city}".strip(", ")
                if loc else "Unspecified source"
            ),
            coordinate_source=loc.coordinate_source if loc else "unavailable",
            summary="; ".join(result.reasons) or "Multi-frame collision anomaly detected.",
            is_synthetic_test=payload.is_synthetic_test,
            human_verification_required=True,
        )
        db.add(inc)
        db.flush()

        snap = capture_evidence_snapshot(
            incident_code, peak_tracks, result.peak_frame_index,
            None, result.classification, result.event_confidence,
        )
        db.add(IncidentEvidence(incident_id=inc.id, **snap))
        db.add(
            IncidentUpdate(
                incident_id=inc.id,
                author_id=current_user.id,
                update_type="status_change",
                previous_status="DETECTED",
                new_status="PENDING_VERIFICATION",
                note="Suspected accident raised by temporal engine; human verification required.",
            )
        )
        alert = EmergencyAlert(
            alert_code=f"ALT-{secrets.token_hex(3).upper()}",
            incident_id=inc.id,
            severity=inc.severity,
            status="open",
            title=f"Suspected Accident: {incident_code}",
            message=inc.summary,
            requires_human_confirmation=True,
        )
        db.add(alert)
        db.flush()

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
                "is_synthetic_test": inc.is_synthetic_test,
            },
            recipients,
            include_external=False,
        )
        incident_id = inc.id
        await ws_manager.broadcast("alerts", "alert.created", {"alert_code": alert.alert_code, "incident_code": incident_code, "severity": inc.severity})
        await ws_manager.broadcast("incidents", "incident.created", {"id": inc.id, "incident_code": incident_code, "status": inc.status})

    db.commit()
    return DetectionAnalyzeResult(
        detection_event_id=det_event.id,
        incident_id=incident_id,
        incident_code=incident_code,
        classification=result.classification,
        event_confidence=result.event_confidence,
        detection_confidence=result.detection_confidence,
        evidence_frame_count=result.evidence_frame_count,
        frames_analyzed=meta["frames_analyzed"],
        vehicles_tracked=meta["vehicles_tracked"],
        anomalies_detected=result.evidence_frame_count,
        backend_used=meta["backend_used"],
        summary="; ".join(result.reasons) or "Traffic flow appears normal.",
        details={**meta, "frame_scores": result.frame_scores, "involved_track_ids": result.involved_track_ids},
    )


@router.get("/events", response_model=list[DetectionEventOut])
def list_detection_events(
    classification: str | None = Query(default=None),
    camera_id: int | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(DetectionEvent)
    if classification:
        query = query.filter(DetectionEvent.classification == classification)
    if camera_id is not None:
        query = query.filter(DetectionEvent.camera_id == camera_id)
    rows = query.order_by(DetectionEvent.event_timestamp.desc()).limit(limit).all()
    return [DetectionEventOut.model_validate(r) for r in rows]


@router.get("/events/{event_id}", response_model=DetectionEventOut)
def get_detection_event(
    event_id: int,
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = db.query(DetectionEvent).filter(DetectionEvent.id == event_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Detection event not found")
    return DetectionEventOut.model_validate(row)
