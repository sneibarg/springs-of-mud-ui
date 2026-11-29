from __future__ import annotations
from dataclasses import dataclass
from typing import Callable
from component.app.ModalGate import ModalGate
from component.app.TerminalState import TerminalState
from component.app.TerminalFocus import TerminalFocus


@dataclass
class InputCommand:
    terminal: TerminalState
    gate: ModalGate
    on_command: Callable[[str], None]
    z_index: int = 5
    focus: TerminalFocus | None = None

    def update(self, ctx) -> None:
        if self.gate.is_blocking() or getattr(ctx, "input_consumed", False) or (self.focus is not None and not self.focus.is_focused(self.terminal)):
            return

        cmd = self.terminal.text_input.update()
        if cmd is None:
            return

        self.terminal.scroll_offset = 0
        self.on_command(cmd)

    def draw(self, ctx) -> None:
        pass
