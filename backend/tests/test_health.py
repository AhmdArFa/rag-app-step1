"""Smoke tests: app boots, settings load, health endpoint responds."""

import pytest
from httpx import ASGITransport, AsyncClient

from app.config.settings import get_settings
from app.main import create_app


@pytest.fixture(autouse=True)
def _test_settings(monkeypatch):
    """Ensure tests never depend on a real OPENAI_API_KEY being set."""
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-key")
    monkeypatch.setenv("VECTOR_DB_PATH", "./data/test_vector_store")
    monkeypatch.setenv("UPLOAD_DIR", "./data/test_uploads")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.mark.asyncio
async def test_health_endpoint_returns_ok():
    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert "app_name" in body
    assert "version" in body


@pytest.mark.asyncio
async def test_response_includes_request_id_header():
    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/health")

    assert "X-Request-ID" in response.headers


def test_settings_reject_overlap_larger_than_chunk_size(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-key")
    monkeypatch.setenv("CHUNK_SIZE", "500")
    monkeypatch.setenv("CHUNK_OVERLAP", "600")
    get_settings.cache_clear()

    with pytest.raises(Exception):
        get_settings()

    get_settings.cache_clear()
