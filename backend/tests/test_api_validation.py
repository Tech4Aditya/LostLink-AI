from fastapi.testclient import TestClient

from app.db import get_db
from app.main import app
from app.security import current_user

client = TestClient(app)


def _no_database():
    yield None


def _override_auth_and_db():
    app.dependency_overrides[current_user] = lambda: object()
    app.dependency_overrides[get_db] = _no_database


def test_invalid_report_id_is_rejected():
    _override_auth_and_db()
    try:
        response = client.get("/api/v1/reports/not-a-uuid")
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 422


def test_invalid_match_id_is_rejected():
    _override_auth_and_db()
    try:
        detail = client.get("/api/v1/matches/not-a-uuid")
        claim = client.post(
            "/api/v1/matches/not-a-uuid/claims",
            json={"private_detail": "Blue tag on the strap"},
        )
    finally:
        app.dependency_overrides.clear()
    assert detail.status_code == 422
    assert claim.status_code == 422
