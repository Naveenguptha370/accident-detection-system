"""Custom YOLO fine-tuning entrypoint (requires ultralytics + labeled dataset)."""

from __future__ import annotations

import argparse
from pathlib import Path


def train_model(config_path: str, epochs: int | None = None, device: str = "cpu") -> None:
    """Launch Ultralytics YOLO fine-tuning when dependencies and dataset are available."""
    cfg = Path(config_path)
    if not cfg.exists():
        raise FileNotFoundError(f"Training config not found: {config_path}")
    try:
        from ultralytics import YOLO  # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            "Install optional ML dependencies first: pip install torch ultralytics opencv-python-headless"
        ) from exc

    model = YOLO("yolov8n.pt")
    kwargs = {"data": str(Path("ai_engine/datasets/accident_dataset.yaml")), "device": device}
    if epochs:
        kwargs["epochs"] = epochs
    model.train(**kwargs)


def main() -> None:
    parser = argparse.ArgumentParser(description="Fine-tune YOLO for SentinelRoad AI")
    parser.add_argument("--config", default="ai_engine/training/train_config.yaml")
    parser.add_argument("--epochs", type=int, default=None)
    parser.add_argument("--device", default="cpu")
    args = parser.parse_args()
    train_model(args.config, args.epochs, args.device)


if __name__ == "__main__":
    main()
