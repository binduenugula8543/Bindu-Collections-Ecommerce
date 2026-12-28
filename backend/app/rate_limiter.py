
import math
import threading
import time
from collections import OrderedDict

from fastapi import HTTPException, Request


class LoginRateLimiter:
    """
    In-memory, per-client-IP login rate limiter.

    Each limiter instance has an independent counter.
    """

    def __init__(
        self,
        max_attempts: int = 5,
        window_seconds: int = 60,
        max_clients: int = 10000
    ):
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self.max_clients = max_clients

        self._attempts = OrderedDict()
        self._lock = threading.Lock()

    def reset(self):
        """Clear stored attempts. Useful for isolated tests."""
        with self._lock:
            self._attempts.clear()

    def __call__(self, request: Request):
        client_ip = (
            request.client.host
            if request.client
            else "unknown"
        )

        now = time.monotonic()
        key = client_ip

        with self._lock:
            record = self._attempts.get(key)

            if record is None:
                window_start = now
                count = 0
            else:
                window_start, count = record

                if now - window_start >= self.window_seconds:
                    window_start = now
                    count = 0

            if count >= self.max_attempts:
                retry_after = max(
                    1,
                    math.ceil(
                        self.window_seconds
                        - (now - window_start)
                    )
                )

                raise HTTPException(
                    status_code=429,
                    detail=(
                        "Too many login attempts. "
                        "Please try again after one minute."
                    ),
                    headers={
                        "Retry-After": str(retry_after)
                    }
                )

            self._attempts[key] = (
                window_start,
                count + 1
            )
            self._attempts.move_to_end(key)

            # Keep memory usage bounded.
            while len(self._attempts) > self.max_clients:
                self._attempts.popitem(last=False)
