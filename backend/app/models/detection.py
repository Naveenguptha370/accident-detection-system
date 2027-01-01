"""DetectionEvent, DetectedVehicle, and ModelVersion ORM models."""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.base import utcnow


class ModelVersion(Base):
    __tablename__ = "model_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    version: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    architecture: Mapped[str] = mapped_column(String(80), default="yolov8n", nullable=False)
    framework: Mapped[str] = mapped_column(String(64), default="ultralytics-pytorch", nullable=False)
    weights_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    classes_json: Mapped[str] = mapped_column(
        Text, default='["car","bus","truck","motorcycle","bicycle"]', nullable=False
    )
    metrics_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    confidence_threshold: Mapped[float] = mapped_column(Float, default=0.35, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    trained_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )


class DetectionEvent(Base):
    __tablename__ = "detection_events"
    __table_args__ = (
        Index("ix_detection_events_cam_ts", "camera_id", "event_timestamp"),
        Index("ix_detection_events_classification", "classification", "confidence"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    camera_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("cameras.id", ondelete="SET NULL"), nullable=True, index=True
    )
    video_source_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("video_sources.id", ondelete="SET NULL"), nullable=True, index=True
    )
    model_version_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("model_versions.id", ondelete="SET NULL"), nullable=True
    )
    frame_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    event_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False, index=True
    )
    classification: Mapped[str] = mapped_column(
        String(40), default="normal_traffic", nullable=False
    )
    confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    vehicle_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    processing_ms: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    vehicles: Mapped[List["DetectedVehicle"]] = relationship(
        back_populates="detection_event", cascade="all, delete-orphan"
    )


class DetectedVehicle(Base):
    __tablename__ = "detected_vehicles"
    __table_args__ = (
        Index("ix_detected_vehicles_event_track", "detection_event_id", "track_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    detection_event_id: Mapped[int] = mapped_column(
        ForeignKey("detection_events.id", ondelete="CASCADE"), nullable=False, index=True
    )
    track_id: Mapped[int] = mapped_column(Integer, default=-1, nullable=False, index=True)
    vehicle_class: Mapped[str] = mapped_column(String(40), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    bbox_x1: Mapped[float] = mapped_column(Float, nullable=False)
    bbox_y1: Mapped[float] = mapped_column(Float, nullable=False)
    bbox_x2: Mapped[float] = mapped_column(Float, nullable=False)
    bbox_y2: Mapped[float] = mapped_column(Float, nullable=False)
    center_x: Mapped[float] = mapped_column(Float, nullable=False)
    center_y: Mapped[float] = mapped_column(Float, nullable=False)
    velocity_x: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    velocity_y: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    speed_px_s: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    heading_deg: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    is_stopped: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    detection_event: Mapped["DetectionEvent"] = relationship(back_populates="vehicles")
