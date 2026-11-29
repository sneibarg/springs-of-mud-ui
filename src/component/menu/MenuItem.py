from typing import Callable, Optional


class MenuItem:
    def __init__(self, label: str, action: Optional[Callable] = None, *, enabled: bool = True):
        self.label = label
        self.action = action
        self.enabled = enabled
