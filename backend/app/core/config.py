"""Application configuration loaded from environment variables."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration for the FastAPI backend and AI pipeline."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "SentinelRoad AI - Accident Detection System"
    app_env: str = "development"
    debug: bool = False
    api_prefix: str = "/api"

    # Security
    secret_key: str = Field(
        default="dev-only-secret-key-change-in-production-sentinelroad-2027",
        min_length=16,
    )
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    credential_encryption_key: str = ""
    cors_origins: str = "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173"

    # Database
    database_url: str = "sqlite:///./accident_detection.db"

    # Storage & Retention
    evidence_dir: str = "./storage/evidence"
    upload_dir: str = "./storage/uploads"
    reports_dir: str = "./storage/reports"
    max_upload_size_mb: int = 200
    video_retention_days: int = 30
    evidence_retention_days: int = 90

    # AI / Detection
    detection_backend: str = "auto"  # auto | yolo | opencv_motion | synthetic
    yolo_model_path: str = "./ai_engine/weights/yolov8n.pt"
    vehicle_confidence_threshold: float = 0.35
    accident_confidence_threshold: float = 0.65
    temporal_window_frames: int = 12
    min_consecutive_anomaly_frames: int = 3
    allow_synthetic_demo_mode: bool = True

    # Rate Limiting
    rate_limit_per_minute: int = 120

    # Notifications
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from_email: str = "alerts@sentinelroad.ai"
    smtp_use_tls: bool = True

    sms_provider: str = "mock"
    sms_api_key: str = ""
    sms_from_number: str = ""
    webhook_url: str = ""

    # Safety invariant
    require_human_verification_for_dispatch: bool = True

    @field_validator("vehicle_confidence_threshold", "accident_confidence_threshold")
    @classmethod
    def validate_probability(cls, value: float) -> float:
        if not 0.0 <= value <= 1.0:
            raise ValueError("Confidence threshold must be between 0.0 and 1.0")
        return value

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    def ensure_directories(self) -> None:
        for path_str in (self.evidence_dir, self.upload_dir, self.reports_dir):
            Path(path_str).mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    """Return cached settings singleton."""
    settings = Settings()
    settings.ensure_directories()
    return settings
