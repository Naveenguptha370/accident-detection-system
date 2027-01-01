"""Stage 2: Multi-object IoU + centroid vehicle tracker with velocity and heading estimation."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Deque, Dict, List, Tuple

from app.detection.geometry import BBox, bbox_center, compute_iou, euclidean_distance, heading_degrees
from app.detection.vehicle_detector import VehicleDetection


@dataclass
class TrackState:
    """History and kinematics for a single tracked vehicle."""

    track_id: int
    vehicle_class: str
    bbox: BBox
    confidence: float
    last_frame: int
    missed_frames: int = 0
    history: Deque[Tuple[int, float, float, BBox]] = field(default_factory=lambda: deque(maxlen=30))
    velocity_x: float = 0.0
    velocity_y: float = 0.0
    speed_px_s: float = 0.0
    prev_speed_px_s: float = 0.0
    heading_deg: float = 0.0
    prev_heading_deg: float = 0.0
    is_stopped: bool = False
    stopped_frames: int = 0

    @property
    def center(self) -> Tuple[float, float]:
        return bbox_center(self.bbox)


class VehicleTracker:
    """Greedy IoU + distance-gated multi-object tracker across video frames."""

    def __init__(
        self,
        iou_threshold: float = 0.25,
        max_center_distance: float = 120.0,
        max_missed_frames: int = 8,
        stop_speed_threshold: float = 8.0,
    ) -> None:
        self.iou_threshold = iou_threshold
        self.max_center_distance = max_center_distance
        self.max_missed_frames = max_missed_frames
        self.stop_speed_threshold = stop_speed_threshold
        self._next_id = 1
        self.tracks: Dict[int, TrackState] = {}

    def reset(self) -> None:
        self._next_id = 1
        self.tracks.clear()

    def update(
        self,
        detections: List[VehicleDetection],
        frame_index: int,
        fps: float = 15.0,
    ) -> List[TrackState]:
        """Associate detections with active tracks and update kinematics."""
        matched_tracks: set[int] = set()
        matched_dets: set[int] = set()

        # Pass 1: explicit track_id match (e.g., from upstream ByteTrack or structured frame stream)
        for det_idx, det in enumerate(detections):
            if det.track_id is not None and det.track_id in self.tracks:
                self._apply_update(self.tracks[det.track_id], det, frame_index, fps)
                matched_tracks.add(det.track_id)
                matched_dets.add(det_idx)

        # Pass 2: IoU + centroid proximity matching
        candidates: List[Tuple[float, int, int]] = []
        for track_id, track in self.tracks.items():
            if track_id in matched_tracks:
                continue
            for det_idx, det in enumerate(detections):
                if det_idx in matched_dets:
                    continue
                iou = compute_iou(track.bbox, det.bbox)
                dist = euclidean_distance(track.center, bbox_center(det.bbox))
                if iou >= self.iou_threshold or dist <= self.max_center_distance:
                    score = iou * 2.0 + max(0.0, 1.0 - dist / max(1.0, self.max_center_distance))
                    candidates.append((score, track_id, det_idx))

        candidates.sort(reverse=True, key=lambda item: item[0])
        for _, track_id, det_idx in candidates:
            if track_id in matched_tracks or det_idx in matched_dets:
                continue
            self._apply_update(self.tracks[track_id], detections[det_idx], frame_index, fps)
            matched_tracks.add(track_id)
            matched_dets.add(det_idx)

        # Create new tracks for unmatched detections
        for det_idx, det in enumerate(detections):
            if det_idx in matched_dets:
                continue
            track_id = det.track_id if det.track_id is not None and det.track_id not in self.tracks else self._next_id
            if track_id >= self._next_id:
                self._next_id = track_id + 1
            cx, cy = bbox_center(det.bbox)
            track = TrackState(
                track_id=track_id,
                vehicle_class=det.vehicle_class,
                bbox=det.bbox,
                confidence=det.confidence,
                last_frame=frame_index,
            )
            track.history.append((frame_index, cx, cy, det.bbox))
            self.tracks[track_id] = track
            matched_tracks.add(track_id)

        # Age unmatched tracks
        stale_ids = []
        for track_id, track in self.tracks.items():
            if track_id not in matched_tracks:
                track.missed_frames += 1
                if track.missed_frames > self.max_missed_frames:
                    stale_ids.append(track_id)
        for track_id in stale_ids:
            del self.tracks[track_id]

        return [t for t in self.tracks.values() if t.last_frame == frame_index]

    def _apply_update(
        self,
        track: TrackState,
        det: VehicleDetection,
        frame_index: int,
        fps: float,
    ) -> None:
        prev_cx, prev_cy = track.center
        prev_frame = track.last_frame
        cx, cy = bbox_center(det.bbox)
        dt_frames = max(1, frame_index - prev_frame)
        dt_sec = dt_frames / max(1.0, fps)

        vx = (cx - prev_cx) / dt_sec
        vy = (cy - prev_cy) / dt_sec
        speed = (vx**2 + vy**2) ** 0.5
        heading = heading_degrees(vx, vy) if speed > 1.0 else track.heading_deg

        track.prev_speed_px_s = track.speed_px_s
        track.prev_heading_deg = track.heading_deg
        track.velocity_x = round(vx, 3)
        track.velocity_y = round(vy, 3)
        track.speed_px_s = round(speed, 3)
        track.heading_deg = round(heading, 2)
        track.bbox = det.bbox
        track.confidence = det.confidence
        track.vehicle_class = det.vehicle_class
        track.last_frame = frame_index
        track.missed_frames = 0
        track.history.append((frame_index, cx, cy, det.bbox))

        if speed < self.stop_speed_threshold:
            track.stopped_frames += 1
            track.is_stopped = track.stopped_frames >= 2
        else:
            track.stopped_frames = 0
            track.is_stopped = False
