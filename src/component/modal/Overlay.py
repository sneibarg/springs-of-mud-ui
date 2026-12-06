from __future__ import annotations

class Overlay:
    def __init__(self, step: int = 2, col: int = 0):
        self.step = step
        self.col = col

    def draw(self, ctx) -> None:
        w = ctx.layout.w
        h = ctx.layout.h
        step = max(1, self.step)
        col = self.col
        for y in range(0, h, step):
            for x in range(0, w, step):
                ctx.gfx.pset(x, y, col)
