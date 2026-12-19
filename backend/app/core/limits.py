"""Giới hạn tốc độ và cache trong bộ nhớ (một tiến trình, không cần Redis).

Chỉ dùng thư viện chuẩn để dễ kiểm thử. Khi chạy nhiều worker, mỗi worker có
bộ đếm riêng, nên giới hạn thực tế là `limit * số worker`.
"""

from __future__ import annotations

import math
import time
from collections import OrderedDict, deque
from typing import Callable, Generic, Hashable, TypeVar

T = TypeVar("T")


class SlidingWindowLimiter:
    """Cho phép tối đa `limit` yêu cầu trong `window` giây cho mỗi khóa (ví dụ IP)."""

    def __init__(
        self,
        limit: int,
        window: float = 60.0,
        *,
        max_keys: int = 10_000,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.limit, self.window, self.max_keys, self._clock = limit, window, max_keys, clock
        self._hits: OrderedDict[Hashable, deque[float]] = OrderedDict()

    def check(self, key: Hashable) -> int | None:
        """Ghi nhận một yêu cầu. Trả về None nếu được phép, hoặc số giây phải chờ."""
        if self.limit <= 0:  # 0 hoặc âm: tắt giới hạn
            return None
        now = self._clock()
        hits = self._hits.get(key)
        if hits is None:
            if len(self._hits) >= self.max_keys:
                self._hits.popitem(last=False)  # bỏ khóa cũ nhất để bộ nhớ không phình ra
            hits = self._hits[key] = deque()
        else:
            self._hits.move_to_end(key)
        while hits and now - hits[0] >= self.window:
            hits.popleft()
        if len(hits) >= self.limit:
            return max(1, math.ceil(self.window - (now - hits[0])))
        hits.append(now)
        return None


class TTLCache(Generic[T]):
    """Cache có hạn dùng và số mục tối đa; xóa mục dùng lâu nhất khi đầy."""

    def __init__(
        self, ttl: float, max_items: int = 256, clock: Callable[[], float] = time.monotonic
    ) -> None:
        self.ttl, self.max_items, self._clock = ttl, max_items, clock
        self._items: OrderedDict[Hashable, tuple[float, T]] = OrderedDict()

    def get(self, key: Hashable) -> T | None:
        entry = self._items.get(key)
        if entry is None:
            return None
        expires_at, value = entry
        if self._clock() >= expires_at:
            del self._items[key]
            return None
        self._items.move_to_end(key)
        return value

    def put(self, key: Hashable, value: T) -> None:
        self._items[key] = (self._clock() + self.ttl, value)
        self._items.move_to_end(key)
        while len(self._items) > self.max_items:
            self._items.popitem(last=False)
