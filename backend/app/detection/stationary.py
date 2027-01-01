"""Track prolonged stopped vehicles blocking active lanes."""


def is_lane_hazard(stopped_frames: int, fps: float, min_seconds: float = 4.0) -> bool:
    return (stopped_frames / max(1.0, fps)) >= min_seconds
