# 7-Stage Temporal Accident Detection Engine

1. Detect vehicles
2. Track detected vehicles across frames
3. Analyze motion and pairwise interactions
4. Identify potential collision indicators
5. Evaluate evidence over rolling multi-frame window
6. Compute weighted accident event confidence
7. Generate suspected accident event (human verification mandatory)

## Evidence Integrity
Each captured PNG snapshot stores its byte size, frame index, retention expiry, and SHA-256 hash inside `incident_evidence`.

## Classification Taxonomy
- `normal_traffic`
- `suspicious_movement`
- `suspected_accident`
- `verified_accident` (human only)
- `false_positive` (human only)

## Synthetic Benchmark
Run `python ai_engine/evaluation/benchmark_temporal.py` to verify regression behavior on baseline scenarios. Synthetic results do not replace real labeled CCTV validation.

