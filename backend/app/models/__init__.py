"""Exports all 17 SQLAlchemy ORM models for metadata registration."""

from app.models.alert import EmergencyAlert, Notification
from app.models.camera import Camera, CameraLocation, VideoSource
from app.models.detection import DetectedVehicle, DetectionEvent, ModelVersion
from app.models.incident import AccidentIncident, IncidentEvidence, IncidentUpdate
from app.models.responder import IncidentAssignment, Responder
from app.models.system import AuditLog, SystemSetting
from app.models.user import User, UserProfile

__all__ = [
    "User",
    "UserProfile",
    "Camera",
    "CameraLocation",
    "VideoSource",
    "DetectionEvent",
    "DetectedVehicle",
    "AccidentIncident",
    "IncidentEvidence",
    "EmergencyAlert",
    "Notification",
    "Responder",
    "IncidentAssignment",
    "IncidentUpdate",
    "AuditLog",
    "SystemSetting",
    "ModelVersion",
]
