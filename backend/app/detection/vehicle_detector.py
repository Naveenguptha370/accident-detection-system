"""Stage 1: Extensible vehicle detector supporting YOLO (Ultralytics), OpenCV motion fallback, and explicit mock mode."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

import numpy as np

from app.core.logging_config import get_logger
from app.detection.geometry import BBox

logger = get_logger(__name__)

# COCO class IDs mapped to SentinelRoad vehicle classes
COCO_VEHICLE_CLASSES = {
    1: "bicycle",
    2: "car",
    3: "motorcycle",
    5: "bus",
    7: "truck",
}
ALLOWED_VEHICLE_CLASSES = frozenset(COCO_VEHICLE_CLASSES.values())


@dataclass
class VehicleDetection:
    """Single-frame vehicle detection output."""

    vehicle_class: str
    confidence: float
    bbox: BBox
    track_id: Optional[int] = None


class VehicleDetector:
    """Unified interface for Stage 1 vehicle detection.

    Priority in ``auto`` mode:
      1. Ultralytics YOLO pretrained weights (if ``ultralytics`` and ``torch`` installed and weights exist).
      2. OpenCV background-subtraction blob detector (if ``cv2`` installed; clearly reported as ``opencv_motion``).
      3. NumPy frame-difference fallback detector (clearly reported as ``numpy_motion`` so CI/dev works without GPU libs).
    """

    def __init__(
        self,
        backend: str = "auto",
        model_path: str = "./ai_engine/weights/yolov8n.pt",
        confidence_threshold: float = 0.35,
    ) -> None:
        self.requested_backend = backend
        self.model_path = model_path
        self.confidence_threshold = confidence_threshold
        self._yolo_model = None
        self._bg_subtractor = None
        self._prev_gray: Optional[np.ndarray] = None
        self.active_backend = self._initialize_backend()

    def _initialize_backend(self) -> str:
        if self.requested_backend in ("auto", "yolo"):
            try:
                from pathlib import Path
                from ultralytics import YOLO  # type: ignore

                if Path(self.model_path).exists():
                    self._yolo_model = YOLO(self.model_path)
                    logger.info("Loaded YOLO model from %s", self.model_path)
                    return "yolo"
                logger.info("YOLO weights not found at %s; falling back.", self.model_path)
            except Exception as exc:  # pragma: no cover - optional heavy dependency
                logger.info("YOLO backend unavailable (%s); falling back.", exc)

        if self.requested_backend in ("auto", "opencv_motion"):
            try:
                import cv2  # type: ignore

                self._bg_subtractor = cv2.createBackgroundSubtractorMOG2(
                    history=200, varThreshold=32, detectShadows=True
                )
                return "opencv_motion"
            except Exception:
                pass

        return "numpy_motion"

    def detect(self, frame: np.ndarray) -> List[VehicleDetection]:
        """Run Stage 1 vehicle detection on a single BGR/RGB HxWxC numpy frame."""
        if frame is None or frame.size == 0:
            return []

        if self.active_backend == "yolo" and self._yolo_model is not None:
            return self._detect_yolo(frame)
        if self.active_backend == "opencv_motion" and self._bg_subtractor is not None:
            return self._detect_opencv_motion(frame)
        return self._detect_numpy_motion(frame)

    def _detect_yolo(self, frame: np.ndarray) -> List[VehicleDetection]:  # pragma: no cover
        results = self._yolo_model.predict(
            source=frame, conf=self.confidence_threshold, verbose=False
        )
        detections: List[VehicleDetection] = []
        for result in results:
            boxes = getattr(result, "boxes", None)
            if boxes is None:
                continue
            for box in boxes:
                cls_id = int(box.cls[0].item())
                if cls_id not in COCO_VEHICLE_CLASSES:
                    continue
                conf = float(box.conf[0].item())
                x1, y1, x2, y2 = [float(v) for v in box.xyxy[0].tolist()]
                detections.append(
                    VehicleDetection(
                        vehicle_class=COCO_VEHICLE_CLASSES[cls_id],
                        confidence=round(conf, 4),
                        bbox=(x1, y1, x2, y2),
                    )
                )
        return detections

    def _detect_opencv_motion(self, frame: np.ndarray) -> List[VehicleDetection]:  # pragma: no cover
        import cv2  # type: ignore

        fg_mask = self._bg_subtractor.apply(frame)
        _, thresh = cv2.threshold(fg_mask, 200, 255, cv2.THRESH_BINARY)
        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        detections: List[VehicleDetection] = []
        for contour in contours:
            area = cv2.contourArea(contour)
            if area < 400:
                continue
            x, y, w, h = cv2.boundingRect(contour)
            v_class = "truck" if area > 9000 else ("bus" if area > 6500 else "car")
            conf = min(0.85, max(self.confidence_threshold, area / 12000.0))
            detections.append(
                VehicleDetection(
                    vehicle_class=v_class,
                    confidence=round(conf, 4),
                    bbox=(float(x), float(y), float(x + w), float(y + h)),
                )
            )
        return detections

    def _detect_numpy_motion(self, frame: np.ndarray) -> List[VehicleDetection]:
        """Lightweight frame-difference blob detector (non-YOLO fallback for dev/CI)."""
        if frame.ndim == 3:
            gray = frame.mean(axis=2).astype(np.float32)
        else:
            gray = frame.astype(np.float32)

        if self._prev_gray is None or self._prev_gray.shape != gray.shape:
            self._prev_gray = gray
            return []

        diff = np.abs(gray - self._prev_gray)
        self._prev_gray = gray
        mask = diff > 25.0
        ys, xs = np.where(mask)
        if xs.size < 60:
            return []

        # Partition horizontally into simple connected motion regions
        x_sorted_idx = np.argsort(xs)
        xs = xs[x_sorted_idx]
        ys = ys[x_sorted_idx]
        gaps = np.where(np.diff(xs) > 18)[0]
        splits = np.split(np.arange(xs.size), gaps + 1)

        detections: List[VehicleDetection] = []
        for idx_group in splits:
            if idx_group.size < 60:
                continue
            gx = xs[idx_group]
            gy = ys[idx_group]
            x1, x2 = float(gx.min()), float(gx.max())
            y1, y2 = float(gy.min()), float(gy.max())
            area = (x2 - x1) * (y2 - y1)
            if area < 150:
                continue
            conf = round(min(0.82, max(self.confidence_threshold, idx_group.size / 1500.0)), 4)
            v_class = "truck" if area > 8000 else ("motorcycle" if area < 900 else "car")
            detections.append(VehicleDetection(vehicle_class=v_class, confidence=conf, bbox=(x1, y1, x2, y2)))
        return detections
