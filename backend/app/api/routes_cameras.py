"""Camera management API endpoints with encrypted RTSP credential protection."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, record_audit_log, require_roles
from app.core.roles import CAMERA_MANAGE_ROLES
from app.core.security import decrypt_stream_url, encrypt_stream_url, mask_rtsp_credentials
from app.database.session import get_db
from app.models import Camera, CameraLocation, User
from app.schemas.camera import CameraCreate, CameraLocationOut, CameraOut, CameraUpdate
from app.schemas.common import MessageResponse

router = APIRouter(prefix="/cameras", tags=["Cameras"])


def _serialize_camera(cam: Camera) -> CameraOut:
    try:
        raw_url = decrypt_stream_url(cam.stream_url_encrypted) if cam.stream_url_encrypted else ""
    except Exception:
        raw_url = ""
    return CameraOut(
        id=cam.id,
        camera_code=cam.camera_code,
        name=cam.name,
        description=cam.description,
        stream_type=cam.stream_type,
        stream_url_masked=mask_rtsp_credentials(raw_url),
        status=cam.status,
        is_monitoring=cam.is_monitoring,
        fps_target=cam.fps_target,
        resolution=cam.resolution,
        last_active_at=cam.last_active_at,
        location=CameraLocationOut.model_validate(cam.location) if cam.location else None,
        created_at=cam.created_at,
        updated_at=cam.updated_at,
    )


@router.post("", response_model=CameraOut, status_code=status.HTTP_201_CREATED)
def create_camera(
    payload: CameraCreate,
    request: Request,
    current_user: User = Depends(require_roles(CAMERA_MANAGE_ROLES)),
    db: Session = Depends(get_db),
):
    if db.query(Camera).filter(Camera.camera_code == payload.camera_code).first():
        raise HTTPException(status_code=409, detail="Camera code already exists")

    cam = Camera(
        camera_code=payload.camera_code,
        name=payload.name,
        description=payload.description,
        stream_type=payload.stream_type,
        stream_url_encrypted=encrypt_stream_url(payload.stream_url),
        status="offline",
        is_monitoring=False,
        fps_target=payload.fps_target,
        resolution=payload.resolution,
        owner_id=current_user.id,
        last_active_at=datetime.now(timezone.utc),
    )
    cam.location = CameraLocation(**payload.location.model_dump())
    db.add(cam)
    db.commit()
    db.refresh(cam)
    record_audit_log(
        db, "camera.create", "camera", cam.id, actor_user_id=current_user.id,
        request=request, details={"camera_code": cam.camera_code, "stream_type": cam.stream_type},
    )
    return _serialize_camera(cam)


@router.get("", response_model=list[CameraOut])
def list_cameras(
    status_filter: str | None = Query(default=None, alias="status"),
    search: str | None = Query(default=None),
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Camera)
    if status_filter:
        query = query.filter(Camera.status == status_filter)
    if search:
        like = f"%{search.strip()}%"
        query = query.filter(Camera.name.ilike(like) | Camera.camera_code.ilike(like))
    cams = query.order_by(Camera.id.asc()).all()
    return [_serialize_camera(c) for c in cams]


@router.get("/{camera_id}", response_model=CameraOut)
def get_camera(
    camera_id: int,
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cam = db.query(Camera).filter(Camera.id == camera_id).first()
    if not cam:
        raise HTTPException(status_code=404, detail="Camera not found")
    return _serialize_camera(cam)


@router.put("/{camera_id}", response_model=CameraOut)
def update_camera(
    camera_id: int,
    payload: CameraUpdate,
    request: Request,
    current_user: User = Depends(require_roles(CAMERA_MANAGE_ROLES)),
    db: Session = Depends(get_db),
):
    cam = db.query(Camera).filter(Camera.id == camera_id).first()
    if not cam:
        raise HTTPException(status_code=404, detail="Camera not found")

    updates = payload.model_dump(exclude_unset=True)
    if "stream_url" in updates:
        cam.stream_url_encrypted = encrypt_stream_url(updates.pop("stream_url") or "")
    loc_data = updates.pop("location", None)
    for field, value in updates.items():
        setattr(cam, field, value)
    if loc_data:
        if cam.location:
            for field, value in loc_data.items():
                setattr(cam.location, field, value)
        else:
            cam.location = CameraLocation(**loc_data)
    db.commit()
    db.refresh(cam)
    record_audit_log(db, "camera.update", "camera", cam.id, actor_user_id=current_user.id, request=request)
    return _serialize_camera(cam)


@router.delete("/{camera_id}", response_model=MessageResponse)
def delete_camera(
    camera_id: int,
    request: Request,
    current_user: User = Depends(require_roles(CAMERA_MANAGE_ROLES)),
    db: Session = Depends(get_db),
):
    cam = db.query(Camera).filter(Camera.id == camera_id).first()
    if not cam:
        raise HTTPException(status_code=404, detail="Camera not found")
    db.delete(cam)
    db.commit()
    record_audit_log(db, "camera.delete", "camera", camera_id, actor_user_id=current_user.id, request=request)
    return MessageResponse(message="Camera deleted successfully")
