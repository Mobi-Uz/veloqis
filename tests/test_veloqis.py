import unittest
from veloqis.limiter import (
    TokenBucket,
    LeakyBucket,
    SlidingWindowLog,
    QuotaManager,
)


class MockTime:
    def __init__(self, start: float = 1000.0):
        self.current = start

    def __call__(self) -> float:
        return self.current

    def advance(self, seconds: float) -> None:
        self.current += seconds


class TestVeloqis(unittest.TestCase):
    def test_token_bucket(self):
        clock = MockTime(1000.0)
        # Capacity 5, Refill rate 1 token per second
        tb = TokenBucket(capacity=5.0, refill_rate=1.0, time_func=clock)
        
        # Consume 5 tokens immediately
        for _ in range(5):
            res = tb.acquire(1.0)
            self.assertTrue(res.allowed)

        # 6th token should fail
        res6 = tb.acquire(1.0)
        self.assertFalse(res6.allowed)

        # Advance time by 2 seconds -> should have 2 tokens
        clock.advance(2.0)
        res7 = tb.acquire(2.0)
        self.assertTrue(res7.allowed)

    def test_leaky_bucket(self):
        clock = MockTime(1000.0)
        # Capacity 3, leak rate 1 per second
        lb = LeakyBucket(capacity=3.0, leak_rate=1.0, time_func=clock)

        res1 = lb.acquire(2.0)
        self.assertTrue(res1.allowed)

        res2 = lb.acquire(2.0)
        self.assertFalse(res2.allowed)  # Would exceed capacity of 3

        # Advance time by 2 seconds, leaking 2 units
        clock.advance(2.0)
        res3 = lb.acquire(2.0)
        self.assertTrue(res3.allowed)

    def test_sliding_window_log(self):
        clock = MockTime(1000.0)
        swl = SlidingWindowLog(limit=2, window_size=10.0, time_func=clock)

        self.assertTrue(swl.acquire().allowed)
        self.assertTrue(swl.acquire().allowed)
        self.assertFalse(swl.acquire().allowed)

        # Advance past window
        clock.advance(11.0)
        self.assertTrue(swl.acquire().allowed)

    def test_quota_manager(self):
        clock = MockTime(1000.0)
        qm = QuotaManager(max_quota=10, period=60.0, time_func=clock)

        res = qm.acquire(10)
        self.assertTrue(res.allowed)
        self.assertFalse(qm.acquire(1).allowed)

        # Advance past period
        clock.advance(61.0)
        self.assertTrue(qm.acquire(5).allowed)

    def test_policy_validation(self):
        with self.assertRaises(ValueError):
            TokenBucket(capacity=0, refill_rate=1)
        with self.assertRaises(ValueError):
            LeakyBucket(capacity=5, leak_rate=0)
        with self.assertRaises(ValueError):
            SlidingWindowLog(limit=-1, window_size=10)
        with self.assertRaises(ValueError):
            QuotaManager(max_quota=5, period=10).acquire(0)

    def test_limit_result_dict(self):
        clock = MockTime()
        tb = TokenBucket(10, 1, time_func=clock)
        res = tb.acquire()
        self.assertIn("allowed", repr(res))


if __name__ == "__main__":
    unittest.main()
