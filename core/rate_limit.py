"""In-process rate limiter (sliding window per key).

Single-process only — fine for dev/small deployments; swap for Redis before
multi-worker production, since each worker keeps its own buckets.

Use `check(key, limit, window_seconds)`:
    True  -> attempt allowed (recorded)
    False -> rate limited (not recorded)
"""

from collections import deque
from time import monotonic

_buckets: dict[str, deque[float]] = {}


def reset() -> None:
    """Clear all buckets. Tests call this before each case."""
    _buckets.clear()


def check(key: str, limit: int, window_seconds: int) -> bool:
    now = monotonic()
    cutoff = now - window_seconds
    dq = _buckets.setdefault(key, deque())
    while dq and dq[0] < cutoff:
        dq.popleft()
    if len(dq) >= limit:
        return False
    dq.append(now)
    return True
