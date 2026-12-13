from app.core.limits import SlidingWindowLimiter, TTLCache


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def test_limiter_blocks_after_limit_and_recovers_after_window():
    clock = Clock()
    limiter = SlidingWindowLimiter(2, 60, clock=clock)
    assert limiter.check("a") is None
    assert limiter.check("a") is None
    assert limiter.check("a") == 60
    assert limiter.check("b") is None  # khóa khác không bị ảnh hưởng
    clock.now += 61
    assert limiter.check("a") is None


def test_limiter_reports_remaining_wait_and_can_be_disabled():
    clock = Clock()
    limiter = SlidingWindowLimiter(1, 60, clock=clock)
    assert limiter.check("a") is None
    clock.now += 45
    assert limiter.check("a") == 15
    assert SlidingWindowLimiter(0, 60, clock=clock).check("a") is None


def test_limiter_bounds_number_of_tracked_keys():
    limiter = SlidingWindowLimiter(5, 60, max_keys=3, clock=Clock())
    for key in "abcd":
        limiter.check(key)
    assert len(limiter._hits) == 3


def test_cache_expires_and_evicts_least_recently_used():
    clock = Clock()
    cache = TTLCache[int](ttl=10, max_items=2, clock=clock)
    cache.put("a", 1)
    cache.put("b", 2)
    assert cache.get("a") == 1  # "a" vừa được dùng nên "b" bị loại trước
    cache.put("c", 3)
    assert cache.get("b") is None and cache.get("a") == 1 and cache.get("c") == 3
    clock.now += 11
    assert cache.get("a") is None
