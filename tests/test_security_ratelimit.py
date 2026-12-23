"""Distributed Redis sliding-window rate limiter & multi-worker fallback tests."""

from __future__ import annotations

import fakeredis
from fastapi.testclient import TestClient

from backend.config import get_settings
from backend.security import (
    rate_limit,
    reset_memory_rate_limits,
    set_redis_client_for_tests,
)


def test_shared_redis_rate_limiter_across_multiple_workers(client: TestClient) -> None:
    """Two simulated worker app instances sharing one Redis server share one sliding-window budget."""
    server = fakeredis.FakeServer()
    fake_worker_1 = fakeredis.FakeRedis(server=server, decode_responses=True)
    fake_worker_2 = fakeredis.FakeRedis(server=server, decode_responses=True)

    from fastapi import Depends, FastAPI

    def build_worker_app(limit: int) -> FastAPI:
        wapp = FastAPI()

        @wapp.get("/ping")
        def _ping(_: None = Depends(rate_limit("multi_worker_test", max_requests=limit, window_seconds=60))):
            return {"ok": True}

        return wapp

    try:
        # Worker 1 consumes 2 slots out of shared limit=3
        set_redis_client_for_tests(fake_worker_1)
        tc1 = TestClient(build_worker_app(3))
        assert tc1.get("/ping").status_code == 200
        assert tc1.get("/ping").status_code == 200

        # Worker 2 shares the SAME FakeServer -> 3rd request passes, 4th triggers 429 across workers!
        set_redis_client_for_tests(fake_worker_2)
        tc2 = TestClient(build_worker_app(3))
        assert tc2.get("/ping").status_code == 200
        fourth = tc2.get("/ping")
        assert fourth.status_code == 429
        assert "Rate limit exceeded" in fourth.json()["detail"]
    finally:
        set_redis_client_for_tests(None)


def test_redis_unavailable_graceful_fail_open_fallback(client: TestClient) -> None:
    """When REDIS_URL points to an unreachable Redis host, fail_open=True falls back safely without 500s."""
    settings = get_settings()
    orig_env = settings.environment
    orig_url = settings.redis_url
    orig_fail_open = settings.rate_limit_fail_open
    reset_memory_rate_limits()

    try:
        object.__setattr__(settings, "environment", "staging")
        object.__setattr__(settings, "redis_url", "redis://127.0.0.1:6399/0")
        object.__setattr__(settings, "rate_limit_fail_open", True)
        set_redis_client_for_tests(None)

        resp = client.post(
            "/api/auth/login",
            json={"email": "nobody@civiclens.in", "password": "wrong"},
        )
        # Reaches auth cleanly (401 invalid credentials) instead of crashing 500 on Redis failure
        assert resp.status_code == 401
    finally:
        object.__setattr__(settings, "environment", orig_env)
        object.__setattr__(settings, "redis_url", orig_url)
        object.__setattr__(settings, "rate_limit_fail_open", orig_fail_open)
        set_redis_client_for_tests(None)
        reset_memory_rate_limits()
