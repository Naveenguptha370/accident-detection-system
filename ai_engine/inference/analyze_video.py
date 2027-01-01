"""CLI inference wrapper for analyzing a local video file with SentinelRoad AI."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.detection.pipeline import DetectionPipeline  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze a video file for suspected collisions")
    parser.add_argument("video", help="Path to local video file")
    parser.add_argument("--sample-every", type=int, default=2)
    parser.add_argument("--max-frames", type=int, default=120)
    parser.add_argument("--threshold", type=float, default=0.65)
    args = parser.parse_args()

    pipeline = DetectionPipeline(confidence_threshold=args.threshold)
    result, tracks, meta, _ = pipeline.process_video_file(
        args.video, sample_every_n_frames=args.sample_every, max_frames=args.max_frames
    )
    print(json.dumps({
        "classification": result.classification,
        "event_confidence": result.event_confidence,
        "severity": result.severity,
        "evidence_frame_count": result.evidence_frame_count,
        "reasons": result.reasons,
        "peak_tracks": len(tracks),
        "meta": meta,
    }, indent=2))


if __name__ == "__main__":
    main()
