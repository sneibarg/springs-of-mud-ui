from dataclasses import dataclass

@dataclass(frozen=True)
class PyxelMouseSource:
    """Default MouseSource backed by Pyxel."""

    def get_position(self) -> tuple[int, int]:
        import pyxel
        return (pyxel.mouse_x, pyxel.mouse_y)

    def is_button_pressed(self, button: int) -> bool:
        import pyxel
        return pyxel.btnp(button)

    def is_button_down(self, button: int) -> bool:
        import pyxel
        return pyxel.btn(button)

    def get_wheel_delta(self) -> int:
        import pyxel
        return pyxel.mouse_wheel
