from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from component.render.TextLayout import split_terminal_lines, wrap_visual_line

if TYPE_CHECKING:
    from component.input.TextInput import TextInput


@dataclass
class TerminalState:
    """A terminal's editor, logical transcript, scroll position, and text metrics.

    scroll_offset counts visual rows from the bottom. scrollback holds logical
    lines so changing pane width never destroys the original terminal text.
    """

    text_input: TextInput
    scrollback: deque[str] = field(default_factory=lambda: deque(maxlen=500))
    scroll_offset: int = 0
    chars_per_line: int = 40
    visible_lines: int = 20
    line_spacing: int = 7
    font_scale: int = 1
    _cached_source: tuple[str, ...] | None = field(default=None, init=False, repr=False)
    _cached_columns: int | None = field(default=None, init=False, repr=False)
    _cached_lines: tuple[str, ...] = field(default=(), init=False, repr=False)

    def append_text(self, message: str | None) -> None:
        self.scrollback.extend(split_terminal_lines("" if message is None else str(message)))

    def resize_buffer(self, capacity: int) -> None:
        if type(capacity) is not int or capacity < 1:
            raise ValueError("Terminal scroll buffer must have a positive capacity")
        if self.scrollback.maxlen != capacity:
            self.scrollback = deque(self.scrollback, maxlen=capacity)

    def visual_lines(self, max_columns: int) -> tuple[str, ...]:
        columns = max(1, int(max_columns))
        if self.chars_per_line > 0:
            columns = min(columns, self.chars_per_line)
        source = tuple(self.scrollback)
        if source != self._cached_source or columns != self._cached_columns:
            self._cached_lines = tuple(part for line in source for part in wrap_visual_line(line, columns))
            self._cached_source = source
            self._cached_columns = columns
        self.scroll_offset = min(max(0, self.scroll_offset), max(0, len(self._cached_lines) - 1))
        return self._cached_lines
