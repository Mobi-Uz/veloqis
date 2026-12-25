import time
from typing import Callable, Optional


class RateLimitResult:
    def __init__(self, allowed: bool, remaining: float, reset_in: float, message: str = ""):
        self.allowed = allowed
        self.remaining = remaining
        self.reset_in = reset_in
        self.message = message

    def __repr__(self) -> str:
        return f"RateLimitResult(allowed={self.allowed}, remaining={self.remaining}, reset_in={self.reset_in})"


class TokenBucket:
    def __init__(self, capacity: float, refill_rate: float, time_func: Callable[[], float] = time.time):
        if capacity <= 0 or refill_rate <= 0:
            raise ValueError("Capacity and refill rate must be greater than zero.")
        self.capacity = float(capacity)
        self.refill_rate = float(refill_rate)
        self.tokens = float(capacity)
        self.time_func = time_func
        self.last_refill = self.time_func()

    def _refill(self) -> None:
        now = self.time_func()
        elapsed = now - self.last_refill
        if elapsed > 0:
            self.last_refill = now
            self.tokens = min(self.capacity, self.tokens + elapsed * self.refill_rate)

    def acquire(self, tokens: float = 1.0) -> RateLimitResult:
        if tokens <= 0:
            raise ValueError("Tokens to acquire must be greater than zero.")
        self._refill()
        now = self.time_func()
        if self.tokens >= tokens:
            self.tokens -= tokens
            return RateLimitResult(True, self.tokens, 0.0, "Allowed")
        else:
            deficit = tokens - self.tokens
            reset_in = deficit / self.refill_rate if self.refill_rate > 0 else 0.0
            return RateLimitResult(False, self.tokens, reset_in, "Rate limit exceeded")


class LeakyBucket:
    def __init__(self, capacity: float, leak_rate: float, time_func: Callable[[], float] = time.time):
        if capacity <= 0 or leak_rate <= 0:
            raise ValueError("Capacity and leak rate must be greater than zero.")
        self.capacity = float(capacity)
        self.leak_rate = float(leak_rate)
        self.water = 0.0
        self.time_func = time_func
        self.last_leak = self.time_func()

    def _leak(self) -> None:
        now = self.time_func()
        elapsed = now - self.last_leak
        if elapsed > 0:
            self.last_leak = now
            self.water = max(0.0, self.water - elapsed * self.leak_rate)

    def acquire(self, amount: float = 1.0) -> RateLimitResult:
        if amount <= 0:
            raise ValueError("Amount must be greater than zero.")
        self._leak()
        if self.water + amount <= self.capacity:
            self.water += amount
            remaining = self.capacity - self.water
            return RateLimitResult(True, remaining, 0.0, "Allowed")
        else:
            overflow = (self.water + amount) - self.capacity
            reset_in = overflow / self.leak_rate if self.leak_rate > 0 else 0.0
            remaining = max(0.0, self.capacity - self.water)
            return RateLimitResult(False, remaining, reset_in, "Bucket overflow")


class SlidingWindowLog:
    def __init__(self, limit: int, window_size: float, time_func: Callable[[], float] = time.time):
        if limit <= 0 or window_size <= 0:
            raise ValueError("Limit and window size must be greater than zero.")
        self.limit = int(limit)
        self.window_size = float(window_size)
        self.time_func = time_func
        self.timestamps: list[float] = []

    def _clean(self, now: float) -> None:
        cutoff = now - self.window_size
        self.timestamps = [t for t in self.timestamps if t > cutoff]

    def acquire(self) -> RateLimitResult:
        now = self.time_func()
        self._clean(now)
        if len(self.timestamps) < self.limit:
            self.timestamps.append(now)
            remaining = float(self.limit - len(self.timestamps))
            return RateLimitResult(True, remaining, 0.0, "Allowed")
        else:
            oldest = self.timestamps[0]
            reset_in = (oldest + self.window_size) - now
            remaining = 0.0
            return RateLimitResult(False, remaining, max(0.0, reset_in), "Window limit exceeded")


class QuotaManager:
    def __init__(self, max_quota: int, period: float, time_func: Callable[[], float] = time.time):
        if max_quota <= 0 or period <= 0:
            raise ValueError("Max quota and period must be greater than zero.")
        self.max_quota = int(max_quota)
        self.period = float(period)
        self.time_func = time_func
        self.period_start = self.time_func()
        self.consumed = 0

    def _check_period(self, now: float) -> None:
        if now - self.period_start >= self.period:
            self.period_start = now
            self.consumed = 0

    def acquire(self, amount: int = 1) -> RateLimitResult:
        if amount <= 0:
            raise ValueError("Amount must be greater than zero.")
        now = self.time_func()
        self._check_period(now)
        if self.consumed + amount <= self.max_quota:
            self.consumed += amount
            remaining = float(self.max_quota - self.consumed)
            return RateLimitResult(True, remaining, 0.0, "Allowed")
        else:
            reset_in = (self.period_start + self.period) - now
            remaining = float(self.max_quota - self.consumed)
            return RateLimitResult(False, max(0.0, remaining), max(0.0, reset_in), "Quota exceeded")
