"""Video upload, processing, and camera monitoring control endpoints."""

from __future__ import annotations

import json
import re
import secrets
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, record_audit_log, require_roles
from app.core.config import get_settings
from app.core.roles import CAMERA_MANAGE_ROLES
from app.database.session import get_db
from app.detection.pipeline import DetectionPipeline, capture_evidence_snapshot
from app.models import (
    AccidentIncident,
    Camera,
    DetectionEvent,
    EmergencyAlert,
    IncidentEvidence,
    IncidentUpdate,
    User,
    VideoSource,
)
from app.notifications.dispatcher import dispatch_alert_notifications
from app.notifications.ws_manager import ws_manager
from app.schemas.camera import MonitoringControlRequest, VideoProcessRequest, VideoSourceOut
from app.schemas.common import MessageResponse
from app.schemas.detection import DetectionAnalyzeResult

router = APIRouter(prefix="/video", tags=["Video Monitoring"])

ALLOWED_VIDEO_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv", ".webm"}
ALLOWED_VIDEO_MIME = {
    "video/mp4",
    "video/avi",
    "video/x-msvideo",
    "video/quicktime",
    "video/x-matroska",
    "video/webm",
    "application/octet-stream",
}


def _safe_filename(name: str) -> str:
    base = Path(name).name
    cleaned = re.sub(r"[^a-zA-Z0-9._-]", "_", base)
    return cleaned[:120] or "video.mp4"


@router.post("/upload", response_model=VideoSourceOut, status_code=status.HTTP_201_CREATED)
async def upload_video(
    file: UploadFile = File(...),
    camera_id: int | None = Form(default=None),
    current_user: User = Depends(require_roles(CAMERA_MANAGE_ROLES)),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    safe_name = _safe_filename(file.filename or "upload.mp4")
    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_VIDEO_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file extension '{ext}'. Allowed: {sorted(ALLOWED_VIDEO_EXTENSIONS)}",
        )
    if file.content_type and file.content_type not in ALLOWED_VIDEO_MIME:
        raise HTTPException(status_code=400, detail=f"Unsupported MIME type '{file.content_type}'")

    if camera_id is not None and not db.query(Camera).filter(Camera.id == camera_id).first():
        raise HTTPException(status_code=404, detail="Camera not found")

    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    stored_name = f"{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}_{secrets.token_hex(6)}_{safe_name}"
    stored_path = upload_dir / stored_name

    content = await file.read()
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")
    if len(content) > settings.max_upload_size_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds maximum allowed size of {settings.max_upload_size_mb} MB",
        )
    stored_path.write_bytes(content)

    video = VideoSource(
        camera_id=camera_id,
        source_type="upload",
        filename=safe_name,
        stored_path=str(stored_path),
        mime_type=file.content_type or "video/mp4",
        file_size_bytes=len(content),
        status="uploaded",
        uploaded_by=current_user.id,
    )
    db.add(video)
    db.commit()
    db.refresh(video)
    return VideoSourceOut.model_validate(video)


@router.get("/sources", response_model=list[VideoSourceOut])
def list_video_sources(
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.query(VideoSource).order_by(VideoSource.created_at.desc()).limit(100).all()
    return [VideoSourceOut.model_validate(r) for r in rows]


@router.post("/process", response_model=DetectionAnalyzeResult)
async def process_video(
    payload: VideoProcessRequest,
    current_user: User = Depends(require_roles(CAMERA_MANAGE_ROLES)),
    db: Session = Depends(get_db),
):
    video = db.query(VideoSource).filter(VideoSource.id == payload.video_source_id).first()
    if not video:
        raise HTTPException(status_code=404, detail="Video source not found")

    video.status = "processing"
    db.commit()

    pipeline = DetectionPipeline(confidence_threshold=payload.confidence_threshold)
    try:
        result, peak_tracks, meta, peak_frame = pipeline.process_video_file(
            video.stored_path,
            sample_every_n_frames=payload.sample_every_n_frames,
            max_frames=payload.max_frames,
        )
    except Exception as exc:
        video.status = "failed"
        video.error_message = str(exc)
        db.commit()
        raise HTTPException(status_code=500, detail=f"Video processing failed: {exc}") from exc

    video.status = "completed"
    video.processed_at = datetime.now(timezone.utc)
    video.fps = meta.get("fps")
    video.width = meta.get("width")
    video.height = meta.get("height")
    video.frame_count = meta.get("total_frames") or meta.get("frames_analyzed")
    video.duration_sec = meta.get("duration_sec")

    cam_id = payload.camera_id or video.camera_id
    det_event = DetectionEvent(
        camera_id=cam_id,
        video_source_id=video.id,
        frame_index=result.peak_frame_index,
        classification=result.classification,
        confidence=result.event_confidence,
        vehicle_count=len(peak_tracks),
        processing_ms=meta.get("processing_ms", 0.0),
        metadata_json=json.dumps({**meta, "reasons": result.reasons}),
    )
    db.add(det_event)
    db.flush()

    incident_id = None
    incident_code = None
    if result.classification == "suspected_accident":
        cam = db.query(Camera).filter(Camera.id == cam_id).first() if cam_id else None
        loc = cam.location if cam else None
        incident_code = f"INC-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{secrets.token_hex(3).upper()}"
        inc = AccidentIncident(
            incident_code=incident_code,
            camera_id=cam_id,
            video_source_id=video.id,
            detection_event_id=det_event.id,
            status="PENDING_VERIFICATION",
            severity=result.severity,
            classification="suspected_accident",
            detection_confidence=result.detection_confidence,
            event_confidence=result.event_confidence,
            evidence_frame_count=result.evidence_frame_count,
            latitude=loc.latitude if loc else None,
            longitude=loc.longitude if loc else None,
            location_description=f"{loc.intersection or loc.address}, {loc.city}".strip(", ") if loc else "Uploaded Video Source",
            coordinate_source=loc.coordinate_source if loc else "unavailable",
            summary="; ".join(result.reasons) or "Multi-frame temporal collision anomaly detected.",
            is_synthetic_test=False,
            human_verification_required=True,
        )
        db.add(inc)
        db.flush()
        snap = capture_evidence_snapshot(
            incident_code, peak_tracks, result.peak_frame_index, peak_frame,
            result.classification, result.event_confidence,
        )
        db.add(IncidentEvidence(incident_id=inc.id, **snap))
        db.add(
            IncidentUpdate(
                incident_id=inc.id,
                author_id=current_user.id,
                update_type="status_change",
                previous_status="DETECTED",
                new_status="PENDING_VERIFICATION",
                note="Generated by video processing pipeline; awaiting human verification.",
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
            },
            recipients,
            include_external=False,
        )
        incident_id = inc.id
        await ws_manager.broadcast("alerts", "alert.created", {"alert_code": alert.alert_code, "incident_code": incident_code, "severity": inc.severity})
        await ws_manager.broadcast("incidents", "incident.created", {"id": inc.id, "incident_code": incident_code, "status": inc.status})

    db.commit()
    await ws_manager.broadcast("monitoring", "video.processed", {"video_source_id": video.id, "classification": result.classification})
    return DetectionAnalyzeResult(
        detection_event_id=det_event.id,
        incident_id=incident_id,
        incident_code=incident_code,
        classification=result.classification,
        event_confidence=result.event_confidence,
        detection_confidence=result.detection_confidence,
        evidence_frame_count=result.evidence_frame_count,
        frames_analyzed=meta.get("frames_analyzed", 0),
        vehicles_tracked=meta.get("vehicles_tracked", 0),
        anomalies_detected=result.evidence_frame_count,
        backend_used=meta.get("backend_used", "unknown"),
        summary="; ".join(result.reasons) or "Video analysis complete.",
        details=meta,
    )


@router.post("/start-monitoring", response_model=MessageResponse)
async def start_monitoring(
    payload: MonitoringControlRequest,
    request: Request,
    current_user: User = Depends(require_roles(CAMERA_MANAGE_ROLES)),
    db: Session = Depends(get_db),
):
    cam = db.query(Camera).filter(Camera.id == payload.camera_id).first()
    if not cam:
        raise HTTPException(status_code=404, detail="Camera not found")
    cam.is_monitoring = True
    cam.status = "monitoring"
    if payload.fps_target:
        cam.fps_target = payload.fps_target
    cam.last_active_at = datetime.now(timezone.utc)
    db.commit()
    record_audit_log(db, "monitoring.start", "camera", cam.id, actor_user_id=current_user.id, request=request)
    await ws_manager.broadcast("monitoring", "camera.status", {"camera_id": cam.id, "status": cam.status, "is_monitoring": True})
    return MessageResponse(message=f"Monitoring started for {cam.camera_code}")


@router.post("/stop-monitoring", response_model=MessageResponse)
async def stop_monitoring(
    payload: MonitoringControlRequest,
    request: Request,
    current_user: User = Depends(require_roles(CAMERA_MANAGE_ROLES)),
    db: Session = Depends(get_db),
):
    cam = db.query(Camera).filter(Camera.id == payload.camera_id).first()
    if not cam:
        raise HTTPException(status_code=404, detail="Camera not found")
    cam.is_monitoring = False
    cam.status = "online"
    cam.last_active_at = datetime.now(timezone.utc)
    db.commit()
    record_audit_log(db, "monitoring.stop", "camera", cam.id, actor_user_id=current_user.id, request=request)
    await ws_manager.broadcast("monitoring", "camera.status", {"camera_id": cam.id, "status": cam.status, "is_monitoring": False})
    return MessageResponse(message=f"Monitoring stopped for {cam.camera_code}")
