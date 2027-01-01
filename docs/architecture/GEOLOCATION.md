# GPS & Coordinate Policy

- Fixed CCTV cameras always use configured coordinates (`coordinate_source=fixed_config`).
- Mobile cameras support authorized GPS metadata (`coordinate_source=mobile_gps`).
- GPS positions are never guessed or fabricated from raw video pixels.
