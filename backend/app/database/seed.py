"""Database seeding utility for local development and clearly labeled demo records."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.roles import UserRole
from app.core.security import encrypt_stream_url, hash_password
from app.models import (
    AccidentIncident,
    AuditLog,
    Camera,
    CameraLocation,
    EmergencyAlert,
    IncidentAssignment,
    IncidentUpdate,
    ModelVersion,
    Notification,
    Responder,
    SystemSetting,
    User,
    UserProfile,
)


def seed_database(db: Session) -> dict[str, int]:
    """Seed initial accounts, cameras, responders, model metadata, and clearly labeled demo incidents."""
    created = {"users": 0, "cameras": 0, "incidents": 0, "settings": 0}

    if db.query(User).count() == 0:
        seed_users = [
            ("admin@sentinelroad.ai", "admin", "Admin@1234", UserRole.ADMIN, "Aarav Mehta", "ADM-001", "Command Center"),
            ("operator@sentinelroad.ai", "operator", "Operator@1234", UserRole.OPERATOR, "Maya Rao", "OPR-102", "Traffic Monitoring"),
            ("police@sentinelroad.ai", "traffic_police", "Police@1234", UserRole.TRAFFIC_POLICE, "Inspector Vikram Nair", "POL-214", "Highway Patrol"),
            ("responder@sentinelroad.ai", "responder1", "Responder@1234", UserRole.RESPONDER, "Dr. Ananya Sharma", "EMS-305", "Emergency Medical Unit"),
        ]
        user_objs: dict[str, User] = {}
        for email, username, password, role, full_name, badge, dept in seed_users:
            user = User(
                email=email,
                username=username,
                hashed_password=hash_password(password),
                role=role.value,
                is_active=True,
                is_verified=True,
            )
            user.profile = UserProfile(
                full_name=full_name,
                badge_number=badge,
                department=dept,
                phone="+91-90000-00001",
                theme_preference="dark",
                notification_preferences=json.dumps({"in_app": True, "email": True, "sms": False}),
            )
            db.add(user)
            db.flush()
            user_objs[username] = user
            created["users"] += 1

        responder = Responder(
            user_id=user_objs["responder1"].id,
            unit_code="EMS-ALPHA-1",
            unit_type="ambulance",
            availability_status="available",
            current_latitude=17.4412,
            current_longitude=78.3915,
            phone="+91-90000-11223",
            radio_channel="CH-4",
            active_incident_count=0,
        )
        db.add(responder)
        db.flush()

    if db.query(ModelVersion).count() == 0:
        db.add(
            ModelVersion(
                name="YOLOv8n Traffic Baseline",
                version="yolov8n-traffic-v1.0",
                architecture="yolov8n",
                framework="ultralytics-pytorch",
                weights_path="./ai_engine/weights/yolov8n.pt",
                classes_json=json.dumps(["car", "bus", "truck", "motorcycle", "bicycle"]),
                metrics_json=json.dumps({"note": "Pretrained COCO vehicle subset; custom collision dataset pending"}),
                confidence_threshold=0.35,
                is_active=True,
                notes="Initial vehicle detection baseline paired with multi-frame temporal collision engine.",
            )
        )

    if db.query(SystemSetting).count() == 0:
        defaults = [
            ("accident_confidence_threshold", 0.65, "detection", "Minimum event confidence to flag suspected accident"),
            ("vehicle_confidence_threshold", 0.35, "detection", "Minimum object detector confidence for vehicle tracks"),
            ("temporal_window_frames", 12, "detection", "Rolling frame window for collision trajectory analysis"),
            ("min_consecutive_anomaly_frames", 3, "detection", "Minimum consecutive anomalous frames required"),
            ("require_human_verification_for_dispatch", True, "safety", "Mandatory human confirmation before external dispatch"),
            ("video_retention_days", 30, "retention", "Retention policy for uploaded video clips"),
            ("evidence_retention_days", 90, "retention", "Retention policy for captured incident snapshots"),
        ]
        for key, value, category, desc in defaults:
            db.add(
                SystemSetting(
                    key=key,
                    value_json=json.dumps(value),
                    category=category,
                    description=desc,
                )
            )
            created["settings"] += 1

    if db.query(Camera).count() == 0:
        now = datetime.now(timezone.utc)
        cameras_seed = [
            ("CAM-HYD-001", "HITEC City Junction North", "rtsp", "rtsp://demo:demo@192.0.2.10:554/stream1", "online", True, "HITEC City Main Rd", "Cyber Towers Junction", "Hyderabad", 17.4504, 78.3808),
            ("CAM-HYD-002", "Gachibowli Flyover East", "rtsp", "rtsp://demo:demo@192.0.2.11:554/stream1", "online", True, "ORR Service Rd", "Gachibowli Flyover", "Hyderabad", 17.4401, 78.3489),
            ("CAM-HYD-003", "Jubilee Hills Checkpost", "http", "https://example.invalid/streams/jubilee.m3u8", "degraded", False, "Road No. 36", "Jubilee Checkpost", "Hyderabad", 17.4326, 78.4071),
            ("CAM-HYD-004", "Banjara Hills Road 12", "file", "file:///storage/uploads/sample_traffic.mp4", "offline", False, "Road No. 12", "KBR Park Gate", "Hyderabad", 17.4198, 78.4310),
        ]
        cam_objs = []
        for code, name, stype, url, status, is_mon, addr, inter, city, lat, lon in cameras_seed:
            cam = Camera(
                camera_code=code,
                name=name,
                stream_type=stype,
                stream_url_encrypted=encrypt_stream_url(url),
                status=status,
                is_monitoring=is_mon,
                last_active_at=now if status == "online" else now - timedelta(hours=2),
            )
            cam.location = CameraLocation(
                address=addr,
                intersection=inter,
                city=city,
                state="Telangana",
                country="India",
                latitude=lat,
                longitude=lon,
                coordinate_source="fixed_config",
            )
            db.add(cam)
            db.flush()
            cam_objs.append(cam)
            created["cameras"] += 1

        # Clearly labeled synthetic demo incidents for initial dashboard exploration
        if db.query(AccidentIncident).count() == 0 and cam_objs:
            admin = db.query(User).filter(User.username == "admin").first()
            responder = db.query(Responder).first()
            demo_incidents = [
                ("INC-DEMO-001", cam_objs[0], "PENDING_VERIFICATION", "high", 0.89, 0.78, "suspected_accident", 17.4504, 78.3808, "Cyber Towers Junction, HITEC City", "Demo synthetic event: sudden deceleration and high bbox overlap across 5 consecutive frames.", 4),
                ("INC-DEMO-002", cam_objs[1], "VERIFIED", "critical", 0.92, 0.86, "verified_accident", 17.4401, 78.3489, "Gachibowli Flyover East", "Demo synthetic event: two-vehicle side-impact trajectory change verified by operator.", 18),
                ("INC-DEMO-003", cam_objs[2], "RESOLVED", "medium", 0.81, 0.69, "verified_accident", 17.4326, 78.4071, "Jubilee Hills Checkpost", "Demo synthetic event: minor fender-bender cleared and lane reopened.", 42),
                ("INC-DEMO-004", cam_objs[0], "FALSE_POSITIVE", "low", 0.74, 0.66, "false_positive", 17.4504, 78.3808, "Cyber Towers Junction, HITEC City", "Demo synthetic event: bus occlusion temporarily triggered proximity heuristic.", 70),
            ]
            for code, cam, status, sev, dconf, econf, cls, lat, lon, loc, summary, hrs_ago in demo_incidents:
                ts = now - timedelta(hours=hrs_ago)
                inc = AccidentIncident(
                    incident_code=code,
                    camera_id=cam.id,
                    status=status,
                    severity=sev,
                    classification=cls,
                    detection_confidence=dconf,
                    event_confidence=econf,
                    evidence_frame_count=5,
                    latitude=lat,
                    longitude=lon,
                    location_description=loc,
                    coordinate_source="fixed_config",
                    detected_at=ts,
                    verified_at=ts + timedelta(minutes=3) if status in ("VERIFIED", "RESOLVED", "FALSE_POSITIVE") else None,
                    verified_by=admin.id if admin and status in ("VERIFIED", "RESOLVED", "FALSE_POSITIVE") else None,
                    resolved_at=ts + timedelta(minutes=35) if status == "RESOLVED" else None,
                    resolved_by=admin.id if admin and status == "RESOLVED" else None,
                    summary=summary,
                    resolution_notes="Resolved during demo simulation." if status == "RESOLVED" else None,
                    is_synthetic_test=True,
                    human_verification_required=True,
                )
                db.add(inc)
                db.flush()
                db.add(
                    IncidentUpdate(
                        incident_id=inc.id,
                        author_id=admin.id if admin else None,
                        update_type="status_change",
                        previous_status="DETECTED",
                        new_status=status,
                        note=f"[DEMO DATA] Initialized in status {status}",
                    )
                )
                alert = EmergencyAlert(
                    alert_code=f"ALT-{code.replace('INC-', '')}",
                    incident_id=inc.id,
                    severity=sev,
                    status="open" if status == "PENDING_VERIFICATION" else "acknowledged",
                    title=f"[DEMO] {sev.upper()} incident at {loc}",
                    message=summary,
                    requires_human_confirmation=True,
                    acknowledged_by=admin.id if admin and status != "PENDING_VERIFICATION" else None,
                    acknowledged_at=ts + timedelta(minutes=2) if status != "PENDING_VERIFICATION" else None,
                )
                db.add(alert)
                db.flush()
                if admin:
                    db.add(
                        Notification(
                            alert_id=alert.id,
                            incident_id=inc.id,
                            recipient_user_id=admin.id,
                            channel="in_app",
                            destination=admin.email,
                            status="simulated",
                            subject=alert.title,
                            payload_json=json.dumps({"incident_code": code, "synthetic": True}),
                            sent_at=ts,
                        )
                    )
                if responder and status == "VERIFIED":
                    db.add(
                        IncidentAssignment(
                            incident_id=inc.id,
                            responder_id=responder.id,
                            assigned_by=admin.id if admin else None,
                            assignment_status="assigned",
                            notes="[DEMO] Awaiting responder acceptance.",
                        )
                    )
                    responder.active_incident_count += 1
                created["incidents"] += 1

    db.add(
        AuditLog(
            actor_user_id=None,
            action="database.seed",
            resource_type="system",
            resource_id="bootstrap",
            details_json=json.dumps(created),
            status="success",
        )
    )
    db.commit()
    return created
