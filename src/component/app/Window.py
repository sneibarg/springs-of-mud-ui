"""
Window management abstraction for the component package.
Provides a protocol for window operations that can be implemented by different game engines.
"""
from __future__ import annotations
from typing import Protocol


class Window(Protocol):
    """Protocol for window management."""

    def get_size(self) -> tuple[int, int]:
        """Get the current window size (width, height)."""
        ...

    def set_title(self, title: str) -> None:
        """Set the window title."""
        ...

    def set_fps(self, fps: int) -> None:
        """Set the target frames per second."""
        ...

    def quit(self) -> None:
        """Close the window and quit the application."""
        ...

    def is_running(self) -> bool:
        """Check if the window is still running."""
        ...
