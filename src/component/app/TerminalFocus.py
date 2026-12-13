from __future__ import annotations

from component.app.TerminalState import TerminalState
from component.geometry.Rect import Rect
from component.input import Keys
from component.input.KeySource import KeySource
from component.input.PyxelKeySource import PyxelKeySource


class TerminalFocus:
    """Routes focus among visible terminal inputs without polling their editors."""

    update_priority = -50
    z_index = 0

    def __init__(self, *, keys: KeySource | None = None, input_height: int = 16):
        self.keys = keys if keys is not None else PyxelKeySource()
        self.input_height = input_height
        self.focused: str | None = None
        self.output_terminal: TerminalState | None = None
        self._panes: dict[str, tuple[TerminalState, Rect]] = {}

    def configure(self, panes: dict[str, tuple[TerminalState, Rect]]) -> None:
        self._panes = dict(panes)
        if not any(terminal is self.output_terminal for terminal, _ in self._panes.values()):
            self.output_terminal = None
        if self.focused not in self._panes:
            self.focused = "human" if "human" in self._panes else next(iter(self._panes), None)

    def is_focused(self, terminal: TerminalState) -> bool:
        return self.focused in self._panes and self._panes[self.focused][0] is terminal

    def update(self, ctx) -> None:
        if getattr(ctx, "input_consumed", False) or not self._panes:
            return
        if ctx.input.click:
            self.output_terminal = None
            for name, (terminal, pane) in self._panes.items():
                input_rect = Rect(pane.x, pane.y + pane.h - self.input_height, pane.w, self.input_height)
                if input_rect.contains(ctx.input.mx, ctx.input.my):
                    self.focused = name
                    break
        if self.keys.btnp(Keys.KEY_TAB):
            self.output_terminal = None
            names = list(self._panes)
            direction = -1 if self.keys.btn(Keys.KEY_LSHIFT) or self.keys.btn(Keys.KEY_RSHIFT) else 1
            self.focused = names[(names.index(self.focused) + direction) % len(names)]
            ctx.input_consumed = True

    def draw(self, ctx) -> None:
        pass
