from __future__ import annotations

import json
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from urllib.parse import urlsplit

from ui.agent.RuntimeDependency import load_agent_api


@dataclass(frozen=True)
class AgentSettings:
    """Nonsecret UI configuration; runtime validation remains owned by AgentConfig."""

    agent_name: str = ""
    auth_base_url: str = "http://localhost:8169"
    login_path: str = "/api/auth/login"
    api_base_url: str = "http://localhost:9080"
    telnet_host: str = "localhost"
    telnet_port: int = 6969
    km_base_url: str = "http://localhost:9081"
    ollama_base_url: str = "http://localhost:9081"
    connections_path: str | None = "resources/connections.json"
    checkpoint_directory: str | None = None

    def validate(self) -> None:
        for name in ("agent_name", "telnet_host", "login_path"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip() or value != value.strip() or any(ord(character) < 32 for character in value):
                raise ValueError(f"{name} must be nonempty text without surrounding whitespace or control characters")
        if not self.login_path.startswith("/"):
            raise ValueError("login_path must start with /")
        if type(self.telnet_port) is not int or not 1 <= self.telnet_port <= 65535:
            raise ValueError("telnet_port must be between 1 and 65535")
        for name in ("auth_base_url", "api_base_url", "km_base_url", "ollama_base_url"):
            value = getattr(self, name)
            try:
                parsed = urlsplit(value) if isinstance(value, str) else None
                valid = parsed is not None and parsed.scheme in ("http", "https") and parsed.hostname and parsed.port != 0 and parsed.username is None and parsed.password is None and not parsed.query and not parsed.fragment and not any(character.isspace() or ord(character) < 32 for character in value)
            except ValueError:
                valid = False
            if not valid:
                raise ValueError(f"{name} must be an HTTP(S) URL without credentials, query, or fragment")
        for name in ("connections_path", "checkpoint_directory"):
            value = getattr(self, name)
            if value is None:
                continue
            if not isinstance(value, str) or not value.strip() or value != value.strip() or any(ord(character) < 32 for character in value):
                raise ValueError(f"{name} must be a path or null")
            path = Path(value)
            if path.drive and not path.is_absolute():
                raise ValueError(f"{name} cannot be drive-relative")

    @staticmethod
    def install_directory(install_dir: str | Path) -> Path:
        directory = Path(install_dir).expanduser()
        if not directory.is_absolute():
            raise ValueError("install_dir must be absolute")
        return directory.resolve()

    @classmethod
    def settings_path(cls, install_dir: str | Path, *, slot: str = "agent") -> Path:
        if slot not in ("agent", "agent2"):
            raise ValueError("Unknown agent settings slot")
        return cls.install_directory(install_dir) / "resources" / ("agent_runtime.json" if slot == "agent" else "agent_runtime_2.json")

    @classmethod
    def from_json(cls, data: dict) -> AgentSettings:
        if not isinstance(data, dict):
            raise ValueError("Agent settings must be a JSON object")
        if set(data) - {field.name for field in fields(cls)}:
            raise ValueError("Agent settings contain unsupported fields")
        settings = cls(**data)
        settings.validate()
        return settings

    def to_json(self) -> dict:
        self.validate()
        return asdict(self)

    @classmethod
    def load(cls, install_dir: str | Path, *, slot: str = "agent") -> AgentSettings:
        path = cls.settings_path(install_dir, slot=slot)
        if not path.exists():
            return cls()
        with path.open(encoding="utf-8") as handle:
            return cls.from_json(json.load(handle))

    def save(self, install_dir: str | Path, *, slot: str = "agent") -> None:
        data = self.to_json()
        path = self.settings_path(install_dir, slot=slot)
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(".json.tmp")
        try:
            with temporary.open("w", encoding="utf-8") as handle:
                json.dump(data, handle, indent=2)
                handle.write("\n")
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)

    def to_config(self, install_dir: str | Path, *, config_factory=None):
        self.validate()
        directory = self.install_directory(install_dir)
        factory = config_factory if config_factory is not None else load_agent_api().AgentConfig.from_mapping
        mapping = {"auth": {"base_url": self.auth_base_url, "login_path": self.login_path}, "api": {"base_url": self.api_base_url}, "telnet": {"host": self.telnet_host, "port": self.telnet_port, "replace_existing": "N"}, "km": {"base_url": self.km_base_url}, "ollama": {"base_url": self.ollama_base_url}, "connections": {"path": self.connections_path}, "collection": {"path": None}, "runtime": {"checkpoint_directory": self.checkpoint_directory}, "bootstrap": {"initial": False}, "control": {"enabled": False}}
        return factory(mapping, base_directory=directory)
