"""Responder and IncidentAssignment ORM models."""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.base import TimestampMixin, utcnow


class Responder(Base, TimestampMixin):
    __tablename__ = "responders"
    __table_args__ = (
        Index("ix_responders_status_type", "availability_status", "unit_type"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    unit_code: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    unit_type: Mapped[str] = mapped_column(String(40), default="traffic_unit", nullable=False)
    availability_status: Mapped[str] = mapped_column(String(32), default="available", nullable=False)
    current_latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    current_longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    radio_channel: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    active_incident_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    user: Mapped["User"] = relationship(back_populates="responder")
    assignments: Mapped[List["IncidentAssignment"]] = relationship(
        back_populates="responder", cascade="all, delete-orphan"
    )


class IncidentAssignment(Base):
    __tablename__ = "incident_assignments"
    __table_args__ = (
        Index("ix_assignments_incident_responder", "incident_id", "responder_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    incident_id: Mapped[int] = mapped_column(
        ForeignKey("accident_incidents.id", ondelete="CASCADE"), nullable=False, index=True
    )
    responder_id: Mapped[int] = mapped_column(
        ForeignKey("responders.id", ondelete="CASCADE"), nullable=False, index=True
    )
    assigned_by: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    assignment_status: Mapped[str] = mapped_column(String(32), default="assigned", nullable=False)
    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    accepted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    arrived_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    incident: Mapped["AccidentIncident"] = relationship(back_populates="assignments")
    responder: Mapped["Responder"] = relationship(back_populates="assignments")
