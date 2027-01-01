import logging
import sys

from fastapi.testclient import TestClient

from app.ai.encoder import MultimodalEncoder
from app.main import app

client = TestClient(app)


class BrokenEncoder:
    available = False
    error = "RuntimeError: /srv/private-weights missing"


def test_health_does_not_expose_model_error_text(monkeypatch):
    monkeypatch.setattr("app.api.health.get_encoder", lambda: BrokenEncoder())

    response = client.get("/api/v1/health")

    assert response.status_code == 200
    body = response.json()
    assert body["ai_loaded"] is False
    assert "ai_error" not in body
    assert "private-weights" not in response.text


def test_encoder_logs_a_load_failure(monkeypatch, caplog):
    monkeypatch.setitem(sys.modules, "torch", None)
    encoder = MultimodalEncoder()
    encoder.settings = encoder.settings.model_copy(update={"ai_enabled": True})

    with caplog.at_level(logging.WARNING, logger="app.ai.encoder"):
        encoder._load()

    assert encoder.available is False
    assert "AI model failed to load" in caplog.text
