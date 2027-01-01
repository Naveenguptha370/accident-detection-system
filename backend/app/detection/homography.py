"""Pydantic schema describing optional pixel-to-meter homography mapping."""

from pydantic import BaseModel, Field


class HomographyCalibration(BaseModel):
    camera_id: int
    matrix_3x3: list[list[float]] = Field(..., min_length=3, max_length=3)
    meters_per_pixel_hint: float = Field(default=0.05, gt=0.0)
