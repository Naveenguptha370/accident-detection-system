"""Region-of-interest mask utility to exclude irrelevant sidewalks/sky."""

import numpy as np


def apply_rect_roi(frame: np.ndarray, y_min_ratio: float = 0.25) -> np.ndarray:
    masked = frame.copy()
    cutoff = int(frame.shape[0] * y_min_ratio)
    masked[:cutoff] = 0
    return masked
