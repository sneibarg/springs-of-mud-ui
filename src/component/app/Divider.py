from __future__ import annotations
from dataclasses import dataclass


@dataclass
class Divider:
    z_index: int = 15

    def update(self, ctx) -> None:
        pass

    def draw(self, ctx) -> None:
        ctx.layout.divider_bounds.fill(ctx, 5)
