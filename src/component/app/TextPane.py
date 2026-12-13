from __future__ import annotations

from dataclasses import dataclass, field

from component.app.TerminalState import TerminalState
from component.app.TerminalFocus import TerminalFocus
from component.geometry.Rect import Rect
from component.render.TextRenderer import TextRenderer
from component.render.TextLayout import expand_tabs
from component.input import Keys


@dataclass
class TextPane:
    update_priority = -10

    terminal: TerminalState
    rect: Rect
    text_renderer: TextRenderer
    title: str = "TEXT / COMMAND"
    z_index: int = 10
    focus: TerminalFocus | None = None
    header: object | None = None
    _dragging: bool = field(default=False, init=False, repr=False)
    _copied_until: int = field(default=0, init=False, repr=False)

    def visual_lines(self) -> tuple[str, ...]:
        return self.terminal.visual_lines(self.text_renderer.columns_in_width(self.rect.w, self.terminal.font_scale))

    def update(self, ctx) -> None:
        if getattr(ctx, "input_consumed", False):
            self._dragging = False
            return
        lines = self.visual_lines()
        inside = self.rect.contains(ctx.input.mx, ctx.input.my)
        if inside:
            if ctx.input.wheel > 0:
                self.terminal.scroll_offset = min(self.terminal.scroll_offset + 3, max(0, len(lines) - 1))
            elif ctx.input.wheel < 0:
                self.terminal.scroll_offset = max(0, self.terminal.scroll_offset - 3)

        keys = getattr(self.terminal.text_input, "keys", None)
        if keys is None:
            return
        position = self._output_position(ctx.input.mx, ctx.input.my, lines)
        if getattr(ctx.input, "click", False) and position is not None:
            self._copied_until = 0
            self.terminal.output_anchor = self.terminal.output_cursor = position
            self._dragging = True
            if self.focus is not None:
                self.focus.output_terminal = self.terminal
        elif self._dragging:
            # Clamp to the first/last displayed character when dragged outside.
            position = self._output_position(ctx.input.mx, ctx.input.my, lines, clamp=True)
            if position is not None:
                self.terminal.output_cursor = position
            self._dragging = keys.btn(Keys.MOUSE_BUTTON_LEFT)

        owns_output = self.focus.output_terminal is self.terminal if self.focus is not None else bool(self.terminal.selected_output())
        if owns_output and (keys.btn(Keys.KEY_LCTRL) or keys.btn(Keys.KEY_RCTRL)) and keys.btnp(Keys.KEY_C):
            text = self.terminal.selected_output()
            clipboard = self.terminal.text_input.clipboard
            if text:
                if clipboard is None:
                    ctx.log("Clipboard unavailable; selected text could not be copied.")
                else:
                    try:
                        clipboard.copy(text)
                        self._copied_until = ctx.input.frame_count + 90
                    except Exception:
                        ctx.log("Clipboard unavailable; selected text could not be copied.")
            ctx.input_consumed = True

    def _output_position(self, mx: int, my: int, lines: tuple[str, ...], *, clamp: bool = False) -> int | None:
        terminal = self.terminal
        renderer = self.text_renderer
        rows = renderer.scroll_rows(self.rect, lines, terminal.scroll_offset, terminal.visible_lines, terminal.line_spacing)
        if not rows:
            return None
        line_h = max(1, int(terminal.line_spacing))
        if not clamp and (not self.rect.contains(mx, my) or my < rows[0][2] or my >= rows[-1][2] + line_h):
            return None
        if clamp and my < rows[0][2]:
            return terminal.visual_offsets[rows[0][0]]
        if clamp and my >= rows[-1][2] + line_h:
            row, line, _ = rows[-1]
            return terminal.visual_offsets[row] + len(line)
        row, line, _ = rows[min(len(rows) - 1, max(0, (my - rows[0][2]) // line_h))]
        column = max(0, (mx - self.rect.x - renderer.m.pad + renderer.t.s.char_w // 2) // renderer.t.s.char_w)
        index = min(range(len(line) + 1), key=lambda index: abs(len(expand_tabs(line[:index])) - column))
        return terminal.visual_offsets[row] + index

    def draw(self, ctx) -> None:
        terminal = self.terminal
        editor = terminal.text_input
        lines = self.visual_lines()
        focused = self.focus is None or self.focus.is_focused(terminal)
        blink_on = focused and not getattr(ctx, "input_consumed", False) and ((ctx.input.frame_count // 20) % 2 == 0)
        title = self.header() if self.header is not None else self.title
        hint = "Copied" if ctx.input.frame_count < self._copied_until else "Ctrl+C: copy" if terminal.selected_output() else "Drag to select"
        self.text_renderer.draw_pane(ctx, x0=self.rect.x, y0=self.rect.y, w=self.rect.w, h=self.rect.h, title=title, scrollback=lines, scroll_offset=terminal.scroll_offset, visible_lines=terminal.visible_lines, line_spacing=terminal.line_spacing, font_scale=terminal.font_scale, prompt="> ", input_buf=editor.buf, input_cursor=editor.cursor, has_selection=editor.has_selection(), selection_start=editor.selection_start, selection_end=editor.selection_end, blink_on=blink_on, focused=focused, output_selection=terminal.output_ranges(), output_hint=hint)
