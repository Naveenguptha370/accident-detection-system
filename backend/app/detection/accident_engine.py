"""Stages 3-7: Multi-frame temporal accident detection and confidence scoring engine."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Any, Deque, Dict, List, Tuple

from app.detection.geometry import angle_delta_degrees, compute_iou, normalized_center_distance
from app.detection.tracker import TrackState


@dataclass
class FrameEvidence:
    """Computed collision evidence for a single frame."""

    frame_index: int
    overlap_score: float
    proximity_score: float
    deceleration_score: float
    trajectory_change_score: float
    abrupt_stop_score: float
    frame_score: float
    involved_track_ids: List[int] = field(default_factory=list)
    reasons: List[str] = field(default_factory=list)


@dataclass
class TemporalAnalysisResult:
    """Aggregate result produced across a temporal rolling window."""

    classification: str  # normal_traffic | suspicious_movement | suspected_accident
    event_confidence: float
    detection_confidence: float
    evidence_frame_count: int
    peak_frame_index: int
    severity: str  # low | medium | high | critical
    involved_track_ids: List[int]
    reasons: List[str]
    frame_scores: List[float]


class AccidentDetectionEngine:
    """Seven-stage temporal collision analyzer.

    Explicitly avoids declaring an accident from a single isolated frame by
    requiring sustained multi-frame evidence across a configurable window.
    """

    def __init__(
        self,
        confidence_threshold: float = 0.65,
        temporal_window_frames: int = 12,
        min_consecutive_anomaly_frames: int = 3,
        overlap_iou_trigger: float = 0.18,
        deceleration_drop_threshold: float = 35.0,
        heading_change_trigger_deg: float = 42.0,
    ) -> None:
        self.confidence_threshold = confidence_threshold
        self.temporal_window_frames = temporal_window_frames
        self.min_consecutive_anomaly_frames = min_consecutive_anomaly_frames
        self.overlap_iou_trigger = overlap_iou_trigger
        self.deceleration_drop_threshold = deceleration_drop_threshold
        self.heading_change_trigger_deg = heading_change_trigger_deg
        self._window: Deque[FrameEvidence] = deque(maxlen=temporal_window_frames)

    def reset(self) -> None:
        self._window.clear()

    def analyze_frame(
        self,
        frame_index: int,
        active_tracks: List[TrackState],
    ) -> FrameEvidence:
        """Stages 3-4: Analyze relative motion, overlap, deceleration, and heading changes."""
        overlap_score = 0.0
        proximity_score = 0.0
        deceleration_score = 0.0
        trajectory_score = 0.0
        abrupt_stop_score = 0.0
        involved: set[int] = set()
        reasons: List[str] = []

        # Pairwise collision-like interaction analysis
        for i in range(len(active_tracks)):
            for j in range(i + 1, len(active_tracks)):
                a, b = active_tracks[i], active_tracks[j]
                iou = compute_iou(a.bbox, b.bbox)
                norm_dist = normalized_center_distance(a.bbox, b.bbox)

                if iou >= self.overlap_iou_trigger:
                    local_overlap = min(1.0, iou / 0.55)
                    if local_overlap > overlap_score:
                        overlap_score = local_overlap
                    involved.update({a.track_id, b.track_id})
                    reasons.append(f"High bbox overlap (IoU={iou:.2f}) between tracks #{a.track_id} and #{b.track_id}")

                if norm_dist < 0.95:
                    local_prox = min(1.0, max(0.0, (0.95 - norm_dist) / 0.70))
                    if local_prox > proximity_score:
                        proximity_score = local_prox
                    involved.update({a.track_id, b.track_id})

        # Individual vehicle abrupt kinematics analysis
        for track in active_tracks:
            if len(track.history) < 2:
                continue
            speed_drop = track.prev_speed_px_s - track.speed_px_s
            if track.prev_speed_px_s > 25.0 and speed_drop >= self.deceleration_drop_threshold:
                ratio = min(1.0, speed_drop / max(40.0, track.prev_speed_px_s))
                if ratio > deceleration_score:
                    deceleration_score = ratio
                involved.add(track.track_id)
                reasons.append(f"Sudden deceleration on track #{track.track_id} (-{speed_drop:.1f} px/s)")

            if track.prev_speed_px_s > 20.0 and track.speed_px_s > 10.0:
                h_delta = angle_delta_degrees(track.prev_heading_deg, track.heading_deg)
                if h_delta >= self.heading_change_trigger_deg:
                    ratio = min(1.0, h_delta / 110.0)
                    if ratio > trajectory_score:
                        trajectory_score = ratio
                    involved.add(track.track_id)
                    reasons.append(f"Abrupt trajectory change on track #{track.track_id} ({h_delta:.0f} deg)")

            if track.is_stopped and track.prev_speed_px_s > 20.0 and proximity_score > 0.25:
                abrupt_stop_score = max(abrupt_stop_score, 0.85)
                involved.add(track.track_id)
                reasons.append(f"Abrupt stop near another vehicle on track #{track.track_id}")

        # Weighted fusion (Stage 6 per-frame evidence)
        frame_score = (
            0.34 * overlap_score
            + 0.16 * proximity_score
            + 0.22 * deceleration_score
            + 0.16 * trajectory_score
            + 0.12 * abrupt_stop_score
        )
        # Mild synergy boost when interaction overlap coincides with kinematic anomaly
        if overlap_score > 0.25 and (deceleration_score > 0.25 or trajectory_score > 0.25 or abrupt_stop_score > 0.25):
            frame_score = min(1.0, frame_score + 0.18)

        evidence = FrameEvidence(
            frame_index=frame_index,
            overlap_score=round(overlap_score, 4),
            proximity_score=round(proximity_score, 4),
            deceleration_score=round(deceleration_score, 4),
            trajectory_change_score=round(trajectory_score, 4),
            abrupt_stop_score=round(abrupt_stop_score, 4),
            frame_score=round(min(1.0, frame_score), 4),
            involved_track_ids=sorted(involved),
            reasons=reasons[:6],
        )
        self._window.append(evidence)
        return evidence

    def evaluate_window(self, avg_detection_confidence: float = 0.0) -> TemporalAnalysisResult:
        """Stages 5-7: Aggregate rolling multi-frame evidence and classify event."""
        if not self._window:
            return TemporalAnalysisResult(
                classification="normal_traffic",
                event_confidence=0.0,
                detection_confidence=round(avg_detection_confidence, 4),
                evidence_frame_count=0,
                peak_frame_index=0,
                severity="low",
                involved_track_ids=[],
                reasons=[],
                frame_scores=[],
            )

        frame_scores = [ev.frame_score for ev in self._window]
        anomaly_cutoff = max(0.35, self.confidence_threshold * 0.6)
        anomalous = [ev for ev in self._window if ev.frame_score >= anomaly_cutoff]

        # Longest consecutive anomaly streak
        max_streak = 0
        current_streak = 0
        for ev in self._window:
            if ev.frame_score >= anomaly_cutoff:
                current_streak += 1
                max_streak = max(max_streak, current_streak)
            else:
                current_streak = 0

        peak = max(self._window, key=lambda ev: ev.frame_score)
        top_scores = sorted(frame_scores, reverse=True)[: max(1, self.min_consecutive_anomaly_frames)]
        sustained_avg = sum(top_scores) / len(top_scores)

        # Explicitly guard against single-frame spikes
        if max_streak >= self.min_consecutive_anomaly_frames:
            event_confidence = min(1.0, 0.55 * sustained_avg + 0.45 * peak.frame_score)
        else:
            event_confidence = min(0.54, sustained_avg * 0.7)

        event_confidence = round(event_confidence, 4)

        if (
            max_streak >= self.min_consecutive_anomaly_frames
            and event_confidence >= self.confidence_threshold
        ):
            classification = "suspected_accident"
        elif event_confidence >= 0.35 or len(anomalous) >= 1:
            classification = "suspicious_movement"
        else:
            classification = "normal_traffic"

        severity = self._estimate_severity(event_confidence, peak, len(anomalous))
        all_reasons: List[str] = []
        involved_ids: set[int] = set()
        for ev in anomalous:
            involved_ids.update(ev.involved_track_ids)
            for reason in ev.reasons:
                if reason not in all_reasons:
                    all_reasons.append(reason)

        return TemporalAnalysisResult(
            classification=classification,
            event_confidence=event_confidence,
            detection_confidence=round(avg_detection_confidence, 4),
            evidence_frame_count=len(anomalous),
            peak_frame_index=peak.frame_index,
            severity=severity,
            involved_track_ids=sorted(involved_ids),
            reasons=all_reasons[:8],
            frame_scores=frame_scores,
        )

    @staticmethod
    def _estimate_severity(confidence: float, peak: FrameEvidence, anomaly_frames: int) -> str:
        if confidence >= 0.85 and (peak.overlap_score >= 0.65 or anomaly_frames >= 5):
            return "critical"
        if confidence >= 0.75:
            return "high"
        if confidence >= 0.55:
            return "medium"
        return "low"

    def analyze_track_sequence(
        self,
        frame_tracks: List[List[Tuple[int, TrackState]]],
    ) -> Tuple[TemporalAnalysisResult, List[FrameEvidence]]:
        """Convenience helper for analyzing a full sequence of tracked frames."""
        self.reset()
        evidences: List[FrameEvidence] = []
        confs: List[float] = []
        for idx, tracks in enumerate(frame_tracks):
            state_list = [t for _, t in tracks]
            confs.extend([t.confidence for t in state_list])
            evidences.append(self.analyze_frame(idx, state_list))
        avg_conf = sum(confs) / len(confs) if confs else 0.0
        return self.evaluate_window(avg_detection_confidence=avg_conf), evidences
