"""End-to-end detection pipeline combining detector, tracker, temporal engine, and evidence capture."""

from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw

from app.core.config import get_settings
from app.core.logging_config import get_logger
from app.detection.accident_engine import AccidentDetectionEngine, TemporalAnalysisResult
from app.detection.tracker import TrackState, VehicleTracker
from app.detection.vehicle_detector import VehicleDetection, VehicleDetector

logger = get_logger(__name__)


def capture_evidence_snapshot(
    incident_code: str,
    tracks: List[TrackState],
    frame_index: int,
    frame: Optional[np.ndarray] = None,
    classification: str = "suspected_accident",
    event_confidence: float = 0.0,
) -> Dict[str, Any]:
    """Generate and persist an annotated PNG incident snapshot with SHA-256 integrity hash."""
    settings = get_settings()
    evidence_dir = Path(settings.evidence_dir)
    evidence_dir.mkdir(parents=True, exist_ok=True)
    file_path = evidence_dir / f"{incident_code}_frame_{frame_index}.png"

    if frame is not None and frame.size > 0 and frame.ndim >= 2:
        if frame.ndim == 2:
            img = Image.fromarray(frame.astype(np.uint8)).convert("RGB")
        else:
            img = Image.fromarray(frame.astype(np.uint8)).convert("RGB")
    else:
        img = Image.new("RGB", (640, 360), color=(18, 24, 38))
        draw_bg = ImageDraw.Draw(img)
        draw_bg.rectangle([(0, 120), (640, 260)], fill=(38, 45, 62))
        for x in range(20, 640, 60):
            draw_bg.rectangle([(x, 188), (x + 30, 193)], fill=(203, 213, 225))

    draw = ImageDraw.Draw(img)
    for t in tracks:
        x1, y1, x2, y2 = [int(v) for v in t.bbox]
        color = (239, 68, 68) if classification == "suspected_accident" else (245, 158, 11)
        draw.rectangle([(x1, y1), (x2, y2)], outline=color, width=3)
        draw.text((x1 + 2, max(0, y1 - 14)), f"#{t.track_id} {t.vehicle_class} {t.confidence:.2f}", fill=(255, 255, 255))

    banner = f"{incident_code} | {classification.upper()} | conf={event_confidence:.2f} | frame={frame_index}"
    draw.rectangle([(0, 0), (img.width, 26)], fill=(15, 23, 42))
    draw.text((8, 6), banner, fill=(248, 113, 113) if classification == "suspected_accident" else (251, 191, 36))
    img.save(file_path, format="PNG")

    raw = file_path.read_bytes()
    return {
        "evidence_type": "annotated_frame",
        "file_path": str(file_path),
        "mime_type": "image/png",
        "file_size_bytes": len(raw),
        "sha256_hash": hashlib.sha256(raw).hexdigest(),
        "frame_index": frame_index,
        "retention_expires_at": datetime.now(timezone.utc) + timedelta(days=settings.evidence_retention_days),
    }


class DetectionPipeline:
    """Coordinates vehicle detection, tracking, and multi-frame accident analysis."""

    def __init__(
        self,
        confidence_threshold: Optional[float] = None,
        temporal_window_frames: Optional[int] = None,
        min_consecutive_anomaly_frames: Optional[int] = None,
    ) -> None:
        settings = get_settings()
        self.detector = VehicleDetector(
            backend=settings.detection_backend,
            model_path=settings.yolo_model_path,
            confidence_threshold=settings.vehicle_confidence_threshold,
        )
        self.tracker = VehicleTracker()
        self.engine = AccidentDetectionEngine(
            confidence_threshold=confidence_threshold or settings.accident_confidence_threshold,
            temporal_window_frames=temporal_window_frames or settings.temporal_window_frames,
            min_consecutive_anomaly_frames=min_consecutive_anomaly_frames or settings.min_consecutive_anomaly_frames,
        )

    def analyze_structured_frames(
        self,
        frames: List[List[VehicleDetection]],
        fps: float = 15.0,
    ) -> Tuple[TemporalAnalysisResult, List[TrackState], Dict[str, Any]]:
        """Analyze a sequence of per-frame vehicle detections (real or benchmark input)."""
        start = time.perf_counter()
        self.tracker.reset()
        self.engine.reset()
        all_confs: List[float] = []
        peak_tracks: List[TrackState] = []
        peak_score = -1.0
        unique_tracks: set[int] = set()
        best_result: Optional[TemporalAnalysisResult] = None

        for frame_idx, dets in enumerate(frames):
            active = self.tracker.update(dets, frame_idx, fps=fps)
            unique_tracks.update(t.track_id for t in active)
            all_confs.extend(t.confidence for t in active)
            ev = self.engine.analyze_frame(frame_idx, active)
            if ev.frame_score >= peak_score:
                peak_score = ev.frame_score
                peak_tracks = [t for t in active]
            avg_conf = sum(all_confs) / len(all_confs) if all_confs else 0.0
            candidate = self.engine.evaluate_window(avg_detection_confidence=avg_conf)
            if best_result is None or candidate.event_confidence > best_result.event_confidence:
                best_result = candidate

        avg_conf = sum(all_confs) / len(all_confs) if all_confs else 0.0
        result = best_result or self.engine.evaluate_window(avg_detection_confidence=avg_conf)
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        meta = {
            "frames_analyzed": len(frames),
            "vehicles_tracked": len(unique_tracks),
            "processing_ms": round(elapsed_ms, 2),
            "backend_used": self.detector.active_backend,
        }
        return result, peak_tracks, meta

    def process_video_file(
        self,
        video_path: str,
        sample_every_n_frames: int = 2,
        max_frames: int = 120,
    ) -> Tuple[TemporalAnalysisResult, List[TrackState], Dict[str, Any], Optional[np.ndarray]]:
        """Extract frames from a video file using OpenCV VideoCapture when available."""
        path = Path(video_path)
        if not path.exists():
            raise FileNotFoundError(f"Video file not found: {video_path}")

        try:
            import cv2  # type: ignore
        except ImportError:
            logger.warning("OpenCV (cv2) not installed; returning diagnostic metadata without decoding frames.")
            empty = TemporalAnalysisResult(
                classification="normal_traffic",
                event_confidence=0.0,
                detection_confidence=0.0,
                evidence_frame_count=0,
                peak_frame_index=0,
                severity="low",
                involved_track_ids=[],
                reasons=["OpenCV not installed in lightweight runtime; install opencv-python-headless for frame decoding."],
                frame_scores=[],
            )
            return empty, [], {
                "frames_analyzed": 0,
                "vehicles_tracked": 0,
                "processing_ms": 0.0,
                "backend_used": "unavailable_no_opencv",
                "metadata_note": "Video uploaded and stored safely; install full CV dependencies to decode frames.",
            }, None

        cap = cv2.VideoCapture(str(path))
        if not cap.isOpened():
            raise RuntimeError(f"Unable to open video source: {path.name}")

        fps = float(cap.get(cv2.CAP_PROP_FPS) or 15.0)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)

        self.tracker.reset()
        self.engine.reset()
        start = time.perf_counter()
        analyzed = 0
        frame_idx = 0
        all_confs: List[float] = []
        unique_tracks: set[int] = set()
        peak_score = -1.0
        peak_tracks: List[TrackState] = []
        peak_frame: Optional[np.ndarray] = None
        best_result: Optional[TemporalAnalysisResult] = None

        try:
            while analyzed < max_frames:
                ret, frame = cap.read()
                if not ret:
                    break
                if frame_idx % sample_every_n_frames == 0:
                    dets = self.detector.detect(frame)
                    active = self.tracker.update(dets, frame_idx, fps=fps / max(1, sample_every_n_frames))
                    unique_tracks.update(t.track_id for t in active)
                    all_confs.extend(t.confidence for t in active)
                    ev = self.engine.analyze_frame(frame_idx, active)
                    if ev.frame_score >= peak_score:
                        peak_score = ev.frame_score
                        peak_tracks = list(active)
                        peak_frame = frame.copy()
                    avg_conf = sum(all_confs) / len(all_confs) if all_confs else 0.0
                    cand = self.engine.evaluate_window(avg_detection_confidence=avg_conf)
                    if best_result is None or cand.event_confidence > best_result.event_confidence:
                        best_result = cand
                    analyzed += 1
                frame_idx += 1
        finally:
            cap.release()

        elapsed_ms = (time.perf_counter() - start) * 1000.0
        result = best_result or self.engine.evaluate_window(0.0)
        meta = {
            "frames_analyzed": analyzed,
            "total_frames": total_frames,
            "fps": round(fps, 2),
            "width": width,
            "height": height,
            "duration_sec": round(total_frames / fps, 2) if fps > 0 else 0.0,
            "vehicles_tracked": len(unique_tracks),
            "processing_ms": round(elapsed_ms, 2),
            "backend_used": self.detector.active_backend,
        }
        return result, peak_tracks, meta, peak_frame
