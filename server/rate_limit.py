import threading
import time


def _normalize_key(key: str) -> str:
    return (key or '').strip().lower()


class AccountLockout:
    """Lock an account after repeated failures within a sliding window."""

    def __init__(
        self,
        max_failures: int,
        window_seconds: float,
        lockout_seconds: float,
    ):
        self.max_failures = max_failures
        self.window = window_seconds
        self.lockout = lockout_seconds
        self._failures: dict[str, list[float]] = {}
        self._locked_until: dict[str, float] = {}
        self._lock = threading.Lock()

    def is_locked(self, key: str) -> bool:
        norm = _normalize_key(key)
        if not norm:
            return False
        now = time.monotonic()
        with self._lock:
            until = self._locked_until.get(norm)
            if until is None:
                return False
            if now < until:
                return True
            self._locked_until.pop(norm, None)
            self._failures.pop(norm, None)
            return False

    def record_failure(self, key: str) -> None:
        norm = _normalize_key(key)
        if not norm:
            return
        now = time.monotonic()
        with self._lock:
            q = self._failures.setdefault(norm, [])
            q[:] = [t for t in q if now - t < self.window]
            q.append(now)
            if len(q) >= self.max_failures:
                self._locked_until[norm] = now + self.lockout
                q.clear()

    def clear(self, key: str) -> None:
        norm = _normalize_key(key)
        if not norm:
            return
        with self._lock:
            self._failures.pop(norm, None)
            self._locked_until.pop(norm, None)


class SlidingWindowLimiter:
    """Simple per-IP sliding window rate limiter (thread-safe)."""

    def __init__(self, max_events: int, window_seconds: float):
        self.max_events = max_events
        self.window = window_seconds
        self._by_key = {}
        self._lock = threading.Lock()

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        with self._lock:
            q = self._by_key.setdefault(key, [])
            q[:] = [t for t in q if now - t < self.window]
            if len(q) >= self.max_events:
                return False
            q.append(now)
            return True
