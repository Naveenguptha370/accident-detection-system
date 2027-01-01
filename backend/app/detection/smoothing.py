"""EMA smoothing filter for noisy bounding box velocities."""


class EMASmoother:
    def __init__(self, alpha: float = 0.4) -> None:
        self.alpha = alpha
        self._state: dict[int, float] = {}

    def update(self, key: int, value: float) -> float:
        prev = self._state.get(key, value)
        smoothed = self.alpha * value + (1.0 - self.alpha) * prev
        self._state[key] = smoothed
        return smoothed
