"""Pytest fixtures configuring an isolated SQLite database for backend integration tests."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

TEST_DB = BACKEND_DIR / "test_sentinelroad.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB}"
os.environ["EVIDENCE_DIR"] = str(BACKEND_DIR / "test_storage" / "evidence")
os.environ["UPLOAD_DIR"] = str(BACKEND_DIR / "test_storage" / "uploads")
os.environ["RATE_LIMIT_PER_MINUTE"] = "1000"
os.environ["APP_ENV"] = "development"

from app.core.config import get_settings  # noqa: E402

get_settings.cache_clear()

from app.database.seed import seed_database  # noqa: E402
from app.database.session import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    if TEST_DB.exists():
        TEST_DB.unlink()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_database(db)
    yield
    engine.dispose()
    if TEST_DB.exists():
        TEST_DB.unlink()


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def auth_headers(client: TestClient, identifier: str = "admin@sentinelroad.ai", password: str = "Admin@1234") -> dict[str, str]:
    resp = client.post("/api/auth/login", json={"identifier": identifier, "password": password})
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
