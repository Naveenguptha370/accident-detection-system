# AI Vehicle Detection

## Class Mapping (COCO Subset)
- `1`: bicycle
- `2`: car
- `3`: motorcycle
- `5`: bus
- `7`: truck

## Backends
1. Ultralytics YOLO (`yolo`)
2. OpenCV MOG2 background subtraction (`opencv_motion`)
3. NumPy frame-difference fallback (`numpy_motion`)
