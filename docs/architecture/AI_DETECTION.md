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

## Confidence Separation
- **Detection confidence:** probability that an object detector bounding box is a vehicle.
- **Event confidence:** temporal fusion score across consecutive frames indicating collision likelihood.

## Limitations
A basic object detector alone cannot reliably identify road collisions. Always pair detection with multi-frame trajectory analysis and evaluate on labeled real-world datasets before deployment.

