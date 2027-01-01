"""Authentication lifecycle tests."""

from __future__ import annotations

from conftest import auth_headers


def test_health_endpoint(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"
    assert resp.json()["human_verification_required"] is True


def test_register_login_refresh_and_logout(client):
    reg = client.post(
        "/api/auth/register",
        json={
            "email": "qa_operator@sentinelroad.ai",
            "username": "qa_operator",
            "password": "StrongPassword!123",
            "full_name": "QA Operator",
            "role": "monitoring_operator",
        },
    )
    assert reg.status_code == 201, reg.text
    tokens = reg.json()
    assert "access_token" in tokens and "refresh_token" in tokens

    login = client.post(
        "/api/auth/login",
        json={"identifier": "qa_operator", "password": "StrongPassword!123"},
    )
    assert login.status_code == 200

    refresh = client.post("/api/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert refresh.status_code == 200
    new_access = refresh.json()["access_token"]

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {new_access}"})
    assert me.status_code == 200
    assert me.json()["username"] == "qa_operator"

    logout = client.post("/api/auth/logout", headers={"Authorization": f"Bearer {new_access}"})
    assert logout.status_code == 200


def test_password_reset_flow(client):
    req = client.post("/api/auth/password-reset/request", json={"email": "operator@sentinelroad.ai"})
    assert req.status_code == 200
    detail = req.json().get("detail", "")
    assert "dev_reset_token=" in detail
    token = detail.split("dev_reset_token=")[1]
    confirm = client.post(
        "/api/auth/password-reset/confirm",
        json={"token": token, "new_password": "NewOperatorPassword!99"},
    )
    assert confirm.status_code == 200


def test_invalid_login_and_rbac(client):
    bad = client.post("/api/auth/login", json={"identifier": "admin", "password": "wrong"})
    assert bad.status_code == 401

    op_headers = auth_headers(client, "qa_operator@sentinelroad.ai", "StrongPassword!123")
    forbidden = client.get("/api/users", headers=op_headers)
    assert forbidden.status_code == 403
