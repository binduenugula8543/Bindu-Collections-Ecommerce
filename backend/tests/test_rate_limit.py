
import time

import pytest
from fastapi import HTTPException, Request

from app.rate_limiter import LoginRateLimiter


def create_request(client_ip="127.0.0.1"):
    scope = {
        "type": "http",
        "http_version": "1.1",
        "method": "POST",
        "scheme": "http",
        "path": "/login",
        "raw_path": b"/login",
        "query_string": b"",
        "headers": [],
        "client": (client_ip, 12345),
        "server": ("testserver", 80),
    }
    return Request(scope)


def test_first_five_attempts_are_allowed():
    limiter = LoginRateLimiter(max_attempts=5, window_seconds=60)
    request = create_request()

    for _ in range(5):
        assert limiter(request) is None


def test_sixth_attempt_returns_429():
    limiter = LoginRateLimiter(max_attempts=5, window_seconds=60)
    request = create_request()

    for _ in range(5):
        limiter(request)

    with pytest.raises(HTTPException) as exc_info:
        limiter(request)

    assert exc_info.value.status_code == 429
    assert "Retry-After" in exc_info.value.headers


def test_retry_after_is_positive():
    limiter = LoginRateLimiter(max_attempts=5, window_seconds=60)
    request = create_request()

    for _ in range(5):
        limiter(request)

    with pytest.raises(HTTPException) as exc_info:
        limiter(request)

    retry_after = int(exc_info.value.headers["Retry-After"])
    assert 1 <= retry_after <= 60


def test_attempts_allowed_after_window_expires(monkeypatch):
    current_time = [1000.0]

    monkeypatch.setattr(
        time,
        "monotonic",
        lambda: current_time[0]
    )

    limiter = LoginRateLimiter(max_attempts=5, window_seconds=60)
    request = create_request()

    for _ in range(5):
        limiter(request)

    with pytest.raises(HTTPException) as exc_info:
        limiter(request)

    assert exc_info.value.status_code == 429

    current_time[0] += 60

    assert limiter(request) is None


def test_different_ips_have_separate_limits():
    limiter = LoginRateLimiter(max_attempts=5, window_seconds=60)

    request_one = create_request("192.168.1.10")
    request_two = create_request("192.168.1.20")

    for _ in range(5):
        limiter(request_one)

    with pytest.raises(HTTPException):
        limiter(request_one)

    assert limiter(request_two) is None


def test_reset_clears_attempts():
    limiter = LoginRateLimiter(max_attempts=5, window_seconds=60)
    request = create_request()

    for _ in range(5):
        limiter(request)

    limiter.reset()

    assert limiter(request) is None
