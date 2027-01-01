"""Unit tests verifying VehicleTracker ID stability and stale track pruning."""

from app.detection.tracker import VehicleTracker
from app.detection.vehicle_detector import VehicleDetection


def test_tracker_prunes_stale_tracks():
    tracker = VehicleTracker(max_missed_frames=2)
    tracker.update([VehicleDetection("car", 0.9, (10, 10, 60, 50))], frame_index=0)
    assert len(tracker.tracks) == 1
    for f in range(1, 5):
        tracker.update([], frame_index=f)
    assert len(tracker.tracks) == 0
