"""Estimate partial occlusion risk between large and small vehicle classes."""

from app.detection.geometry import BBox, bbox_area, compute_iou


def occlusion_risk(large_box: BBox, small_box: BBox) -> float:
    if bbox_area(large_box) <= bbox_area(small_box) * 1.8:
        return 0.0
    return compute_iou(large_box, small_box)
