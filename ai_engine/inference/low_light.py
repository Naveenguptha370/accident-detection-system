"""Low-light luminance enhancement prior to vehicle detection."""

import numpy as np


def apply_gamma(frame: np.ndarray, gamma: float = 1.35) -> np.ndarray:
    norm = np.clip(frame.astype(np.float32) / 255.0, 0.0, 1.0)
    return (np.power(norm, 1.0 / gamma) * 255.0).astype(np.uint8)
