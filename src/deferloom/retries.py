"""Retry policies with exponential backoff and jitter."""
from __future__ import annotations

import random
import time
from dataclasses import dataclass


@dataclass
class Backoff:
    base: float = 0.5
    factor: float = 2.0
    max_delay: float = 60.0
    jitter: float = 0.25

    def delay_for(self, attempt: int) -> float:
        """Delay before retry number `attempt` (1-based)."""
        d = min(self.base * (self.factor ** (attempt - 1)), self.max_delay)
        return d * (1.0 + random.uniform(-self.jitter, self.jitter))


def retrying(fn, *, retries: int = 3, backoff: Backoff | None = None):
    """Wrap a sync function so transient failures retry with backoff."""
    backoff = backoff or Backoff()
    if retries < 1:
        retries = 1

    def wrapper(*args, **kwargs):
        last = None
        for attempt in range(1, retries + 1):
            try:
                return fn(*args, **kwargs)
            except Exception as exc:  # noqa: BLE001
                last = exc
                if attempt < retries:
                    time.sleep(backoff.delay_for(attempt))
        raise last

    wrapper.__name__ = getattr(fn, "__name__", "wrapper")
    return wrapper
