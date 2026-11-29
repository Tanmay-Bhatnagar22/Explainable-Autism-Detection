"""Lightweight bounded in-memory rate limiter for hosted demonstration endpoints."""

from collections import OrderedDict, deque
import time


class BoundedRateLimiter:
    """Fixed/sliding-window per-client rate limiter with bounded key storage.

    Uses an OrderedDict with LRU eviction so memory usage cannot grow
    unboundedly under varying client IP addresses.
    """

    def __init__(
        self,
        max_requests: int,
        window_seconds: int,
        max_keys: int = 1024,
    ) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.max_keys = max_keys
        self._buckets: OrderedDict[str, deque[float]] = OrderedDict()

    def check(self, client_key: str, now: float | None = None) -> tuple[bool, int]:
        """Record an attempt for `client_key` and return (allowed, retry_after_seconds)."""
        current = time.monotonic() if now is None else now
        cutoff = current - self.window_seconds

        bucket = self._buckets.get(client_key)
        if bucket is not None:
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            self._buckets.move_to_end(client_key)
        else:
            if len(self._buckets) >= self.max_keys:
                self._buckets.popitem(last=False)
            bucket = deque()
            self._buckets[client_key] = bucket

        if len(bucket) >= self.max_requests:
            retry_after = max(1, int(self.window_seconds - (current - bucket[0])) + 1)
            return False, retry_after

        bucket.append(current)
        return True, 0
