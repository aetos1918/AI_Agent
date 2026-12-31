"""
Tests for Project 4: FastAPI AI Agent Service
Run with: pip install fastapi httpx pytest pytest-asyncio && pytest tests/ -v
"""
import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

try:
    from fastapi.testclient import TestClient
    from app import create_app, InMemoryRateLimiter, VALID_KEY_HASHES
    FASTAPI_AVAILABLE = True
except ImportError:
    FASTAPI_AVAILABLE = False

pytestmark = pytest.mark.skipif(
    not FASTAPI_AVAILABLE,
    reason="fastapi not installed - run: pip install fastapi httpx"
)

VALID_KEY = "test-api-key-12345"
INVALID_KEY = "wrong-key-000"
AUTH_HEADER = {"Authorization": f"Bearer {VALID_KEY}"}


@pytest.fixture
def client():
    app = create_app()
    # Reset rate limiter for each test
    import hashlib
    app.state.rate_limiter = InMemoryRateLimiter(limit=10, window_seconds=60)
    with TestClient(app) as c:
        yield c


# ---------------------------------------------------------------------------
# Health endpoint
# ---------------------------------------------------------------------------

class TestHealth:
    def test_health_returns_200(self, client):
        resp = client.get("/health")
        assert resp.status_code == 200

    def test_health_returns_ok(self, client):
        resp = client.get("/health")
        data = resp.json()
        assert data["status"] == "ok"

    def test_health_no_auth_required(self, client):
        # Health should be public
        resp = client.get("/health")
        assert resp.status_code == 200


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------

class TestAuthentication:
    def test_query_without_auth_returns_401(self, client):
        resp = client.post("/query", json={"question": "test"})
        assert resp.status_code == 401

    def test_query_with_invalid_key_returns_401(self, client):
        resp = client.post(
            "/query",
            json={"question": "test"},
            headers={"Authorization": f"Bearer {INVALID_KEY}"}
        )
        assert resp.status_code == 401

    def test_query_with_valid_key_returns_200(self, client):
        resp = client.post(
            "/query",
            json={"question": "What is 2+2?"},
            headers=AUTH_HEADER
        )
        assert resp.status_code == 200

    def test_tools_without_auth_returns_401(self, client):
        resp = client.get("/tools")
        assert resp.status_code == 401

    def test_tools_with_valid_auth_returns_200(self, client):
        resp = client.get("/tools", headers=AUTH_HEADER)
        assert resp.status_code == 200


# ---------------------------------------------------------------------------
# Query endpoint
# ---------------------------------------------------------------------------

class TestQueryEndpoint:
    def test_query_returns_answer(self, client):
        resp = client.post(
            "/query",
            json={"question": "What is 10 + 5?"},
            headers=AUTH_HEADER
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "answer" in data
        assert len(data["answer"]) > 0

    def test_query_response_has_required_fields(self, client):
        resp = client.post(
            "/query",
            json={"question": "test question"},
            headers=AUTH_HEADER
        )
        data = resp.json()
        assert "question" in data
        assert "answer" in data
        assert "steps" in data
        assert "tool_calls" in data

    def test_query_echoes_question(self, client):
        q = "What is Bluetooth?"
        resp = client.post("/query", json={"question": q}, headers=AUTH_HEADER)
        data = resp.json()
        assert data["question"] == q

    def test_calculator_tool_invoked(self, client):
        resp = client.post(
            "/query",
            json={"question": "calculate 100 + 200"},
            headers=AUTH_HEADER
        )
        data = resp.json()
        assert len(data["tool_calls"]) > 0
        assert any("calculator" in tc for tc in data["tool_calls"])

    def test_weather_tool_invoked(self, client):
        resp = client.post(
            "/query",
            json={"question": "weather in London"},
            headers=AUTH_HEADER
        )
        data = resp.json()
        assert len(data["tool_calls"]) > 0
        assert any("weather" in tc for tc in data["tool_calls"])

    def test_steps_is_positive(self, client):
        resp = client.post(
            "/query",
            json={"question": "test question"},
            headers=AUTH_HEADER
        )
        data = resp.json()
        assert data["steps"] >= 1

    def test_invalid_body_returns_422(self, client):
        resp = client.post("/query", json={}, headers=AUTH_HEADER)
        assert resp.status_code == 422


# ---------------------------------------------------------------------------
# Rate Limiting
# ---------------------------------------------------------------------------

class TestRateLimiting:
    def test_rate_limit_allows_requests_within_limit(self, client):
        # Make 5 requests - all should succeed (limit is 10)
        for _ in range(5):
            resp = client.post(
                "/query",
                json={"question": "test"},
                headers=AUTH_HEADER
            )
            assert resp.status_code == 200

    def test_rate_limit_blocks_after_limit(self, client):
        # Override rate limiter with tight limit
        import hashlib
        client.app.state.rate_limiter = InMemoryRateLimiter(limit=3, window_seconds=60)
        # Make 3 successful requests
        for _ in range(3):
            client.post("/query", json={"question": "test"}, headers=AUTH_HEADER)
        # 4th should be blocked
        resp = client.post(
            "/query",
            json={"question": "test"},
            headers=AUTH_HEADER
        )
        assert resp.status_code == 429

    def test_rate_limit_429_has_retry_after(self, client):
        client.app.state.rate_limiter = InMemoryRateLimiter(limit=1, window_seconds=60)
        client.post("/query", json={"question": "test"}, headers=AUTH_HEADER)
        resp = client.post("/query", json={"question": "test"}, headers=AUTH_HEADER)
        assert resp.status_code == 429
        assert "retry-after" in resp.headers or "Retry-After" in resp.headers


# ---------------------------------------------------------------------------
# InMemoryRateLimiter unit tests (no FastAPI needed)
# ---------------------------------------------------------------------------

class TestInMemoryRateLimiter:
    def test_allows_up_to_limit(self):
        rl = InMemoryRateLimiter(limit=5, window_seconds=60)
        for _ in range(5):
            assert rl.is_allowed("key1") is True

    def test_blocks_after_limit(self):
        rl = InMemoryRateLimiter(limit=3, window_seconds=60)
        for _ in range(3):
            rl.is_allowed("key1")
        assert rl.is_allowed("key1") is False

    def test_different_keys_independent(self):
        rl = InMemoryRateLimiter(limit=2, window_seconds=60)
        rl.is_allowed("key1")
        rl.is_allowed("key1")
        # key1 is at limit, key2 should still work
        assert rl.is_allowed("key2") is True

    def test_reset_clears_key(self):
        rl = InMemoryRateLimiter(limit=1, window_seconds=60)
        rl.is_allowed("key1")
        rl.reset("key1")
        assert rl.is_allowed("key1") is True


# ---------------------------------------------------------------------------
# Tools endpoint
# ---------------------------------------------------------------------------

class TestToolsEndpoint:
    def test_tools_lists_available_tools(self, client):
        resp = client.get("/tools", headers=AUTH_HEADER)
        data = resp.json()
        assert "tools" in data
        assert isinstance(data["tools"], list)
        assert len(data["tools"]) > 0

    def test_tools_includes_calculator(self, client):
        resp = client.get("/tools", headers=AUTH_HEADER)
        data = resp.json()
        assert "calculator" in data["tools"]


# ---------------------------------------------------------------------------
# API Key Hashing (no FastAPI needed)
# ---------------------------------------------------------------------------

class TestApiKeyHashing:
    def test_valid_key_hash_in_set(self):
        import hashlib
        h = hashlib.sha256(b"test-api-key-12345").hexdigest()
        assert h in VALID_KEY_HASHES

    def test_invalid_key_not_in_set(self):
        import hashlib
        h = hashlib.sha256(b"not-a-valid-key").hexdigest()
        assert h not in VALID_KEY_HASHES
