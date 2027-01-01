"""Geometry and motion math helpers for bounding boxes and trajectories."""

from __future__ import annotations

import math
from typing import Tuple

BBox = Tuple[float, float, float, float]


def bbox_center(bbox: BBox) -> Tuple[float, float]:
    """Return (cx, cy) center of a bounding box."""
    x1, y1, x2, y2 = bbox
    return ((x1 + x2) / 2.0, (y1 + y2) / 2.0)


def bbox_area(bbox: BBox) -> float:
    """Return non-negative area of a bounding box."""
    x1, y1, x2, y2 = bbox
    return max(0.0, x2 - x1) * max(0.0, y2 - y1)


def compute_iou(a: BBox, b: BBox) -> float:
    """Compute Intersection-over-Union (IoU) between two bounding boxes."""
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    union = bbox_area(a) + bbox_area(b) - inter
    return inter / union if union > 0 else 0.0


def euclidean_distance(p1: Tuple[float, float], p2: Tuple[float, float]) -> float:
    """Return Euclidean distance between two 2D points."""
    return math.hypot(p2[0] - p1[0], p2[1] - p1[1])


def normalized_center_distance(a: BBox, b: BBox) -> float:
    """Return center distance normalized by average diagonal length of both boxes."""
    ca = bbox_center(a)
    cb = bbox_center(b)
    diag_a = math.hypot(max(1.0, a[2] - a[0]), max(1.0, a[3] - a[1]))
    diag_b = math.hypot(max(1.0, b[2] - b[0]), max(1.0, b[3] - b[1]))
    avg_diag = (diag_a + diag_b) / 2.0
    return euclidean_distance(ca, cb) / max(1.0, avg_diag)


def heading_degrees(vx: float, vy: float) -> float:
    """Compute movement heading angle in degrees [0, 360)."""
    if abs(vx) < 1e-6 and abs(vy) < 1e-6:
        return 0.0
    return (math.degrees(math.atan2(vy, vx)) + 360.0) % 360.0


def angle_delta_degrees(h1: float, h2: float) -> float:
    """Return shortest angular difference between two headings in [0, 180]."""
    diff = abs(h1 - h2) % 360.0
    return diff if diff <= 180.0 else 360.0 - diff
