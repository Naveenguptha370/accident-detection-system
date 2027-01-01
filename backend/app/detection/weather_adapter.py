"""Adjust temporal thresholds under rain, fog, or night profiles."""

OFFSETS = {"clear": 0.0, "rain": 0.05, "fog": 0.08, "night": 0.04}


def adjusted_threshold(base: float, weather: str = "clear") -> float:
    return round(min(0.95, max(0.3, base + OFFSETS.get(weather.lower(), 0.0))), 3)
