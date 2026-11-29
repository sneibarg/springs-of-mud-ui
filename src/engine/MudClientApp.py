from __future__ import annotations

from typing import Callable

from component.app.TerminalState import TerminalState
from component.render.PyxelGfx import PyxelGfx
from engine.context.EngineContext import EngineContext
from engine.context.GameComponent import GameComponent
from engine.PyxelDriver import PyxelDriver
from ui.layout import Layout


class MudClientApp:
    def __init__(self, *, title: str, layout: Layout, terminals: dict[str, TerminalState], apply_display_settings: Callable[..., None], poll_callback=None, request_close=None, suspend_input=None):
        if "human" not in terminals:
            raise ValueError("The app requires a human terminal")
        self.layout = layout
        self.terminals = dict(terminals)
        self.poll_callback = poll_callback
        self.suspend_input = suspend_input
        self.driver = PyxelDriver(title=title, w=layout.w, h=layout.h)
        self._components: list[GameComponent] = []
        self._character_list = []
        self._ctx = EngineContext(layout=self.layout, input=self.driver.sample_input(), terminals=self.terminals, log=self.log, quit=request_close or self.driver.quit, gfx=PyxelGfx(), apply_display_settings=apply_display_settings, set_character_list=self.set_character_list)

    @property
    def human_terminal(self) -> TerminalState:
        return self.terminals["human"]

    def add(self, c: GameComponent) -> None:
        self._components.append(c)
        self._components.sort(key=lambda component: getattr(component, "z_index", 0))

    def clear_components(self) -> None:
        self._components.clear()

    def set_text_metrics(self, *, visible_lines: int, line_spacing: int, font_scale: int) -> None:
        self.human_terminal.visible_lines = visible_lines
        self.human_terminal.line_spacing = line_spacing
        self.human_terminal.font_scale = font_scale

    def set_scrollback(self, scrollback) -> None:
        self.human_terminal.scrollback = scrollback

    def set_scroll_offset(self, value: int) -> None:
        self.human_terminal.scroll_offset = value

    def set_character_list(self, chars):
        self._character_list = list(chars)
        self._ctx.log(f"Character list updated: {len(self._character_list)} character(s) available.")

    def log(self, message: str) -> None:
        self.human_terminal.append_text(message)

    def run(self) -> None:
        self.driver.run(self.update, self.draw)

    def update(self) -> None:
        if self.poll_callback:
            self.poll_callback()
        if self.suspend_input is not None and self.suspend_input():
            self._ctx.input_consumed = True
            return
        self._ctx.input = self.driver.sample_input()
        self._ctx.input_consumed = False
        if getattr(self._ctx.input, "close_requested", False):
            self._ctx.quit()
        if self.suspend_input is not None and self.suspend_input():
            self._ctx.input_consumed = True
            return
        for component in sorted(self._components, key=lambda item: getattr(item, "update_priority", getattr(item, "z_index", 0))):
            component.update(self._ctx)

    def draw(self) -> None:
        self.driver.clear(0)
        for component in self._components:
            component.draw(self._ctx)
