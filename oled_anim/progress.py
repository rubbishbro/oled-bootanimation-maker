"""Tiny dependency-free progress reporter."""

from __future__ import annotations


class Progress:
    def __init__(self, total: int, enabled: bool = True, prefix: str = "Processing"):
        self.total = max(1, total)
        self.enabled = enabled
        self.prefix = prefix
        self.last = -1

    def update(self, current: int) -> None:
        if not self.enabled:
            return
        step = max(1, self.total // 50)
        if current != self.total and current - self.last < step:
            return
        self.last = current
        percent = current * 100 // self.total
        bar = "#" * (percent // 4)
        print(f"\r{self.prefix}: [{bar:<25}] {percent:3d}%", end="", flush=True)

    def close(self) -> None:
        if self.enabled:
            print()
