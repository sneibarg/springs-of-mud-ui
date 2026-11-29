from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

from ui.layout.DisplayMode import DisplayMode


@dataclass
class DisplayPreferences:
    display_mode: DisplayMode = DisplayMode.HUMAN_GRAPHICS
    agent_fraction: float = 0.5

    def validate(self) -> None:
        DisplayMode(self.display_mode)
        if type(self.agent_fraction) not in (int, float) or not math.isfinite(self.agent_fraction) or not 0.2 <= self.agent_fraction <= 0.8:
            raise ValueError("Agent split must be between 20% and 80%")

    @staticmethod
    def path(install_dir) -> Path:
        return Path(install_dir).resolve() / "resources" / "display_settings.json"

    @classmethod
    def load(cls, install_dir) -> DisplayPreferences:
        path = cls.path(install_dir)
        if not path.exists():
            return cls()
        with path.open(encoding="utf-8") as handle:
            data = json.load(handle)
        if not isinstance(data, dict):
            raise ValueError("Display settings must be an object")
        preferences = cls(DisplayMode(data.get("display_mode", DisplayMode.HUMAN_GRAPHICS.value)), data.get("agent_fraction", 0.5))
        preferences.validate()
        return preferences

    def save(self, install_dir) -> None:
        self.validate()
        path = self.path(install_dir)
        data = {}
        if path.exists():
            with path.open(encoding="utf-8") as handle:
                data = json.load(handle)
            if not isinstance(data, dict):
                raise ValueError("Display settings must be an object")
        data.update(display_mode=DisplayMode(self.display_mode).value, agent_fraction=self.agent_fraction)
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(".json.tmp")
        try:
            with temporary.open("w", encoding="utf-8") as handle:
                json.dump(data, handle, indent=2)
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)
