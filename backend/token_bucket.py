"""Token Bucket Flow Control & Traffic Shaping Engine.

Syllabus Reference:
- Course 22CCC05: Computer Networks (Congestion Control & Traffic Shaping - Token Bucket Algorithm)
"""
import time
import threading
from typing import Dict, Any, Tuple


class TokenBucketRateLimiter:
    """Thread-safe Token Bucket Rate Limiter for traffic shaping and burst smoothing.
    
    Tokens are deposited at a constant rate `refill_rate` (tokens per second)
    up to a maximum burst `capacity`.
    """

    def __init__(self, capacity: float = 60.0, refill_rate: float = 50.0):
        if capacity <= 0 or refill_rate <= 0:
            raise ValueError("Capacity and refill_rate must be positive numbers")
        self.capacity = float(capacity)
        self.refill_rate = float(refill_rate)
        self.tokens = float(capacity)
        self.last_refill = time.time()
        self._lock = threading.Lock()
        self._total_consumed = 0
        self._total_throttled = 0

    def consume(self, tokens: float = 1.0) -> bool:
        """Attempt to consume tokens. Returns True if granted, False if throttled."""
        with self._lock:
            now = time.time()
            elapsed = now - self.last_refill
            self.last_refill = now

            # Deposit newly accumulated tokens up to capacity
            self.tokens = min(self.capacity, self.tokens + (elapsed * self.refill_rate))

            if self.tokens >= tokens:
                self.tokens -= tokens
                self._total_consumed += int(tokens)
                return True
            else:
                self._total_throttled += 1
                return False

    def get_status(self) -> Dict[str, Any]:
        """Return real-time bucket state and telemetry."""
        with self._lock:
            now = time.time()
            elapsed = now - self.last_refill
            current_tokens = min(self.capacity, self.tokens + (elapsed * self.refill_rate))
            return {
                "available_tokens": round(current_tokens, 2),
                "capacity": self.capacity,
                "refill_rate": self.refill_rate,
                "total_consumed": self._total_consumed,
                "total_throttled": self._total_throttled
            }

    def reset(self) -> None:
        """Reset bucket to initial full capacity."""
        with self._lock:
            self.tokens = self.capacity
            self.last_refill = time.time()
            self._total_consumed = 0
            self._total_throttled = 0
