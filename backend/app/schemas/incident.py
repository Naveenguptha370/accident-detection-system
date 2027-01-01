"""Incident, Alert, Responder, and Notification schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

IncidentStatus = Literal[
    "DETECTED",
    "PENDING_VERIFICATION",
    "VERIFIED",
    "RESPONDER_ASSIGNED",
    "IN_PROGRESS",
    "RESOLVED",
    "FALSE_POSITIVE",
]


class IncidentEvidenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    evidence_type: str
    file_path: str
    mime_type: str
    file_size_bytes: int
    sha256_hash: str
    frame_index: Optional[int] = None
    captured_at: datetime


class IncidentUpdateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    author_id: Optional[int] = None
    update_type: str
    previous_status: Optional[str] = None
    new_status: Optional[str] = None
    note: str
    created_at: datetime


class IncidentAssignmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    incident_id: int
    responder_id: int
    assignment_status: str
    assigned_at: datetime
    accepted_at: Optional[datetime] = None
    arrived_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    notes: Optional[str] = None


class IncidentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    incident_code: str
    camera_id: Optional[int] = None
    video_source_id: Optional[int] = None
    detection_event_id: Optional[int] = None
    status: str
    severity: str
    classification: str
    detection_confidence: float
    event_confidence: float
    evidence_frame_count: int
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    location_description: str
    coordinate_source: str
    detected_at: datetime
    verified_at: Optional[datetime] = None
    verified_by: Optional[int] = None
    resolved_at: Optional[datetime] = None
    resolved_by: Optional[int] = None
    summary: str
    resolution_notes: Optional[str] = None
    is_synthetic_test: bool
    human_verification_required: bool
    created_at: datetime
    updated_at: datetime
    evidence: list[IncidentEvidenceOut] = []
    updates: list[IncidentUpdateOut] = []
    assignments: list[IncidentAssignmentOut] = []


class IncidentVerifyRequest(BaseModel):
    note: str = Field(default="Verified by authorized operator after evidence review.", max_length=1000)
    severity: Optional[Literal["low", "medium", "high", "critical"]] = None
    notify_external: bool = False


class IncidentRejectRequest(BaseModel):
    reason: str = Field(default="Marked as false positive after review.", max_length=1000)


class IncidentStatusUpdateRequest(BaseModel):
    status: IncidentStatus
    note: str = Field(default="", max_length=1000)
    resolution_notes: Optional[str] = Field(default=None, max_length=2000)


class IncidentAssignRequest(BaseModel):
    responder_id: int
    notes: str = Field(default="Dispatched via command center.", max_length=1000)


class ResponderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    unit_code: str
    unit_type: str
    availability_status: str
    current_latitude: Optional[float] = None
    current_longitude: Optional[float] = None
    phone: Optional[str] = None
    radio_channel: Optional[str] = None
    active_incident_count: int


class AssignmentActionRequest(BaseModel):
    status: Literal["accepted", "declined", "en_route", "arrived", "completed"]
    note: str = Field(default="", max_length=1000)
    resolution_report: Optional[str] = Field(default=None, max_length=2000)


class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    alert_code: str
    incident_id: int
    severity: str
    status: str
    title: str
    message: str
    requires_human_confirmation: bool
    acknowledged_by: Optional[int] = None
    acknowledged_at: Optional[datetime] = None
    escalated_at: Optional[datetime] = None
    escalation_level: int
    created_at: datetime


class AlertAcknowledgeRequest(BaseModel):
    note: str = Field(default="Acknowledged by operator.", max_length=500)


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    alert_id: Optional[int] = None
    incident_id: Optional[int] = None
    recipient_user_id: Optional[int] = None
    channel: str
    destination: str
    status: str
    subject: str
    payload_json: str
    sent_at: Optional[datetime] = None
    read_at: Optional[datetime] = None
    created_at: datetime
