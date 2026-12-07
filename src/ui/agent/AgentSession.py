from dataclasses import dataclass, field

from component.app.TerminalState import TerminalState
from ui.agent.AgentCommandHandler import AgentCommandHandler
from ui.agent.AgentRuntimeController import AgentRuntimeController
from ui.agent.AgentSettings import AgentSettings


@dataclass
class AgentSession:
    """Independent UI-side state for one embedded agent player."""

    controller: AgentRuntimeController
    terminal: TerminalState
    commands: AgentCommandHandler | None = None
    settings_pane: object | None = None
    settings_in_use: AgentSettings | None = None
    character_name: str | None = None
    logon_requests: dict = field(default_factory=dict)
