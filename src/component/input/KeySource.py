from __future__ import annotations
from typing import Protocol


class KeySource(Protocol):
    def btnp(self, key: int, hold: int = 0, period: int = 0) -> bool:
        ...
    def btn(self, key: int) -> bool:
        ...
