"""Export trained YOLO weights to ONNX format."""

from pathlib import Path


def export_to_onnx(weights_path: str, imgsz: int = 640) -> Path:
    from ultralytics import YOLO  # type: ignore
    model = YOLO(weights_path)
    out = model.export(format="onnx", imgsz=imgsz, simplify=True)
    return Path(out)
