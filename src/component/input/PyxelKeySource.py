from dataclasses import dataclass


@dataclass(frozen=True)
class PyxelKeySource:
    """Lazy Pyxel adapter for the engine-independent keyboard protocol."""

    def btnp(self, key: int, hold: int = 0, period: int = 0) -> bool:
        import pyxel

        if hold or period:
            return pyxel.btnp(key, hold=hold, repeat=period)
        return pyxel.btnp(key)

    def btn(self, key: int) -> bool:
        import pyxel

        return pyxel.btn(key)
