"""End-to-end backend lifecycle tests: detection -> incident -> verify -> assign -> resolve -> report."""

from __future__ import annotations

from conftest import auth_headers


def test_full_incident_lifecycle(client):
    admin = auth_headers(client, "admin@sentinelroad.ai", "Admin@1234")
    cams = client.get("/api/cameras", headers=admin).json()
    cam_id = cams[0]["id"]

    # 1. Analyze collision sequence -> creates suspected incident & alert
    frames = [
        [
            {"track_id": 1, "vehicle_class": "car", "confidence": 0.94, "bbox": [100 + f * 24, 150, 180 + f * 24, 200] if f < 4 else [196, 150, 276, 200]},
            {"track_id": 2, "vehicle_class": "car", "confidence": 0.92, "bbox": [280 - f * 22, 152, 360 - f * 22, 202] if f < 4 else [212, 153, 292, 203]},
        ]
        for f in range(10)
    ]
    det = client.post(
        "/api/detection/analyze",
        headers=admin,
        json={"camera_id": cam_id, "fps": 10, "is_synthetic_test": True, "frames": frames},
    )
    assert det.status_code == 200, det.text
    result = det.json()
    assert result["classification"] == "suspected_accident"
    inc_id = result["incident_id"]
    assert inc_id is not None

    # 2. Cannot assign responder before human verification
    responders = client.get("/api/responders", headers=admin).json()
    resp_id = responders[0]["id"]
    blocked = client.post(f"/api/incidents/{inc_id}/assign", headers=admin, json={"responder_id": resp_id})
    assert blocked.status_code == 400

    # 3. Verify incident (human-in-the-loop)
    verified = client.post(f"/api/incidents/{inc_id}/verify", headers=admin, json={"note": "Confirmed on feed", "notify_external": True})
    assert verified.status_code == 200
    assert verified.json()["status"] == "VERIFIED"

    # 4. Assign responder
    assigned = client.post(f"/api/incidents/{inc_id}/assign", headers=admin, json={"responder_id": resp_id})
    assert assigned.status_code == 200
    assert assigned.json()["status"] == "RESPONDER_ASSIGNED"
    assignment_id = assigned.json()["assignments"][-1]["id"]

    # 5. Responder accepts and resolves
    r_headers = auth_headers(client, "responder@sentinelroad.ai", "Responder@1234")
    accept = client.post(f"/api/responders/assignments/{assignment_id}/action", headers=r_headers, json={"status": "accepted"})
    assert accept.status_code == 200
    done = client.post(f"/api/responders/assignments/{assignment_id}/action", headers=r_headers, json={"status": "completed", "resolution_report": "Cleared safely"})
    assert done.status_code == 200
    assert done.json()["incident_status"] == "RESOLVED"

    # 6. Export privacy-aware report
    report = client.get(f"/api/incidents/{inc_id}/report", headers=admin)
    assert report.status_code == 200
    assert "privacy_notice" in report.json()

    # 7. Dashboard & analytics respond cleanly
    dash = client.get("/api/dashboard/admin", headers=admin)
    assert dash.status_code == 200
    analytics = client.get("/api/dashboard/analytics", headers=admin)
    assert analytics.status_code == 200
