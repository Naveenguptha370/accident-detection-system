"""Camera, CameraLocation, and VideoSource schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class CameraLocationIn(BaseModel):
    address: str = Field(default="", max_length=255)
    intersection: Optional[str] = Field(default=None, max_length=200)
    city: str = Field(default="", max_length=120)
    state: Optional[str] = Field(default=None, max_length=120)
    country: str = Field(default="", max_length=120)
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    heading_deg: Optional[float] = Field(default=None, ge=0.0, le=360.0)
    elevation_m: Optional[float] = None
    coordinate_source: Literal["fixed_config", "mobile_gps"] = "fixed_config"


class CameraLocationOut(CameraLocationIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    camera_id: int
    updated_at: datetime


class CameraCreate(BaseModel):
    camera_code: str = Field(..., min_length=3, max_length=64)
    name: str = Field(..., min_length=2, max_length=160)
    description: Optional[str] = None
    stream_type: Literal["rtsp", "http", "file", "mock"] = "rtsp"
    stream_url: str = Field(default="", max_length=1000)
    fps_target: float = Field(default=15.0, gt=0.0, le=60.0)
    resolution: str = Field(default="1280x720", max_length=32)
    location: CameraLocationIn


class CameraUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=160)
    description: Optional[str] = None
    stream_type: Optional[Literal["rtsp", "http", "file", "mock"]] = None
    stream_url: Optional[str] = Field(default=None, max_length=1000)
    status: Optional[Literal["online", "offline", "degraded", "monitoring", "error"]] = None
    fps_target: Optional[float] = Field(default=None, gt=0.0, le=60.0)
    resolution: Optional[str] = Field(default=None, max_length=32)
    location: Optional[CameraLocationIn] = None


class CameraOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    camera_code: str
    name: str
    description: Optional[str] = None
    stream_type: str
    stream_url_masked: str = ""
    status: str
    is_monitoring: bool
    fps_target: float
    resolution: str
    last_active_at: Optional[datetime] = None
    location: Optional[CameraLocationOut] = None
    created_at: datetime
    updated_at: datetime


class VideoSourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    camera_id: Optional[int] = None
    source_type: str
    filename: str
    mime_type: str
    file_size_bytes: int
    duration_sec: Optional[float] = None
    fps: Optional[float] = None
    width: Optional[int] = None
    height: Optional[int] = None
    frame_count: Optional[int] = None
    status: str
    error_message: Optional[str] = None
    processed_at: Optional[datetime] = None
    created_at: datetime


class VideoProcessRequest(BaseModel):
    video_source_id: int
    camera_id: Optional[int] = None
    confidence_threshold: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    sample_every_n_frames: int = Field(default=2, ge=1, le=30)
    max_frames: int = Field(default=120, ge=1, le=2000)


class MonitoringControlRequest(BaseModel):
    camera_id: int
    fps_target: Optional[float] = Field(default=None, gt=0.0, le=30.0)
