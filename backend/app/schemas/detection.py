"""Detection and temporal accident analysis schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class VehicleTrackInput(BaseModel):
    track_id: int
    vehicle_class: str = "car"
    confidence: float = Field(..., ge=0.0, le=1.0)
    bbox: List[float] = Field(..., min_length=4, max_length=4, description="[x1, y1, x2, y2]")


class FrameSequenceAnalyzeRequest(BaseModel):
    camera_id: Optional[int] = None
    video_source_id: Optional[int] = None
    fps: float = Field(default=15.0, gt=0.0, le=120.0)
    confidence_threshold: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    is_synthetic_test: bool = True
    frames: List[List[VehicleTrackInput]] = Field(..., min_length=1, max_length=500)


class DetectedVehicleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    track_id: int
    vehicle_class: str
    confidence: float
    bbox_x1: float
    bbox_y1: float
    bbox_x2: float
    bbox_y2: float
    center_x: float
    center_y: float
    velocity_x: float
    velocity_y: float
    speed_px_s: float
    heading_deg: float
    is_stopped: bool


class DetectionEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    camera_id: Optional[int] = None
    video_source_id: Optional[int] = None
    frame_index: int
    event_timestamp: datetime
    classification: str
    confidence: float
    vehicle_count: int
    processing_ms: float
    metadata_json: str
    vehicles: List[DetectedVehicleOut] = []


class DetectionAnalyzeResult(BaseModel):
    detection_event_id: Optional[int] = None
    incident_id: Optional[int] = None
    incident_code: Optional[str] = None
    classification: str
    event_confidence: float
    detection_confidence: float
    evidence_frame_count: int
    frames_analyzed: int
    vehicles_tracked: int
    anomalies_detected: int
    backend_used: str
    summary: str
    details: Dict[str, Any] = {}
