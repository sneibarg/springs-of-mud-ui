from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping


@dataclass(frozen=True)
class AgentRuntimeUpdate:
    """One UI-thread delivery; generation disambiguates requests across restarts."""

    generation: int
    kind: str
    message: str
    request_id: int | None = None
    operation: str | None = None
    code: str | None = None
    retryable: bool = False
    data: Mapping[str, Any] = field(default_factory=dict)
