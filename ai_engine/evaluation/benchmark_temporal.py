"""Benchmark script evaluating the temporal accident detection engine on labeled synthetic scenarios."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.detection.evaluator import evaluate_predictions  # noqa: E402
from app.detection.pipeline import DetectionPipeline  # noqa: E402
from app.detection.vehicle_detector import VehicleDetection  # noqa: E402


def _normal_traffic_scenario() -> list[list[VehicleDetection]]:
    frames = []
    for f in range(10):
        frames.append([
            VehicleDetection("car", 0.91, (40 + f * 22, 100, 120 + f * 22, 150), track_id=1),
            VehicleDetection("bus", 0.88, (300 + f * 18, 220, 420 + f * 18, 290), track_id=2),
        ])
    return frames


def _collision_scenario() -> list[list[VehicleDetection]]:
    frames = []
    for f in range(10):
        if f < 4:
            a = (100 + f * 24, 150, 180 + f * 24, 200)
            b = (280 - f * 22, 152, 360 - f * 22, 202)
        else:
            # Sustained overlap + abrupt stop post-impact
            a = (196, 150, 276, 200)
            b = (212, 153, 292, 203)
        frames.append([
            VehicleDetection("car", 0.93, a, track_id=1),
            VehicleDetection("car", 0.90, b, track_id=2),
        ])
    return frames


def _single_frame_occlusion_scenario() -> list[list[VehicleDetection]]:
    frames = []
    for f in range(10):
        if f == 5:
            a, b = (200, 150, 280, 200), (210, 152, 290, 202)
        else:
            a, b = (80 + f * 25, 130, 160 + f * 25, 180), (400 - f * 25, 220, 480 - f * 25, 270)
        frames.append([
            VehicleDetection("car", 0.87, a, track_id=1),
            VehicleDetection("truck", 0.86, b, track_id=2),
        ])
    return frames


def run_benchmark() -> dict:
    pipeline = DetectionPipeline(confidence_threshold=0.65, min_consecutive_anomaly_frames=3)
    scenarios = [
        ("normal_traffic", False, _normal_traffic_scenario()),
        ("head_on_collision", True, _collision_scenario()),
        ("single_frame_occlusion", False, _single_frame_occlusion_scenario()),
    ]
    pairs = []
    details = []
    for name, truth, seq in scenarios:
        res, _, meta = pipeline.analyze_structured_frames(seq, fps=10.0)
        pred = res.classification == "suspected_accident"
        pairs.append((truth, pred))
        details.append({
            "scenario": name,
            "ground_truth": truth,
            "predicted": pred,
            "classification": res.classification,
            "event_confidence": res.event_confidence,
            "evidence_frames": res.evidence_frame_count,
            "processing_ms": meta["processing_ms"],
        })
    metrics = evaluate_predictions(pairs)
    return {"metrics": metrics.__dict__, "scenarios": details, "note": "Synthetic benchmark only; validate on labeled CCTV datasets before production use."}


if __name__ == "__main__":
    print(json.dumps(run_benchmark(), indent=2))
