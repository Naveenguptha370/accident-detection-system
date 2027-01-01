"""Camera registration, RTSP masking, and video upload tests."""

from __future__ import annotations

import io

from conftest import auth_headers


def test_camera_crud_and_rtsp_credential_masking(client):
    headers = auth_headers(client)
    create = client.post(
        "/api/cameras",
        headers=headers,
        json={
            "camera_code": "CAM-TEST-900",
            "name": "Test Highway Gate",
            "stream_type": "rtsp",
            "stream_url": "rtsp://secretuser:secretpass@192.0.2.55:554/live",
            "location": {
                "address": "NH-44 Km 12",
                "city": "Hyderabad",
                "latitude": 17.46,
                "longitude": 78.39,
                "coordinate_source": "fixed_config",
            },
        },
    )
    assert create.status_code == 201, create.text
    cam = create.json()
    assert "secretpass" not in cam["stream_url_masked"]
    assert "secretuser" not in cam["stream_url_masked"]
    assert "***:***" in cam["stream_url_masked"]

    cam_id = cam["id"]
    start = client.post("/api/video/start-monitoring", headers=headers, json={"camera_id": cam_id})
    assert start.status_code == 200
    stop = client.post("/api/video/stop-monitoring", headers=headers, json={"camera_id": cam_id})
    assert stop.status_code == 200

    updated = client.put(f"/api/cameras/{cam_id}", headers=headers, json={"name": "Test Highway Gate v2"})
    assert updated.status_code == 200
    assert updated.json()["name"] == "Test Highway Gate v2"

    deleted = client.delete(f"/api/cameras/{cam_id}", headers=headers)
    assert deleted.status_code == 200


def test_video_upload_validation(client):
    headers = auth_headers(client)
    bad = client.post(
        "/api/video/upload",
        headers=headers,
        files={"file": ("malware.exe", io.BytesIO(b"MZ"), "application/octet-stream")},
    )
    assert bad.status_code == 400

    good = client.post(
        "/api/video/upload",
        headers=headers,
        files={"file": ("test_clip.mp4", io.BytesIO(b"0" * 256), "video/mp4")},
    )
    assert good.status_code == 201, good.text
    assert good.json()["filename"] == "test_clip.mp4"
