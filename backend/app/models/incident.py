"""AccidentIncident, IncidentEvidence, and IncidentUpdate ORM models."""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.base import TimestampMixin, utcnow


class AccidentIncident(Base, TimestampMixin):
    __tablename__ = "accident_incidents"
    __table_args__ = (
        Index("ix_incidents_status_severity", "status", "severity"),
        Index("ix_incidents_detected_at", "detected_at"),
        Index("ix_incidents_lat_lon", "latitude", "longitude"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    incident_code: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    camera_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("cameras.id", ondelete="SET NULL"), nullable=True, index=True
    )
    video_source_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("video_sources.id", ondelete="SET NULL"), nullable=True
    )
    detection_event_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("detection_events.id", ondelete="SET NULL"), nullable=True
    )
    status: Mapped[str] = mapped_column(String(40), default="PENDING_VERIFICATION", nullable=False)
    severity: Mapped[str] = mapped_column(String(20), default="medium", nullable=False)
    classification: Mapped[str] = mapped_column(
        String(40), default="suspected_accident", nullable=False
    )
    detection_confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    event_confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    evidence_frame_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    location_description: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    coordinate_source: Mapped[str] = mapped_column(String(40), default="fixed_config", nullable=False)
    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    verified_by: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_by: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    resolution_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_synthetic_test: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    human_verification_required: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    evidence: Mapped[List["IncidentEvidence"]] = relationship(
        back_populates="incident", cascade="all, delete-orphan"
    )
    updates: Mapped[List["IncidentUpdate"]] = relationship(
        back_populates="incident", cascade="all, delete-orphan"
    )
    alerts: Mapped[List["EmergencyAlert"]] = relationship(
        back_populates="incident", cascade="all, delete-orphan"
    )
    assignments: Mapped[List["IncidentAssignment"]] = relationship(
        back_populates="incident", cascade="all, delete-orphan"
    )


class IncidentEvidence(Base):
    __tablename__ = "incident_evidence"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    incident_id: Mapped[int] = mapped_column(
        ForeignKey("accident_incidents.id", ondelete="CASCADE"), nullable=False, index=True
    )
    evidence_type: Mapped[str] = mapped_column(String(40), default="snapshot", nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), default="image/png", nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    sha256_hash: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    frame_index: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    captured_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    retention_expires_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    incident: Mapped["AccidentIncident"] = relationship(back_populates="evidence")


class IncidentUpdate(Base):
    __tablename__ = "incident_updates"
    __table_args__ = (
        Index("ix_incident_updates_incident_created", "incident_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    incident_id: Mapped[int] = mapped_column(
        ForeignKey("accident_incidents.id", ondelete="CASCADE"), nullable=False, index=True
    )
    author_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    update_type: Mapped[str] = mapped_column(String(40), default="note", nullable=False)
    previous_status: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    new_status: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    note: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    incident: Mapped["AccidentIncident"] = relationship(back_populates="updates")
