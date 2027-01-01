"""AI detection engine unit tests: tracking, temporal collision scoring, and false-positive guard."""

from __future__ import annotations

import numpy as np

from app.detection.evaluator import evaluate_predictions
from app.detection.geometry import angle_delta_degrees, compute_iou
from app.detection.pipeline import DetectionPipeline
from app.detection.vehicle_detector import VehicleDetection, VehicleDetector


def test_geometry_iou_and_angle_delta():
    assert compute_iou((0, 0, 10, 10), (0, 0, 10, 10)) == 1.0
    assert compute_iou((0, 0, 10, 10), (20, 20, 30, 30)) == 0.0
    assert angle_delta_degrees(350, 10) == 20.0
    assert angle_delta_degrees(90, 270) == 180.0


def test_detector_numpy_fallback_detects_moving_blob():
    detector = VehicleDetector(backend="numpy_motion", confidence_threshold=0.3)
    frame1 = np.zeros((180, 320, 3), dtype=np.uint8)
    frame2 = frame1.copy()
    frame2[60:110, 100:160, :] = 220
    assert detector.detect(frame1) == []
    dets = detector.detect(frame2)
    assert len(dets) >= 1


def test_normal_traffic_not_flagged_as_accident():
    pipeline = DetectionPipeline(confidence_threshold=0.65, min_consecutive_anomaly_frames=3)
    frames = [
        [
            VehicleDetection("car", 0.92, (40 + f * 20, 100, 120 + f * 20, 150), track_id=1),
            VehicleDetection("bus", 0.89, (300 + f * 18, 220, 420 + f * 18, 290), track_id=2),
        ]
        for f in range(10)
    ]
    res, _, _ = pipeline.analyze_structured_frames(frames, fps=10.0)
    assert res.classification == "normal_traffic"
    assert res.event_confidence < 0.65


def test_single_frame_occlusion_does_not_declare_accident():
    pipeline = DetectionPipeline(confidence_threshold=0.65, min_consecutive_anomaly_frames=3)
    frames = []
    for f in range(10):
        if f == 5:
            a, b = (200, 150, 280, 200), (210, 152, 290, 202)
        else:
            a, b = (80 + f * 24, 120, 160 + f * 24, 170), (420 - f * 24, 220, 500 - f * 24, 270)
        frames.append([
            VehicleDetection("car", 0.88, a, track_id=1),
            VehicleDetection("truck", 0.86, b, track_id=2),
        ])
    res, _, _ = pipeline.analyze_structured_frames(frames, fps=10.0)
    assert res.classification != "suspected_accident"


def test_sustained_collision_raises_suspected_accident():
    pipeline = DetectionPipeline(confidence_threshold=0.65, min_consecutive_anomaly_frames=3)
    frames = []
    for f in range(10):
        if f < 4:
            a = (100 + f * 24, 150, 180 + f * 24, 200)
            b = (280 - f * 22, 152, 360 - f * 22, 202)
        else:
            a = (196, 150, 276, 200)
            b = (212, 153, 292, 203)
        frames.append([
            VehicleDetection("car", 0.94, a, track_id=1),
            VehicleDetection("car", 0.92, b, track_id=2),
        ])
    res, _, _ = pipeline.analyze_structured_frames(frames, fps=10.0)
    assert res.classification == "suspected_accident"
    assert res.event_confidence >= 0.65
    assert res.evidence_frame_count >= 3


def test_evaluation_metrics():
    metrics = evaluate_predictions([(True, True), (True, False), (False, False), (False, True)])
    assert metrics.precision == 0.5
    assert metrics.recall == 0.5
    assert metrics.f1_score == 0.5
    assert metrics.false_positive_rate == 0.5
