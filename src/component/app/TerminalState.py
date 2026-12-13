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
    output_anchor: int | None = None
    output_cursor: int | None = None
    visual_offsets: tuple[int, ...] = field(default=(), init=False, repr=False)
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
            if self._cached_source is not None and source[:len(self._cached_source)] != self._cached_source:
                self.output_anchor = self.output_cursor = None
            rows, offsets = [], []
            offset = 0
            for line in source:
                for part in wrap_visual_line(line, columns):
                    rows.append(part)
                    offsets.append(offset)
                    offset += len(part)
                offset += 1  # Only logical lines introduce clipboard newlines.
            self._cached_lines = tuple(rows)
            self.visual_offsets = tuple(offsets)
            self._cached_source = source
            self._cached_columns = columns
        self.scroll_offset = min(max(0, self.scroll_offset), max(0, len(self._cached_lines) - 1))
        return self._cached_lines

    def selected_output(self) -> str:
        if self.output_anchor is None or self.output_cursor is None:
            return ""
        start, end = sorted((self.output_anchor, self.output_cursor))
        return "\n".join(self.scrollback)[start:end]

    def output_ranges(self) -> dict[int, tuple[int, int]]:
        if self.output_anchor is None or self.output_cursor is None:
            return {}
        start, end = sorted((self.output_anchor, self.output_cursor))
        return {row: (max(0, start - offset), min(len(line), end - offset)) for row, (offset, line) in enumerate(zip(self.visual_offsets, self._cached_lines)) if start < offset + len(line) and end > offset}
