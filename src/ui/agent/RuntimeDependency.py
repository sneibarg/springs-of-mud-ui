"""Load only the companion's public API, on explicit configuration/start requests."""

import importlib
import sys

from ui.agent.AgentIntegrationError import AgentIntegrationError


def load_agent_api():
    if sys.version_info < (3, 10):
        raise AgentIntegrationError("unsupported_python", "Agent integration requires Python 3.10 or newer.")
    try:
        api = importlib.import_module("som_agentic_player")
    except ImportError:
        raise AgentIntegrationError("dependency_unavailable", "Install the optional agent dependencies; see docs/reference/AgentIntegration.md.") from None
    if not callable(getattr(api, "AgentRuntime", None)) or not callable(getattr(getattr(api, "AgentConfig", None), "from_mapping", None)):
        raise AgentIntegrationError("incompatible_dependency", "The installed agent package does not expose the supported runtime API.")
    return api
