from __future__ import annotations

from dataclasses import dataclass

from component.app.TerminalState import TerminalState
from component.app.TerminalFocus import TerminalFocus
from component.geometry.Rect import Rect
from component.render.TextRenderer import TextRenderer


@dataclass
class TextPane:
    terminal: TerminalState
    rect: Rect
    text_renderer: TextRenderer
    title: str = "TEXT / COMMAND"
    z_index: int = 10
    focus: TerminalFocus | None = None
    header: object | None = None

    def visual_lines(self) -> tuple[str, ...]:
        return self.terminal.visual_lines(self.text_renderer.columns_in_width(self.rect.w, self.terminal.font_scale))

    def update(self, ctx) -> None:
        if getattr(ctx, "input_consumed", False) or not self.rect.contains(ctx.input.mx, ctx.input.my):
            return
        lines = self.visual_lines()
        if ctx.input.wheel > 0:
            self.terminal.scroll_offset = min(self.terminal.scroll_offset + 3, max(0, len(lines) - 1))
        elif ctx.input.wheel < 0:
            self.terminal.scroll_offset = max(0, self.terminal.scroll_offset - 3)

    def draw(self, ctx) -> None:
        terminal = self.terminal
        editor = terminal.text_input
        lines = self.visual_lines()
        focused = self.focus is None or self.focus.is_focused(terminal)
        blink_on = focused and not getattr(ctx, "input_consumed", False) and ((ctx.input.frame_count // 20) % 2 == 0)
        title = self.header() if self.header is not None else self.title
        self.text_renderer.draw_pane(ctx, x0=self.rect.x, y0=self.rect.y, w=self.rect.w, h=self.rect.h, title=title, scrollback=lines, scroll_offset=terminal.scroll_offset, visible_lines=terminal.visible_lines, line_spacing=terminal.line_spacing, font_scale=terminal.font_scale, prompt="> ", input_buf=editor.buf, input_cursor=editor.cursor, has_selection=editor.has_selection(), selection_start=editor.selection_start, selection_end=editor.selection_end, blink_on=blink_on, focused=focused)
