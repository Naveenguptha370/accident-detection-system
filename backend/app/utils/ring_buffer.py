"""Fixed-capacity frame ring buffer for pre/post incident evidence clips."""

from collections import deque
from typing import Generic, TypeVar

T = TypeVar("T")


class FrameRingBuffer(Generic[T]):
    def __init__(self, maxlen: int = 90) -> None:
        self._buf: deque[T] = deque(maxlen=maxlen)

    def push(self, item: T) -> None:
        self._buf.append(item)

    def snapshot(self) -> list[T]:
        return list(self._buf)
