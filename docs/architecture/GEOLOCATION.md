# GPS & Coordinate Policy

- Fixed CCTV cameras always use configured coordinates (`coordinate_source=fixed_config`).
- Mobile cameras support authorized GPS metadata (`coordinate_source=mobile_gps`).
- GPS positions are never guessed or fabricated from raw video pixels.

## Marker Legend
- Blue: Online/Monitoring Camera
- Amber: Suspected Incident (Pending Verification)
- Red: Verified / In-Progress Incident
- Green: Resolved Incident

## Tile Attribution
OpenStreetMap tile usage preserves mandatory `© OpenStreetMap contributors` attribution.

## Demo Seed Data
All seeded incidents set `is_synthetic_test=True` and carry `[DEMO]` prefixes so they are unmistakable from real camera events.

