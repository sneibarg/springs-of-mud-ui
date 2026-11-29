from dataclasses import dataclass
from typing import Any, Callable, Mapping, Sequence

from component.app.TerminalState import TerminalState
from component.render.api.Graphics import Graphics
from engine.context.InputState import InputState
from ui.layout.Layout import Layout


@dataclass
class EngineContext:
    layout: Layout
    input: InputState
    terminals: Mapping[str, TerminalState]
    log: Callable[[str], None]
    quit: Callable[[], None]
    gfx: Graphics
    apply_display_settings: Callable[..., None]
    set_character_list: Callable[[Sequence[Any]], None] = lambda _chars: None
    input_consumed: bool = False
