from dataclasses import dataclass
from component.geometry.Rect import Rect
from ui.layout.DisplayMode import DisplayMode


@dataclass
class Layout:
    game_w: int = 256
    game_h: int = 400
    ui_w: int = 400
    h: int = 400
    gutter: int = 1  # separator line thickness
    agent_w: int = 0
    mode: DisplayMode = DisplayMode.HUMAN_GRAPHICS

    def configure(self, mode: DisplayMode, *, total_width: int, graphics_width: int, gutter: int = 1, agent_fraction: float = 0.5) -> None:
        mode = DisplayMode(mode)
        if type(total_width) is not int or total_width < 80 or type(gutter) is not int or gutter < 0:
            raise ValueError("Invalid canvas width or divider size")
        game_w, agent_w, separator = 0, 0, 0
        if mode == DisplayMode.HUMAN_GRAPHICS:
            if total_width < 81 + gutter:
                raise ValueError("Canvas is too narrow for graphics and human text")
            game_w, separator = min(max(1, graphics_width), total_width - gutter - 80), gutter
        elif mode in (DisplayMode.HUMAN_AGENT, DisplayMode.AGENT_AGENT):
            if total_width < 160 + gutter:
                raise ValueError("Canvas is too narrow for two terminal inputs")
            if type(agent_fraction) not in (int, float) or not 0.2 <= agent_fraction <= 0.8:
                raise ValueError("Agent split must be between 20% and 80%")
            agent_w, separator = min(max(80, int((total_width - gutter) * agent_fraction)), total_width - gutter - 80), gutter
        self.game_w, self.agent_w, self.gutter = game_w, agent_w, separator
        self.ui_w = total_width - game_w - agent_w - separator
        self.mode = mode

    @property
    def graphics_bounds(self) -> Rect:
        return Rect(0, 10, self.game_w, self.game_h - 10)

    @property
    def agent_bounds(self) -> Rect:
        return Rect(0, 10, self.agent_w, self.h - 10)

    @property
    def human_bounds(self) -> Rect:
        return Rect(self.ui_x, 10, self.ui_w, self.h - 10)

    @property
    def divider_bounds(self) -> Rect:
        return Rect(self.game_w + self.agent_w, 10, self.gutter, self.h - 10)

    @property
    def w(self) -> int:
        return self.game_w + self.agent_w + self.gutter + self.ui_w

    @property
    def game_x(self) -> int:
        return 0

    @property
    def ui_x(self) -> int:
        return self.game_w + self.agent_w + self.gutter
