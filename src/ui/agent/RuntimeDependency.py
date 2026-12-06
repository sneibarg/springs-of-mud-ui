"""Load only the companion's public API, on explicit configuration/start requests."""

import importlib
import re
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from ui.agent.AgentIntegrationError import AgentIntegrationError


def _required_agent_version(manifest: Path) -> str | None:
    try:
        lines = [line.split("#", 1)[0].strip() for line in manifest.read_text(encoding="utf-8-sig").splitlines()]
    except (OSError, UnicodeError):
        return None
    requirements = [line for line in lines if re.match(r"som[-_]agentic[-_]player\b", line, re.IGNORECASE)]
    pin = re.fullmatch(r"som[-_]agentic[-_]player\s*==\s*([A-Za-z0-9][A-Za-z0-9.!+_-]*)", requirements[0], re.IGNORECASE) if len(requirements) == 1 else None
    return pin.group(1) if pin else None


REQUIRED_AGENT_VERSION = _required_agent_version(Path(__file__).resolve().parents[3] / "requirements-agent.txt")


def load_agent_api():
    if sys.version_info < (3, 10):
        raise AgentIntegrationError("unsupported_python", "Agent integration requires Python 3.10 or newer.")
    if REQUIRED_AGENT_VERSION is None:
        raise AgentIntegrationError("invalid_dependency_requirement", "The UI's requirements-agent.txt must be readable and contain exactly one som-agentic-player==version pin. Correct that file and restart the UI.")
    try:
        api = importlib.import_module("som_agentic_player")
    except ModuleNotFoundError as error:
        if error.name == "som_agentic_player":
            message = f"The agent runtime package 'som-agentic-player' is not installed in the UI's Python environment ({sys.executable}). Agent Settings only configure it. Select the project's .venv interpreter or see docs/reference/AgentIntegration.md, then restart the UI."
        else:
            message = "An agent runtime dependency is missing from the UI's Python environment. Install the optional dependencies in docs/reference/AgentIntegration.md, then restart the UI."
        raise AgentIntegrationError("dependency_unavailable", message) from None
    except ImportError:
        raise AgentIntegrationError("dependency_unavailable", "The agent runtime could not load its dependencies. Check the UI's Python environment using docs/reference/AgentIntegration.md.") from None
    if not callable(getattr(api, "AgentRuntime", None)) or not callable(getattr(getattr(api, "AgentConfig", None), "from_mapping", None)):
        raise AgentIntegrationError("incompatible_dependency", "The installed agent package does not expose the supported runtime API.")
    try:
        installed_version = version("som-agentic-player")
    except PackageNotFoundError:
        installed_version = None
    if installed_version != REQUIRED_AGENT_VERSION:
        installed_description = installed_version if installed_version is not None else "unavailable version metadata"
        raise AgentIntegrationError("incompatible_dependency", f"The UI is running {sys.executable} with som-agentic-player {installed_description}; it requires som-agentic-player=={REQUIRED_AGENT_VERSION}. Select the project's .venv interpreter or install the required version in the UI's Python environment using docs/reference/AgentIntegration.md, then restart the UI.")
    return api
